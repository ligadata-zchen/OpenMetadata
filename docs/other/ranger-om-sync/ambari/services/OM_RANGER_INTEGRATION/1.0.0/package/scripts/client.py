"""Skeleton only. No host installs or Kubernetes changes are performed."""
from resource_management import Script

class Client(Script):
    def install(self, env):
        self.configure(env)

    def configure(self, env):
        cfg = self.get_config()["configurations"]["om-ranger-site"]
        for key in ("ranger.admin.url", "solr.audit.url", "om.api.url"):
            if not cfg.get(key, "").startswith("https://"):
                raise ValueError("HTTPS required for " + key)
        print("Configuration validated; external deployment intentionally not wired")

if __name__ == "__main__":
    Client().execute()
