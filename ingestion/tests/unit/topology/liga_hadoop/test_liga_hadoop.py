#  Copyright 2026 Collate
#  Licensed under the Collate Community License, Version 1.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#  https://github.com/open-metadata/OpenMetadata/blob/main/ingestion/LICENSE
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
"""Liga Hadoop shared layer against fakes at the process and HTTP boundaries (kinit / klist, WebHDFS, Ambari)."""

import io
import json
import subprocess
from urllib.parse import urlsplit

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from metadata.generated.schema.entity.data.table import DataType
from metadata.generated.schema.entity.services.connections.liga.kerberosAuth import Kerberos
from metadata.ingestion.source.liga_hadoop import formats
from metadata.ingestion.source.liga_hadoop.ambari import AmbariClient, AmbariError, filter_config, namenode_urls
from metadata.ingestion.source.liga_hadoop.kerberos import (
    RENEW_AFTER_SECONDS,
    KerberosError,
    KerberosSettings,
    KerberosTicket,
)
from metadata.ingestion.source.liga_hadoop.webhdfs import HdfsError, WebHdfsClient, normalize

NN1, NN2 = "http://nn1.test:50070", "http://nn2.test:50070"


class FakeKdc:
    """kinit / klist: kinit succeeds for the known keytab, klist -s reports whether a ticket is held."""

    def __init__(self, keytab_ok=True):
        self.keytab_ok = keytab_ok
        self.has_ticket = False
        self.calls = []

    def __call__(self, args, env=None, **kwargs):
        self.calls.append((args[0], env.get("KRB5CCNAME"), env.get("KRB5_CONFIG")))
        if args[0] == "klist":
            return subprocess.CompletedProcess(args, 0 if self.has_ticket else 1, "", "")
        if not self.keytab_ok:
            return subprocess.CompletedProcess(
                args, 1, "", "kinit: Preauthentication failed while getting initial credentials"
            )
        self.has_ticket = True
        return subprocess.CompletedProcess(args, 0, "", "")


class Clock:
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now


@pytest.fixture
def keytab(tmp_path):
    path = tmp_path / "om.keytab"
    path.write_bytes(b"\x05\x02")
    return str(path)


class TestKerberos:
    def test_settings_come_from_the_connection(self):
        settings = KerberosSettings.from_config(
            Kerberos(principal="om_ingest/edge@LDP.TEST", keytabPath=" /k/om.keytab ")
        )

        assert settings.keytab_path == "/k/om.keytab"
        assert settings.short_name == "om_ingest"

    def test_a_keytab_gets_a_private_ticket_cache_and_is_renewed_when_due(self, keytab):
        kdc, clock = FakeKdc(), Clock()
        ticket = KerberosTicket(KerberosSettings("om@LDP.TEST", keytab), run=kdc, clock=clock)

        ticket.ensure()
        ticket.ensure()
        clock.now += RENEW_AFTER_SECONDS
        ticket.ensure()

        kinits = [c for c in kdc.calls if c[0] == "kinit"]
        assert len(kinits) == 2
        assert kinits[0][1].startswith("FILE:") and "krb5cc_liga_" in kinits[0][1]

    def test_a_rejected_keytab_is_reported_with_the_kdc_message(self, keytab):
        ticket = KerberosTicket(KerberosSettings("om@LDP.TEST", keytab), run=FakeKdc(keytab_ok=False))

        with pytest.raises(KerberosError, match="Preauthentication failed"):
            ticket.ensure()

    def test_a_missing_keytab_is_reported_before_kinit(self, tmp_path):
        kdc = FakeKdc()

        with pytest.raises(KerberosError, match="Keytab not found"):
            KerberosTicket(KerberosSettings("om@LDP.TEST", str(tmp_path / "none.keytab")), run=kdc).ensure()
        assert not [c for c in kdc.calls if c[0] == "kinit"]

    def test_without_a_keytab_the_runner_ticket_is_used(self, monkeypatch):
        monkeypatch.setenv("KRB5CCNAME", "FILE:/var/run/krb5/ccache")
        kdc = FakeKdc()
        kdc.has_ticket = True

        KerberosTicket(KerberosSettings("om@LDP.TEST"), run=kdc).ensure()

        assert kdc.calls == [("klist", "FILE:/var/run/krb5/ccache", None)]

    def test_without_a_keytab_or_a_runner_ticket_the_fix_is_named(self):
        with pytest.raises(KerberosError, match="renewer sidecar"):
            KerberosTicket(KerberosSettings("om@LDP.TEST"), run=FakeKdc()).ensure()

    def test_a_custom_krb5_conf_is_passed_to_kinit(self, keytab, tmp_path, monkeypatch):
        monkeypatch.delenv("KRB5_CONFIG", raising=False)
        conf = tmp_path / "krb5.conf"
        conf.write_text("[libdefaults]\n")
        kdc = FakeKdc()

        KerberosTicket(KerberosSettings("om@LDP.TEST", keytab, str(conf)), run=kdc).ensure()

        assert {c[2] for c in kdc.calls} == {str(conf)}


def parquet_bytes():
    table = pa.table(
        {
            "msisdn": pa.array(["2348000000001"], pa.string()),
            "duration": pa.array([42], pa.int32()),
            "charge": pa.array([1.5], pa.float64()),
            "ts": pa.array([1_798_000_000_000], pa.timestamp("ms")),
        }
    )
    sink = io.BytesIO()
    pq.write_table(table, sink)
    return sink.getvalue()


class FakeResponse:
    def __init__(self, status=200, body=b"", headers=None):
        self.status_code = status
        self.content = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.text = self.content.decode("latin-1")
        self.ok = status < 400

    def json(self):
        return json.loads(self.content)


def status(name, kind="FILE", length=0):
    return {
        "pathSuffix": name,
        "type": kind,
        "length": length,
        "owner": "ldprod",
        "group": "hadoop",
        "permission": "755",
    }


class FakeWebHdfs:
    """Two NameNodes; nn1 is standby. A small tree with a partitioned Parquet dataset stored as `.dat`."""

    def __init__(self, standby=NN1, simple_auth=False):
        self.standby = standby
        self.simple_auth = simple_auth
        self.verify = None
        self.calls = []
        data = parquet_bytes()
        self.files = {"/user/ldprod/cdr/date_key=20261229/part-00000.dat": data}
        self.tree = {
            "/user/ldprod": [status("cdr", "DIRECTORY"), status(".staging", "DIRECTORY"), status("notes", "DIRECTORY")],
            "/user/ldprod/cdr": [status("date_key=20261229", "DIRECTORY"), status("_SUCCESS", length=0)],
            "/user/ldprod/cdr/date_key=20261229": [status("part-00000.dat", length=len(data))],
            "/user/ldprod/notes": [],
        }

    def get(self, url, params=None, auth=None, timeout=None):
        parts = urlsplit(url)
        base, path = f"{parts.scheme}://{parts.netloc}", parts.path.removeprefix("/webhdfs/v1")
        self.calls.append((base, params["op"], path, params.get("user.name")))
        if base == self.standby:
            return FakeResponse(
                403,
                {
                    "RemoteException": {
                        "exception": "StandbyException",
                        "message": "Operation category READ is not supported in state standby",
                    }
                },
            )
        if self.simple_auth and not params.get("user.name"):
            return FakeResponse(
                401, {"RemoteException": {"exception": "SecurityException", "message": "Authentication required"}}
            )
        return self.answer(params, path)

    def answer(self, params, path):
        op = params["op"]
        if op == "LISTSTATUS" and path in self.tree:
            return FakeResponse(body={"FileStatuses": {"FileStatus": self.tree[path]}})
        if op == "OPEN" and path in self.files:
            data, offset = self.files[path], int(params.get("offset", 0))
            end = offset + int(params["length"]) if "length" in params else len(data)
            return FakeResponse(body=data[offset:end])
        if op == "GETCONTENTSUMMARY":
            return FakeResponse(body={"ContentSummary": {"length": 1234, "fileCount": 1, "directoryCount": 2}})
        if path == "/secure":
            return FakeResponse(
                403, {"RemoteException": {"exception": "AccessControlException", "message": "Permission denied"}}
            )
        return FakeResponse(
            404, {"RemoteException": {"exception": "FileNotFoundException", "message": f"File {path} does not exist."}}
        )


def hdfs(fake, **kwargs):
    return WebHdfsClient([NN1, NN2], session=fake, **kwargs)


class TestWebHdfs:
    def test_listing_fails_over_from_the_standby_namenode_and_remembers_the_active_one(self):
        fake = FakeWebHdfs()
        client = hdfs(fake)

        names = [s.name for s in client.list_status("/user/ldprod/")]
        client.list_status("/user/ldprod/cdr")

        assert names == [".staging", "cdr", "notes"]
        assert [c[0] for c in fake.calls] == [NN1, NN2, NN2]

    def test_paths_are_normalized_and_cannot_climb_out(self):
        assert normalize("user/ldprod/../ldprod/./cdr/") == "/user/ldprod/cdr"
        assert normalize("/../../etc") == "/etc"
        assert normalize("") == "/"

    def test_errors_name_the_cause(self):
        client = hdfs(FakeWebHdfs(standby=None))

        with pytest.raises(HdfsError, match="permission denied") as denied:
            client.list_status("/secure")
        with pytest.raises(HdfsError, match="not found"):
            client.list_status("/missing")
        assert denied.value.http_status == 403

    def test_no_reachable_namenode_lists_each_failure(self):
        with pytest.raises(HdfsError, match="No active NameNode"):
            WebHdfsClient([NN1], session=FakeWebHdfs(standby=NN1)).list_status("/")

    def test_a_simple_auth_cluster_needs_the_pseudo_user(self):
        with pytest.raises(HdfsError, match="enable SPNEGO"):
            hdfs(FakeWebHdfs(simple_auth=True)).list_status("/user/ldprod")

        fake = FakeWebHdfs(simple_auth=True)
        assert hdfs(fake, pseudo_user="om_ingest").list_status("/user/ldprod")
        assert fake.calls[-1][3] == "om_ingest"

    def test_ranged_reads_return_the_requested_bytes(self):
        data = hdfs(FakeWebHdfs()).read("/user/ldprod/cdr/date_key=20261229/part-00000.dat", 0, 4)

        assert data == b"PAR1"


class TestFormats:
    def test_formats_come_from_magic_bytes_not_names(self):
        assert formats.detect_format(b"PAR1\x15\x04") == "parquet"
        assert formats.detect_format(b"ORC\x0a") == "orc"
        assert formats.detect_format(b"Obj\x01\x04") == "avro"
        assert formats.detect_format(b"\x1f\x8b\x08") == "gzip"
        assert formats.detect_format(b"a|b|c\n1|2|3\n") == "text"
        assert formats.detect_format(b"\x00\x01\x02\xff") == "binary"

    def test_folders_are_classified_ignoring_markers_and_hidden_entries(self):
        client = hdfs(FakeWebHdfs(standby=None))

        partitioned = formats.classify(client.list_status("/user/ldprod/cdr"))
        dataset = formats.classify(client.list_status("/user/ldprod/cdr/date_key=20261229"))
        plain = formats.classify(client.list_status("/user/ldprod"))

        assert (partitioned.kind, partitioned.partition_keys) == ("partitioned", ["date_key"])
        assert dataset.kind == "dataset"
        assert (plain.kind, plain.is_dataset) == ("folder", False)

    def test_the_schema_of_a_partitioned_parquet_dataset_is_read_from_the_footer(self):
        fake = FakeWebHdfs(standby=None)
        client = hdfs(fake)

        first = formats.first_data_file(client, "/user/ldprod/cdr")
        fmt = formats.file_format(client, first)
        columns = formats.file_schema(client, first, fmt)

        assert first.name == "part-00000.dat"
        assert fmt == "parquet"
        assert [(c.name, c.data_type) for c in columns] == [
            ("msisdn", DataType.STRING),
            ("duration", DataType.INT),
            ("charge", DataType.DOUBLE),
            ("ts", DataType.TIMESTAMP),
        ]
        reads = [c for c in fake.calls if c[1] == "OPEN"]
        assert len(reads) < 10

    def test_partition_values_come_from_the_path(self):
        assert formats.partition_values("/d/cdr/date_key=20261229/hour=01/part-0") == {
            "date_key": "20261229",
            "hour": "01",
        }


HDFS_SITE = {
    "dfs.nameservices": "ldpns",
    "dfs.ha.namenodes.ldpns": "nn1,nn2",
    "dfs.namenode.http-address.ldpns.nn1": "nn1.test:50070",
    "dfs.namenode.http-address.ldpns.nn2": "nn2.test:50070",
    "dfs.http.policy": "HTTP_ONLY",
}


class FakeAmbari:
    def __init__(self, denied=False):
        self.denied = denied
        self.verify = None
        self.paths = []

    def get(self, url, params=None, auth=None, headers=None, timeout=None):
        path = urlsplit(url).path.removeprefix("/api/v1")
        self.paths.append(path)
        if self.denied:
            return FakeResponse(403, {"status": 403, "message": "Access is denied"})
        params = params or {}
        bodies = {
            "/clusters": {"items": [{"Clusters": {"cluster_name": "ldprod"}}]},
            "/clusters/ldprod": {
                "Clusters": {
                    "version": "HDP-3.1",
                    "security_type": "KERBEROS",
                    "desired_configs": {
                        t: {"tag": "v7"}
                        for t in ("core-site", "hdfs-site", "hbase-site", "admin-properties", "kerberos-env")
                    },
                }
            },
            "/clusters/ldprod/services": {
                "items": [{"ServiceInfo": {"service_name": s}} for s in ("HDFS", "HIVE", "HBASE", "RANGER")]
            },
            "/clusters/ldprod/services/HDFS/components/NAMENODE": {
                "host_components": [
                    {"HostRoles": {"host_name": "nn1.test", "state": "INSTALLED"}},
                    {"HostRoles": {"host_name": "nn2.test", "state": "STARTED"}},
                ]
            },
        }
        if path == "/clusters/ldprod/configurations":
            properties = {
                "core-site": {
                    "hadoop.security.authentication": "kerberos",
                    "hadoop.http.authentication.type": "simple",
                    "fs.s3a.secret.key": "x",
                },
                "hdfs-site": HDFS_SITE,
                "hbase-site": {"hbase.rootdir": "hdfs://ldpns/apps/hbase/data"},
                "admin-properties": {"policymgr_external_url": "http://ranger.test:6080", "db_password": "x"},
                "kerberos-env": {"realm": "LDP.TEST", "kdc_hosts": "kdc.test"},
            }[params["type"]]
            return FakeResponse(body={"items": [{"properties": properties}]})
        return FakeResponse(body=bodies[path])


class TestAmbari:
    def test_discovery_gives_the_namenodes_started_first_and_the_cluster_facts(self):
        found = AmbariClient("http://ambari.test:8080", session=FakeAmbari()).discover()

        assert found.cluster == "ldprod"
        assert found.namenodes == ["http://nn2.test:50070", "http://nn1.test:50070"]
        assert (found.nameservice, found.realm) == ("ldpns", "LDP.TEST")
        assert found.hbase_rootdir == "hdfs://ldpns/apps/hbase/data"
        assert found.ranger_url == "http://ranger.test:6080"
        assert "RANGER" in found.services

    def test_a_kerberos_cluster_with_simple_webhdfs_auth_is_flagged(self):
        found = AmbariClient("http://ambari.test:8080", session=FakeAmbari()).discover()

        assert found.webhdfs_spnego is False
        assert any("hadoop.http.authentication.type" in p for p in found.problems)

    def test_only_allowlisted_non_secret_keys_are_kept(self):
        kept = filter_config("admin-properties", {"policymgr_external_url": "u", "db_password": "x", "other": "y"})

        assert kept == {"policymgr_external_url": "u"}

    def test_https_only_namenodes_use_the_https_address(self):
        site = {**HDFS_SITE, "dfs.http.policy": "HTTPS_ONLY", "dfs.namenode.https-address.ldpns.nn1": "nn1.test:50470"}

        assert namenode_urls(site) == ("ldpns", ["https://nn1.test:50470"])

    def test_a_denied_login_names_both_ways_in(self):
        with pytest.raises(AmbariError, match="Kerberos login"):
            AmbariClient("http://ambari.test:8080", session=FakeAmbari(denied=True)).discover()
