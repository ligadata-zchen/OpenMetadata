"""GET-only Ranger/Solr client; OM mutations are limited to JSON Patch."""
import os
from urllib.parse import quote, urlsplit

def session(prefix):
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    s = requests.Session()
    s.trust_env = False
    s.headers["Accept"] = "application/json"
    s.verify = os.getenv(prefix + "_CA_FILE") or True
    mode = os.getenv(prefix + "_AUTH", "jwt" if prefix == "OM" else "kerberos")
    if mode == "kerberos":
        from requests_gssapi import HTTPSPNEGOAuth
        s.auth = HTTPSPNEGOAuth()
    elif mode == "basic":
        s.auth = (os.environ[prefix + "_USER"], os.environ[prefix + "_PASSWORD"])
    elif mode == "jwt" and prefix == "OM":
        s.headers["Authorization"] = "Bearer " + os.environ["OM_TOKEN"]
    else:
        raise ValueError("unsupported authentication mode")
    s.mount("https://", HTTPAdapter(max_retries=Retry(
        total=3, backoff_factor=0.5, status_forcelist=[429, 502, 503, 504],
        allowed_methods={"GET"}, respect_retry_after_header=True)))
    return s

class Client:
    def __init__(self, prefix, transport=None, url=None):
        self.base = (url or os.environ[prefix + "_URL"]).rstrip("/")
        u = urlsplit(self.base)
        if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment:
            raise ValueError(prefix + "_URL must use HTTPS without embedded credentials/query")
        self.s = transport if transport is not None else session(prefix)

    def request(self, method, path, **kwargs):
        r = self.s.request(method, self.base + path, timeout=(10, 60),
                           allow_redirects=False, **kwargs)
        if not 200 <= r.status_code < 300:
            # Do not log URLs with filters or response bodies containing policies.
            raise RuntimeError(f"{method} failed: HTTP {r.status_code}")
        if not r.content:
            return None
        return r.json()

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

class Ranger(Client):
    def __init__(self, **kwargs):
        super().__init__("RANGER", **kwargs)

    def policies(self, service, page_size=100, max_pages=10000):
        # Public API returns a list in upstream; tolerate wrapper used by forks.
        path = "/service/public/v2/api/service/" + quote(service, safe="") + "/policy/"
        seen = set()
        result = []
        for _ in range(max_pages):
            payload = self.get(path, params={"startIndex": len(result),
                                           "pageSize": page_size,
                                           "sortBy": "id", "sortType": "asc"})
            rows = payload if isinstance(payload, list) else payload["policies"]
            if not isinstance(rows, list):
                raise ValueError("invalid policy list")
            if not rows:
                if isinstance(payload, dict) and int(payload.get("totalCount", len(result))) > len(result):
                    raise RuntimeError("incomplete policy response")
                return result
            for p in rows:
                if p.get("service") != service or p.get("id") is None:
                    raise ValueError("unexpected policy identity")
                if p["id"] in seen:
                    raise RuntimeError("repeated policy ID; paging unstable/ignored")
                seen.add(p["id"])
                result.append(p)
            # Continue until empty even if server clamps page size.
            if isinstance(payload, dict) and "totalCount" in payload:
                total = int(payload["totalCount"])
                if len(result) > total:
                    raise RuntimeError("inconsistent policy total")
                if len(result) == total:
                    return result
        raise RuntimeError("policy pagination limit exceeded")

class OM(Client):
    def __init__(self, **kwargs):
        super().__init__("OM", **kwargs)

    def get_asset(self, asset):
        return self.get("/api/v1/" + asset.entity + "/name/" +
                        quote(asset.fqn, safe=""), params={"fields": "extension"})

    def publish(self, asset, values, apply=False):
        entity = self.get_asset(asset)
        prior = entity.get("extension") or {}
        changes = {k: v for k, v in values.items() if prior.get(k) != v}
        if not changes:
            return False
        if entity.get("extension") is None:
            ops = [{"op": "add", "path": "/extension", "value": changes}]
        else:
            ops = [{"op": "add", "path": "/extension/" + k, "value": v}
                   for k, v in changes.items()]
        if apply:
            # Only sync-owned keys. GET immediately precedes PATCH; no universal
            # OM conditional PATCH guarantee. Avoid competing extension writers.
            self.request("PATCH", "/api/v1/" + asset.entity + "/" +
                         quote(entity["id"], safe=""), json=ops,
                         headers={"Content-Type": "application/json-patch+json"})
        return True
