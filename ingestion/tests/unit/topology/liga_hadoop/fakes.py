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
"""Fakes at the process and HTTP boundaries shared by the Liga Hadoop tests: kinit / klist, WebHDFS, Ambari."""

import io
import json
import subprocess
from urllib.parse import urlsplit

import pyarrow as pa
import pyarrow.parquet as pq

NN1, NN2 = "http://nn1.test:50070", "http://nn2.test:50070"
CSV_TEXT = b"event_id,msisdn,kind\n1,2348000000001,call\n2,2348000000002,sms\n"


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
        self.files = {
            "/user/ldprod/cdr/date_key=20261229/part-00000.dat": data,
            "/user/ldprod/raw/events/events.csv": CSV_TEXT,
        }
        self.tree = {
            "/user/ldprod": [
                status("cdr", "DIRECTORY"),
                status(".staging", "DIRECTORY"),
                status("notes", "DIRECTORY"),
                status("raw", "DIRECTORY"),
            ],
            "/user/ldprod/cdr": [status("date_key=20261229", "DIRECTORY"), status("_SUCCESS", length=0)],
            "/user/ldprod/cdr/date_key=20261229": [status("part-00000.dat", length=len(data))],
            "/user/ldprod/notes": [],
            "/user/ldprod/raw": [status("events", "DIRECTORY")],
            "/user/ldprod/raw/events": [status("events.csv", length=len(CSV_TEXT))],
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
        if op == "GETFILESTATUS" and (path in self.tree or path in self.files):
            kind = "DIRECTORY" if path in self.tree else "FILE"
            return FakeResponse(body={"FileStatus": status("", kind, len(self.files.get(path, b"")))})
        if op == "GETCONTENTSUMMARY":
            return FakeResponse(body={"ContentSummary": {"length": 1234, "fileCount": 1, "directoryCount": 2}})
        if path == "/secure":
            return FakeResponse(
                403, {"RemoteException": {"exception": "AccessControlException", "message": "Permission denied"}}
            )
        return FakeResponse(
            404, {"RemoteException": {"exception": "FileNotFoundException", "message": f"File {path} does not exist."}}
        )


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
