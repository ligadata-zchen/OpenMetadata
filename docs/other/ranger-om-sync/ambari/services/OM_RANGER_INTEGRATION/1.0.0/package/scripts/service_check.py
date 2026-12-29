from resource_management import Script

class ServiceCheck(Script):
    def service_check(self, env):
        raise RuntimeError("Skeleton: implement authenticated connectivity and job health checks before use")

if __name__ == "__main__":
    ServiceCheck().execute()
