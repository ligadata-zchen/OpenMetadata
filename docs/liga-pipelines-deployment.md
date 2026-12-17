# Deploying the Liga-DI / Liga-BSL build to the `ometadata` cluster

How to build the OpenMetadata server and ingestion images from the
`feature/liga-di-bsl-pipelines` branch (fork `ligadata-zchen/OpenMetadata`, based on `2.1.2`)
and roll them onto the live 2.1.2 deployment at `http://omd.ldpcato.local:8686/` with Helm, then
verify and, if needed, roll back. Design and behaviour: `docs/plans/2026-12-17-liga-di-bsl-pipeline-connectors-design.md`.

**Short answer:** yes, the live service can be upgraded to our own images. The branch is 2.1.2
plus the Liga connectors and **adds no database migration**, so the upgrade is: two image
overrides, one image pull secret, and a DSL volume mounted on the Airflow pods. It is reversed
with `helm rollback` (after deleting any Liga services — see §7).

## 1. What runs today

Read from the cluster on 2026-12-17 (`kubectl` / `helm`, namespace `ometadata`):

| Release | Chart | Revision | Image |
|---|---|---|---|
| `openmetadata` | `open-metadata/openmetadata` 2.1.2 | 21 | `docker.getcollate.io/openmetadata/server:2.1.2` |
| `openmetadata-dependencies` | `open-metadata/openmetadata-dependencies` 2.1.2 | 10 | Airflow 3 (`api-server`, `dag-processor`, `scheduler`, `triggerer`) on `docker.getcollate.io/openmetadata/ingestion:2.1.2` |
| `openmetadata-opensearch`, `opensearch-dashboards` | opensearch 3.8.0 | — | unchanged |

Facts that shape the deployment:

- **Pipeline runner = Airflow** (`pipelineServiceClientConfig.type: airflow`) with
  **`executor: KubernetesExecutor`**: every ingestion run is a *worker pod* started from the
  ingestion image.
- **Test Connection and the Liga *Browse* run inside the Airflow `api-server` process**
  (`openmetadata_managed_apis` `run_automation` executes in-process), not in a worker pod.
- So the DSL/BSL volume must be mounted on **both the `apiServer` and the `workers`** (worker pod
  template). Mounting only on the scheduler is not enough.
- Database: external PostgreSQL `172.16.1.10:5432/ometadata`. Search: in-cluster OpenSearch.
- The `apiServer` already carries `extraVolumes` / `extraVolumeMounts` (DAGs PVC, Kerberos
  config, keytab) and Kerberos sidecars; workers have Kerberos init containers. These must be kept.
- Storage class `csi-cephfs-sc` (ReadWriteMany) exists — used for the DSL volume below.
- Other namespaces pull private `ligadatainc/*` images from Docker Hub with a `regcred` secret;
  **`ometadata` has no `regcred` yet**.

## 2. Prerequisites (build machine)

| Tool | Version | Note |
|---|---|---|
| JDK | 21 | `java -version` |
| Maven | ≥ 3.8 (3.9.9 under `~/.local/opt/apache-maven-3.9.9`) | the system `/mnt/c/apache-maven-3.6.0` is too old |
| Docker + buildx | 29.x | build for `linux/amd64` (cluster nodes) |
| Node / Yarn | Maven downloads its own for the UI build | — |
| Access | Docker Hub push to `ligadatainc` | `docker login` |

Build from a clean checkout of the branch so local leftovers (`env/`, generated files,
`node_modules`) do not leak into the build:

```bash
git clone --branch feature/liga-di-bsl-pipelines https://github.com/ligadata-zchen/OpenMetadata.git om-liga
cd om-liga
export TAG=2.1.2-liga.1            # bump for every rebuild: liga.2, liga.3, ...
export REG=docker.io/ligadatainc
```

## 3. Build the server image

The server image packs the `openmetadata-dist` tarball (backend + UI bundle).

```bash
# 1) backend + UI distribution (Maven builds the UI with its own Node; ~20-40 min)
~/.local/opt/apache-maven-3.9.9/bin/mvn -DskipTests clean package
ls openmetadata-dist/target/openmetadata-*.tar.gz        # must exist

# 2) image (same Dockerfile docker/development/docker-compose.yml uses)
docker buildx build --platform linux/amd64 \
  -f docker/development/Dockerfile \
  -t $REG/openmetadata-server:$TAG \
  --load .
```

The server reads the Liga connection schemas, the `LIGA_SOURCE_BROWSE` workflow type and the
`LigaDI` / `LigaBSL` test-connection definitions from this build; the definitions are seeded on
start-up.

## 4. Build the ingestion (Airflow) image

Use **`ingestion/Dockerfile.ci`** — it installs the ingestion package and the managed APIs **from
this source tree**. `ingestion/Dockerfile` installs the released 2.1.2 wheel from PyPI and would
**not** contain the Liga connectors.

```bash
docker buildx build --platform linux/amd64 \
  -f ingestion/Dockerfile.ci \
  --build-arg INGESTION_DEPENDENCY=all \
  -t $REG/openmetadata-ingestion:$TAG \
  --load .
```

`Dockerfile.ci` regenerates the Pydantic models and compiles the ANTLR grammars, including the
two Liga grammars (`openmetadata-spec/src/main/antlr4/com/ligadata/{didsl,bsl}`) into
`metadata.generated.antlr.liga.*` (that step is part of this branch).

Smoke-test the image before pushing:

```bash
docker run --rm --entrypoint python $REG/openmetadata-ingestion:$TAG -c "
from metadata.ingestion.source.pipeline.ligadi.service_spec import ServiceSpec as DI
from metadata.ingestion.source.pipeline.ligabsl.service_spec import ServiceSpec as BSL
import metadata.generated.antlr.liga.didsl.DIDSLParser, metadata.generated.antlr.liga.bsl.DIDSLParser
import metadata.automations.liga_browse
print('liga ok', DI.metadata_source_class, BSL.metadata_source_class)"
```

## 5. Push

```bash
docker login docker.io                  # an account with push rights on ligadatainc
docker push $REG/openmetadata-server:$TAG
docker push $REG/openmetadata-ingestion:$TAG
```

Keep the repositories private if the code is not to be published.

## 6. Prepare the cluster

### 6.1 Image pull secret in `ometadata`

Copy the existing Docker Hub secret from a namespace that already pulls `ligadatainc` images
(it is not printed):

```bash
kubectl get secret regcred -n flare4-qa -o json \
  | python3 -c "import json,sys; s=json.load(sys.stdin); m=s['metadata']; \
s['metadata']={'name':m['name'],'namespace':'ometadata'}; print(json.dumps(s))" \
  | kubectl apply -f -
kubectl -n ometadata get secret regcred
```

### 6.2 DSL / BSL volume (mounted-volume sources)

Liga-BSL reads a mounted volume by default; Liga-DI can too. Create one RWX CephFS volume and
mount it read-only at the **same path in every pod**: `/opt/liga/dsl` and `/opt/liga/bsl`.

```yaml
# liga-dsl-pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: liga-dsl
  namespace: ometadata
spec:
  accessModes: [ReadWriteMany]
  storageClassName: csi-cephfs-sc
  resources:
    requests:
      storage: 2Gi
```

```bash
kubectl apply -f liga-dsl-pvc.yaml

# load the DSL / BSL folders once (and whenever they change)
kubectl -n ometadata run liga-dsl-loader --image=busybox:1.36 --restart=Never \
  --overrides='{"spec":{"volumes":[{"name":"d","persistentVolumeClaim":{"claimName":"liga-dsl"}}],
  "containers":[{"name":"c","image":"busybox:1.36","command":["sleep","3600"],
  "volumeMounts":[{"name":"d","mountPath":"/data"}]}]}}'
kubectl -n ometadata wait --for=condition=Ready pod/liga-dsl-loader
kubectl -n ometadata exec liga-dsl-loader -- mkdir -p /data/dsl /data/bsl
kubectl -n ometadata cp ./dsls      liga-dsl-loader:/data/dsl/dsls      # e.g. ligameta-poc/dsllineage/dsls
kubectl -n ometadata cp ./envVars   liga-dsl-loader:/data/dsl/envVars
kubectl -n ometadata cp ./bsls/.    liga-dsl-loader:/data/bsl/          # one subfolder per BSL module
kubectl -n ometadata cp ./envVars   liga-dsl-loader:/data/bsl/envVars
kubectl -n ometadata delete pod liga-dsl-loader
```

In the services the **Root Path** is then `/opt/liga/dsl` (Liga-DI, volume source) or
`/opt/liga/bsl` (Liga-BSL).

## 7. Upgrade

Take a database backup first (the upgrade has no migration, but a backup is the rollback of last
resort):

```bash
pg_dump -h 172.16.1.10 -U aif_user -d ometadata -Fc -f ometadata-$(date +%F).dump
```

Save the current values; every upgrade below reuses them and adds only the Liga overrides:

```bash
helm get values openmetadata              -n ometadata -o yaml > om-current.yaml
helm get values openmetadata-dependencies -n ometadata -o yaml > deps-current.yaml
```

### 7.1 Ingestion / Airflow (`openmetadata-dependencies`)

Helm **replaces lists**, it does not merge them. `airflow.apiServer.extraVolumes` and
`extraVolumeMounts` already exist in `deps-current.yaml`; **append** the Liga entries to those
lists in a copy of the file instead of writing new lists in an overlay:

```bash
cp deps-current.yaml deps-liga.yaml
```

Edit `deps-liga.yaml`:

```yaml
airflow:
  images:
    airflow:
      repository: docker.io/ligadatainc/openmetadata-ingestion
      tag: "2.1.2-liga.1"
      pullPolicy: IfNotPresent
  imagePullSecrets:
    - regcred
  apiServer:
    extraVolumes:
      # ... keep every existing entry (dags, config, keytab, ...) and add:
      - name: liga-dsl
        persistentVolumeClaim:
          claimName: liga-dsl
          readOnly: true
    extraVolumeMounts:
      # ... keep every existing entry and add:
      - name: liga-dsl
        mountPath: /opt/liga/dsl
        subPath: dsl
        readOnly: true
      - name: liga-dsl
        mountPath: /opt/liga/bsl
        subPath: bsl
        readOnly: true
  workers:                      # KubernetesExecutor worker pod template
    extraVolumes:
      # ... keep existing entries, if any, and add:
      - name: liga-dsl
        persistentVolumeClaim:
          claimName: liga-dsl
          readOnly: true
    extraVolumeMounts:
      - name: liga-dsl
        mountPath: /opt/liga/dsl
        subPath: dsl
        readOnly: true
      - name: liga-dsl
        mountPath: /opt/liga/bsl
        subPath: bsl
        readOnly: true
```

Check the rendered result before applying — the Kerberos mounts must still be there:

```bash
helm template openmetadata-dependencies open-metadata/openmetadata-dependencies --version 2.1.2 \
  -n ometadata -f deps-liga.yaml > deps-rendered.yaml
grep -n "liga-dsl\|krb5\|keytab\|imagePullSecrets\|openmetadata-ingestion:" deps-rendered.yaml | head -40
helm diff upgrade openmetadata-dependencies open-metadata/openmetadata-dependencies \
  --version 2.1.2 -n ometadata -f deps-liga.yaml        # if the helm-diff plugin is installed
```

Apply:

```bash
helm upgrade openmetadata-dependencies open-metadata/openmetadata-dependencies \
  --version 2.1.2 -n ometadata -f deps-liga.yaml --wait --timeout 15m
```

### 7.2 Server (`openmetadata`)

```yaml
# om-liga.yaml  (overlay on om-current.yaml)
image:
  repository: docker.io/ligadatainc/openmetadata-server
  tag: "2.1.2-liga.1"
  pullPolicy: IfNotPresent
imagePullSecrets:
  - name: regcred
```

```bash
helm upgrade openmetadata open-metadata/openmetadata --version 2.1.2 -n ometadata \
  -f om-current.yaml -f om-liga.yaml --wait --timeout 15m
```

Upgrade the dependencies (ingestion) first: the new ingestion image works with the stock server,
and the new server then finds a runner that knows the Liga types.

## 8. Verify

```bash
kubectl -n ometadata get deploy openmetadata openmetadata-dependencies-api-server \
  -o custom-columns='NAME:.metadata.name,IMAGE:.spec.template.spec.containers[0].image'
kubectl -n ometadata exec deploy/openmetadata-dependencies-api-server -c api-server -- ls /opt/liga/bsl
curl -s http://omd.ldpcato.local:8686/api/v1/system/version
```

In the UI (`http://omd.ldpcato.local:8686/`):

1. **Settings → Services → Pipelines → Add**: the **Liga-DI** and **Liga-BSL** tiles are listed.
2. **Liga-BSL**: Mounted Volume, Root Path `/opt/liga/bsl`; **Browse** under *Selected Files /
   Folders* lists the module folders with their DSL file counts; select one or two.
   Database / Storage service: names of your choice (created as Custom services if missing).
3. **Test Connection**: `CheckAccess`, `GetModules`, `ParseDsl`, `CheckTargetServices` pass;
   `CheckCustomProperties` reports what the first run will register.
4. Save, add the Metadata agent, **Run**. Expect one pipeline per module, its tables and
   containers, lineage, and `locationId` on tables/containers (entity *Custom Properties* tab).
5. **Run again**: entity versions must not change (no new versions on an unchanged DSL).
6. **Liga-DI** with the Flare 4 API: Portal URL, DI Base URL, credentials → **Browse** under
   *Environment* lists stage / prod; pick one, Browse *Pipelines*, Test Connection, run.
   Flare must be reachable from the api-server and worker pods; use **DI URL Overrides** with the
   in-cluster `*.flare4-<x>.svc` URLs if the ingress path is not reachable from inside the cluster.

If the ingestion bot is not allowed to create services or register custom properties, Test
Connection says so: grant it, or create the two target services and the `locationId` /
`ligaSource` / `ligaVersion` custom properties once as an admin.

## 9. Roll back

1. **Delete every Liga-DI / Liga-BSL service first** (Settings → Services → Pipelines). The stock
   2.1.2 server does not know the `LigaDI` / `LigaBSL` types and fails to read services stored
   with them. Tables, containers, lineage and custom properties the Liga services wrote stay and
   are readable by the stock server.
2. Roll the releases back to the revisions recorded in §1 (or `helm history` for the latest good ones):

```bash
helm rollback openmetadata 21 -n ometadata --wait
helm rollback openmetadata-dependencies 10 -n ometadata --wait
```

The `liga-dsl` PVC and the `regcred` secret can stay; they are unused by the stock images.

## 10. Rebuilding after a change

Bump `TAG` (`2.1.2-liga.2`, ...), repeat §3–§5, then change only the two `tag` values in
`deps-liga.yaml` / `om-liga.yaml` and repeat §7. Never reuse a tag: with `IfNotPresent` a node
keeps running the old image under the same tag.

To move to a newer upstream OpenMetadata later, rebase the branch on the new upstream release
branch, rebuild both images with a matching tag (`<version>-liga.N`) and upgrade with the chart
of that version; that path includes upstream's own database migrations.
