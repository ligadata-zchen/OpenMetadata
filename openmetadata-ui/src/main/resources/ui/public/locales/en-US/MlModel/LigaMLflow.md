# Liga-MLflow
In this section, we provide guides and references to use the Liga-MLflow connector.

Liga-MLflow reads an MLflow tracking server over its REST API - MLflow 2.x and 3.x alike, no version to choose - and publishes the registered models as ML models, the experiments as pipelines with their recent runs, and the lineage between data, notebook environments, experiments and models.

Experiments go to a pipeline service this agent creates when it is missing (a Custom Pipeline service named `<service>_experiments` by default, with no connection and no agent of its own), so MLflow is configured only here.

## Requirements

- The ingestion runner can reach the MLflow API. Nothing is written to MLflow.
- The user can read experiments, runs and registered models.
- Data lineage needs runs that log their inputs (`mlflow.log_input`) or carry `aifabric.inputs` / `aifabric.outputs` tags; environment lineage needs runs tagged with their notebook image (the AI Fabric notebook helper does both).

## Connection Details

$$section
### MLflow API URL $(id="apiUrl")
MLflow server base, e.g. `http://mlflow:8686`, or the full API URL ending in `/api/2.0/mlflow`. A server running behind `--static-prefix` (only `ajax-api` served) is detected.
$$

$$section
### MLflow UI URL $(id="uiUrl")
MLflow UI base used for the links from OpenMetadata to models and experiments. Defaults to the API URL.
$$

$$section
### Username $(id="username")
MLflow user, for a server with basic authentication.
$$

$$section
### Password $(id="password")
Password of the MLflow user. Stored encrypted.
$$

$$section
### Token $(id="token")
Bearer token, instead of the Username and Password. Stored encrypted.
$$

$$section
### Timeout $(id="timeout")
HTTP timeout in seconds.
$$

$$section
### Verify SSL $(id="verifySSL")
`validate` checks the certificate against the CA certificate below, `ignore` skips the check (for a self-signed certificate), `no-ssl` uses the default certificate store.
$$

$$section
### SSL Config $(id="sslConfig")
CA certificate used when Verify SSL is `validate`.
$$

$$section
### Include Experiments $(id="includeExperiments")
Publish the experiments as pipelines, their recent runs as pipeline runs, and the data and model lineage of those runs.
$$

$$section
### Experiments Pipeline Service $(id="experimentPipelineServiceName")
Pipeline service the experiments are published to; created when it does not exist. Empty means `<service>_experiments`.
$$

$$section
### Max Runs per Experiment $(id="maxRunsPerExperiment")
Most recent runs read per experiment.
$$

$$section
### Environment Service $(id="environmentServiceName")
Liga-JupyterHub service whose environments (with their notebook images) are linked to the experiments whose runs used those images. Empty: no environment lineage.
$$

$$section
### ML Model Filter Pattern $(id="mlModelFilterPattern")
Regex to include or exclude registered models by name.
$$

$$section
### Experiment Filter Pattern $(id="experimentFilterPattern")
Regex to include or exclude experiments by name.
$$
