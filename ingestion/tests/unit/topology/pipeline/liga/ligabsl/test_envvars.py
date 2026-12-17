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
#  Copied from ligameta-poc/tests/bsllineage/test_envvars.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""${VAR} substitution and the config facts promoted onto origins/destinations."""
import json
import os
import subprocess
import sys

import pytest

from .conftest import build

from metadata.ingestion.source.pipeline.ligabsl.engine.definitions import DEST_INFO_KEYS, ORIGIN_INFO_KEYS
from metadata.ingestion.source.pipeline.ligabsl.engine.emit import to_openmetadata
from metadata.ingestion.source.pipeline.ligabsl.engine.envvars import load_env_dir, load_env_vars, substitute
from metadata.ingestion.source.pipeline.ligabsl.engine.model import KIND_DESTINATION, KIND_ORIGIN

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "resources", "liga", "bsllineage")

DSL_WITH_VARS = """
package base is com.ligadata.diexecsvc.pipelines
Data Integration Package Feed as
  define schema InSchema as
    a: String
    b: Int
  end

  define FS origin LandingZone as
    json config lzCfg as
      "schemaName": "InSchema"
      "formatInfo": {"fmt":"CSV", "columnDelim": "\\\\|"}
      "lzFolders" : ["${RFS_FS_Live}/CCN_CDR"]
      "workDir": "${RFS_FS_Processed}/CCN_CDR"
      "feedSrcName": "CCN_CDR_Detail"
    end
  end

  define hdfs destination Out as
    json config outCfg as
      "schemaName": ""
      "connName": "fs:hdfs:Hdfs_con"
      "tableName": "flare4_k8.CCN_CDR"
      "saveDataFolder": "${HDFS_OUTPUT}/CCN_CDR"
    end
  end
end
"""

ENV = {
    "${HDFS_OUTPUT}": "/user/ldprod/QA/Flare4/Dev",
    "${RFS_FS_Live}": "rfs://host:7787/opt/Flare4/Data/live",
    "${RFS_FS_Processed}": "rfs://host:7787/opt/Flare4/Data/processed",
}


def test_load_env_vars_handles_the_EnvKV_wrapper(tmp_path):
    path = tmp_path / "envVars.json"
    path.write_text(json.dumps({"EnvKV": {"${A}": "1", "B": "2", "C": 3}}),
                    encoding="utf-8")
    env = load_env_vars(str(path))
    assert env == {"${A}": "1", "${B}": "2"}      # non-string values are skipped


def test_load_env_dir_merges_every_json(tmp_path):
    (tmp_path / "one.json").write_text('{"EnvKV": {"${A}": "1"}}', encoding="utf-8")
    (tmp_path / "two.json").write_text('{"${B}": "2"}', encoding="utf-8")
    (tmp_path / "notes.txt").write_text("ignored", encoding="utf-8")
    assert load_env_dir(str(tmp_path)) == {"${A}": "1", "${B}": "2"}


def test_project_env_file_loads():
    env = load_env_dir(os.path.join(ROOT, "envVars"))
    assert env["${HDFS_OUTPUT}"] == "/user/ldprod/QA/Flare4/Dev/"


def test_substitute_replaces_known_names_and_reports_the_rest():
    text, unresolved = substitute(
        'a "${HDFS_OUTPUT}/x" b "${NOT_SET}/y"', ENV)
    assert '"/user/ldprod/QA/Flare4/Dev/x"' in text
    assert unresolved == ["${NOT_SET}"]


def test_substitute_keeps_line_numbers():
    text = "line1 ${HDFS_OUTPUT}\nline2\nline3"
    out, _ = substitute(text, ENV)
    assert out.count("\n") == text.count("\n")


def test_origin_and_destination_promote_config_facts():
    resolved, unresolved = substitute(DSL_WITH_VARS, ENV)
    assert unresolved == []
    catalog = build(resolved, "feed.dsl")
    assert catalog.errors == []

    origin = catalog.find_table("LandingZone", KIND_ORIGIN)
    assert origin.properties["schemaName"] == "InSchema"
    assert origin.properties["lzFolders"] == ["rfs://host:7787/opt/Flare4/Data/live/CCN_CDR"]
    assert origin.properties["feedSrcName"] == "CCN_CDR_Detail"

    dest = catalog.find_table("Out", KIND_DESTINATION)
    assert dest.properties["saveDataFolder"] == "/user/ldprod/QA/Flare4/Dev/CCN_CDR"
    assert dest.properties["tableName"] == "flare4_k8.CCN_CDR"
    assert dest.properties["connName"] == "fs:hdfs:Hdfs_con"
    # blank values are not promoted
    assert "schemaName" not in dest.properties


def test_promoted_facts_reach_the_openmetadata_payload():
    resolved, _ = substitute(DSL_WITH_VARS, ENV)
    doc = to_openmetadata(build(resolved, "feed.dsl"))
    # the origin reads a landing zone -> container; the destination names a
    # hive table -> table
    origin = next(c for c in doc["containers"] if c["name"] == "LandingZone")
    dest = next(t for t in doc["tables"] if t["displayName"] == "flare4_k8.CCN_CDR")
    # only the keys this origin actually sets are promoted; `dataFolders` is the
    # BSL spelling of lzFolders and this fixture uses the DI DSL one
    assert set(origin["dslConfig"]) <= set(ORIGIN_INFO_KEYS)
    assert set(origin["dslConfig"]) == {"schemaName", "lzFolders", "feedSrcName"}
    assert origin["prefix"] == "rfs://host:7787/opt/Flare4/Data/live/CCN_CDR"
    assert set(dest["dslConfig"]) <= set(DEST_INFO_KEYS)
    assert dest["dslConfig"]["tableName"] == "flare4_k8.CCN_CDR"
    assert dest["fullyQualifiedName"].endswith(".flare4_k8.CCN_CDR")


def test_a_pipeline_sharing_a_name_with_a_destination_does_not_rename_it():
    """CCN_CDR.dsl has a pipeline and a destination both called CCN_CDR."""
    catalog = build("""
package base is com.example
Data Integration Package P as
  define schema S as
    a: String
  end
  define fs origin src as
    json config c1 as
      schemaName: S
    end
  end
  define fs destination Feed as
    json config c2 as
      tableName: "wh.Feed"
    end
  end
  define event pipeline Feed as
    define stages as
      origins o: read from src
      destination d: send to destination Feed
      stage final:
    end stages
    define dag as
      define flow control as
        pipeline starts @ o and ends @ final
        o: -> d -> final
      end
      define exception handling as
        when @anyException then -> @ignore
      end
    end dag
  end
end
""")
    doc = to_openmetadata(catalog)
    assert [t["name"] for t in doc["tables"] if t["dslKind"] == "destination"] == ["Feed"]
    assert [p["name"] for p in doc["pipelines"]] == ["Feed"]


def test_analyze_dsls_script_runs_over_the_dsls_folder(tmp_path):
    dsls = tmp_path / "dsls"
    dsls.mkdir()
    (dsls / "feed.dsl").write_text(DSL_WITH_VARS, encoding="utf-8")
    env_dir = tmp_path / "envVars"
    env_dir.mkdir()
    (env_dir / "envVars.json").write_text(json.dumps({"EnvKV": ENV}), encoding="utf-8")
    out = tmp_path / "out"

    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "scripts", "analyze_dsls.py"),
         "--dsls", str(dsls), "--env", str(env_dir), "--out", str(out)],
        capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr

    catalog = json.loads((out / "catalog.json").read_text(encoding="utf-8"))
    tables = {t["name"]: t for t in catalog["tables"]}
    assert tables["Out"]["properties"]["saveDataFolder"] == \
        "/user/ldprod/QA/Flare4/Dev/CCN_CDR"
    assert (out / "openmetadata.json").exists()
    report = (out / "origins_destinations.txt").read_text(encoding="utf-8")
    assert "feedSrcName: CCN_CDR_Detail" in report
    assert "ORIGINS" in report and "DESTINATIONS" in report


def test_script_reports_unresolved_placeholders(tmp_path):
    dsls = tmp_path / "dsls"
    dsls.mkdir()
    (dsls / "feed.dsl").write_text(DSL_WITH_VARS, encoding="utf-8")
    env_dir = tmp_path / "envVars"
    env_dir.mkdir()
    (env_dir / "envVars.json").write_text('{"EnvKV": {}}', encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "scripts", "analyze_dsls.py"),
         "--dsls", str(dsls), "--env", str(env_dir), "--out", str(tmp_path / "out")],
        capture_output=True, text=True)
    assert "unresolved placeholders" in proc.stderr
    assert "${HDFS_OUTPUT}" in proc.stderr


# The two UCL modules that do not parse.  Both are source problems, not tool
# limitations - the Scala compiler uses the same grammar and rejects them too.
UCL_KNOWN_BAD = {
    "creditcall": "vp_da_classification_grp.dsl:7 uses `--` as a comment marker; "
                  "the lexer only defines //, # and /* */",
    "psb": "populate.cahces.dsl:22 puts a `where` on POPULATE CACHE; "
           "cachePopulateStmt takes no filter",
}


def _ucl_modules():
    """Every directory under ./bsls that directly holds .dsl files."""
    root = os.path.join(ROOT, "bsls")
    found = []
    for dirpath, _dirs, files in os.walk(root):
        if any(f.endswith(".dsl") for f in files):
            found.append(os.path.relpath(dirpath, root).replace(os.sep, "/"))
    return sorted(found)


@pytest.mark.skipif(not os.environ.get("BSLLINEAGE_SLOW"),
                    reason="slow (~6 min over the whole UCL corpus); "
                           "set BSLLINEAGE_SLOW=1 to run")
@pytest.mark.parametrize("module", _ucl_modules())
def test_each_bsls_module_analyses_cleanly(module):
    """Every module under ./bsls analyses on its own.

    One module per test, not all of them together: each declares its own
    package, caches and entity, so analysing them as one unit would merge
    unrelated definitions.  scripts/analyze_all.py does the same thing.
    """
    import glob

    from metadata.ingestion.source.pipeline.ligabsl.engine.build import build_catalog_from_text

    directory = os.path.join(ROOT, "bsls", *module.split("/"))
    paths = sorted(glob.glob(os.path.join(directory, "**", "*.dsl"), recursive=True))
    assert paths, "no DSLs under " + directory

    env = load_env_dir(os.path.join(ROOT, "envVars"))
    sources = []
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            text, unresolved = substitute(fh.read(), env)
        assert unresolved == [], f"{path}: {unresolved}"
        sources.append((path, text))

    catalog = build_catalog_from_text(sources)
    reason = UCL_KNOWN_BAD.get(module.split("/")[0])
    if reason:
        assert catalog.errors, (
            f"{module} is recorded as known-bad ({reason}) but now analyses "
            "cleanly - drop it from UCL_KNOWN_BAD")
        pytest.xfail(f"{module}: {reason}")

    assert catalog.errors == [], [d.message for d in catalog.errors]
    # every fs origin knows where it reads from, every destination where it writes
    for origin in catalog.tables_of(KIND_ORIGIN):
        if origin.subtype == "fs":
            assert ("lzFolders" in origin.properties
                    or "dataFolders" in origin.properties), origin.fqn
    for dest in catalog.tables_of(KIND_DESTINATION):
        assert "saveDataFolder" in dest.properties or "tableName" in dest.properties, dest.fqn
        assert "${" not in str(dest.properties.get("saveDataFolder", "")), dest.fqn
