# Liga-JupyterHub
In this section, we provide guides and references to use the Liga-JupyterHub connector.

Liga-JupyterHub publishes the notebook environments of a JupyterHub - one pipeline per spawn profile, with its image, resources and a `ligaImages` custom property - and records each user server start as a run of its environment. Liga-MLflow uses `ligaImages` to link an environment to the experiments run in it.

OpenMetadata has no environment or notebook entity, so environments are pipelines of a pipeline service.

## Requirements

- The ingestion runner can reach the hub. Nothing is started, stopped or written on the hub.
- A hub account to read the spawn page (the profiles). Listing user servers needs an admin account, or an API Token with `read:users` and `read:servers`.
- Profile images (optional): read access to the image-puller DaemonSet and the pods of the hub namespace. The hub's secrets are never read.

## Connection Details

$$section
### JupyterHub URL $(id="hubUrl")
Hub URL, e.g. `http://aifabric:8686`, `.../hub` or `.../hub/spawn`.
$$

$$section
### Username $(id="username")
Hub account used to log in and read the spawn page.
$$

$$section
### Password $(id="password")
Password of the hub account. Stored encrypted.
$$

$$section
### API Token $(id="apiToken")
Hub API token with `read:users` and `read:servers`, to list user servers without an admin login. Stored encrypted.
$$

$$section
### Kubernetes $(id="kubernetes")
Read each profile's image from the image-puller DaemonSet (`profilelist-<N>` is the image of profile N), and the node and resources of running servers. Uses the runner's in-cluster service account, else its kubeconfig.
$$

$$section
### Enabled $(id="enabled")
Read the profile images from Kubernetes. Without it, only images offered as choices on the spawn page are known.
$$

$$section
### Namespace $(id="namespace")
Namespace of the JupyterHub deployment.
$$

$$section
### Image Puller DaemonSet $(id="imagePullerName")
Name of the continuous image-puller DaemonSet.
$$

$$section
### Include User Servers $(id="includeServers")
Record user server starts as runs of their environment: running while the server is up, successful once it stopped.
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
### Default Pipeline Filter Pattern $(id="pipelineFilterPattern")
Regex to include or exclude environments by name (the profile slug).
$$
