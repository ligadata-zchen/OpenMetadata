"""Airflow 2.9 / 3.x template; install matching Kubernetes provider.
Do not schedule these and the Helm CronJobs simultaneously.
"""
from datetime import datetime, timezone, timedelta
import os
try:
    from airflow.sdk import DAG
except ImportError:
    from airflow import DAG
from airflow.providers.cncf.kubernetes.operators.pod import KubernetesPodOperator
from kubernetes.client import models as k

NAMESPACE = os.getenv("RANGER_OM_NAMESPACE", "ometadata")
IMAGE = os.getenv("RANGER_OM_IMAGE", "registry.example.com/ranger-om-sync:0.1.0")
for task, interval in (("policy", "*/5 * * * *"), ("audit", "*/10 * * * *")):
    # No write flags by default. Set only after staging acceptance.
    args = [task, "--config", "/config/inventory.json"]
    volumes = [
        k.V1Volume(name="inventory", config_map=k.V1ConfigMapVolumeSource(name="ranger-om-inventory")),
        k.V1Volume(name="kerberos", config_map=k.V1ConfigMapVolumeSource(name="odp-kerberos-config")),
        k.V1Volume(name="ca", config_map=k.V1ConfigMapVolumeSource(name="odp-ca")),
        k.V1Volume(name="keytab", secret=k.V1SecretVolumeSource(secret_name=f"ranger-om-{task}-keytab", default_mode=0o440)),
        k.V1Volume(name="tmp", empty_dir=k.V1EmptyDirVolumeSource(medium="Memory", size_limit="32Mi")),
    ]
    mounts = [k.V1VolumeMount(name=n, mount_path=p, read_only=n != "tmp")
              for n,p in (("inventory","/config"), ("kerberos","/kerberos"),
                          ("ca","/ca"), ("keytab","/keytabs"), ("tmp","/tmp"))]
    env = {"KRB5_CONFIG":"/kerberos/krb5.conf","KRB5CCNAME":"FILE:/tmp/krb5cc",
           "KERBEROS_KEYTAB":"/keytabs/client.keytab", "RANGER_CA_FILE":"/ca/ca.crt",
           "SOLR_CA_FILE":"/ca/ca.crt","OM_CA_FILE":"/ca/ca.crt"}
    with DAG(dag_id=f"ranger_om_{task}", schedule=interval,
             start_date=datetime(2026,1,1,tzinfo=timezone.utc),
             catchup=False, max_active_runs=1, is_paused_upon_creation=True) as dag:
        KubernetesPodOperator(
            task_id="collect", name=f"ranger-om-{task}", namespace=NAMESPACE,
            image=IMAGE, arguments=args, env_vars=env,
            env_from=[k.V1EnvFromSource(secret_ref=k.V1SecretEnvSource(name=f"ranger-om-{task}-env"))],
            volumes=volumes, volume_mounts=mounts,
            security_context=k.V1PodSecurityContext(run_as_non_root=True,run_as_user=10001,run_as_group=10001,fs_group=10001,
                                                   seccomp_profile=k.V1SeccompProfile(type="RuntimeDefault")),
            container_security_context=k.V1SecurityContext(allow_privilege_escalation=False,read_only_root_filesystem=True,
                                                         capabilities=k.V1Capabilities(drop=["ALL"])),
            automount_service_account_token=False,
            container_resources=k.V1ResourceRequirements(requests={"cpu":"100m","memory":"128Mi"},
                                                        limits={"cpu":"1","memory":"512Mi"}),
            get_logs=True, on_finish_action="delete_pod", execution_timeout=timedelta(minutes=15),
        )
    globals()[dag.dag_id] = dag
