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
"""
Kerberos login for the Liga Hadoop connectors. Ported from ligameta-poc ldp/catoldp/kerberos.py.

With a keytab path the connector runs `kinit -kt` into a ticket cache of its own (one per principal
and keytab) and renews it; without one it uses the runner's ticket cache (KRB5CCNAME), which the
Kerberos renewer sidecar keeps fresh. HTTP calls authenticate with SPNEGO (requests-gssapi) using
the credentials of that cache, so nothing is set process-wide except KRB5_CONFIG, which the
Kerberos library only reads from the environment.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from collections.abc import Callable

    from metadata.generated.schema.entity.services.connections.liga.kerberosAuth import Kerberos

logger = ingestion_logger()

RENEW_AFTER_SECONDS = 8 * 3600
COMMAND_TIMEOUT_SECONDS = 30
TICKET_CACHE_SIZE = 16
DEFAULT_KRB5_CONF = "/etc/krb5.conf"


class KerberosError(RuntimeError):
    pass


@dataclass(frozen=True)
class KerberosSettings:
    principal: str
    keytab_path: str | None = None
    krb5_conf: str | None = None

    @classmethod
    def from_config(cls, config: Kerberos) -> KerberosSettings:
        return cls(
            principal=config.principal.strip(),
            keytab_path=(config.keytabPath or "").strip() or None,
            krb5_conf=(config.krb5ConfPath or "").strip() or None,
        )

    @property
    def short_name(self) -> str:
        """`user/host@REALM` -> `user`: the Hadoop user name the principal maps to by default."""
        return self.principal.split("@", 1)[0].split("/", 1)[0]


class KerberosTicket:
    def __init__(
        self,
        settings: KerberosSettings,
        run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.settings = settings
        self._run = run
        self._clock = clock
        self._obtained = 0.0
        self._lock = threading.Lock()

    @property
    def ccache(self) -> str | None:
        """The ticket cache: private with a keytab, else the runner's (None = the Kerberos default)."""
        if self.settings.keytab_path:
            key = hashlib.sha256(f"{self.settings.principal}|{self.settings.keytab_path}".encode()).hexdigest()[:16]
            return f"FILE:{Path(tempfile.gettempdir()) / f'krb5cc_liga_{key}'}"
        return os.environ.get("KRB5CCNAME")

    def _env(self) -> dict[str, str]:
        env = dict(os.environ)
        if self.settings.krb5_conf:
            env["KRB5_CONFIG"] = self.settings.krb5_conf
        if self.ccache:
            env["KRB5CCNAME"] = self.ccache
        return env

    def _command(self, *args: str) -> subprocess.CompletedProcess:
        try:
            return self._run(
                list(args),
                capture_output=True,
                text=True,
                timeout=COMMAND_TIMEOUT_SECONDS,
                env=self._env(),
                check=False,
            )
        except FileNotFoundError as exc:
            raise KerberosError(
                f"{args[0]} not found on the ingestion runner: install the MIT Kerberos client"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise KerberosError(f"{args[0]} timed out after {COMMAND_TIMEOUT_SECONDS}s: is the KDC reachable?") from exc

    def _valid(self) -> bool:
        return self._command("klist", "-s").returncode == 0

    def _kinit(self) -> None:
        keytab = self.settings.keytab_path or ""
        if not Path(keytab).is_file():
            raise KerberosError(f"Keytab not found on the ingestion runner: {keytab}")
        result = self._command("kinit", "-kt", keytab, self.settings.principal)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()[:300]
            raise KerberosError(f"kinit {self.settings.principal} failed: {detail}")
        self._obtained = self._clock()
        logger.info(f"Kerberos ticket obtained for {self.settings.principal}")

    def ensure(self) -> None:
        """A valid ticket for the principal: kinit from the keytab when missing or due for renewal."""
        self._apply_krb5_conf()
        with self._lock:
            if self.settings.keytab_path:
                due = self._clock() - self._obtained >= RENEW_AFTER_SECONDS
                if due or not self._valid():
                    self._kinit()
            elif not self._valid():
                raise KerberosError(
                    f"No Kerberos ticket for {self.settings.principal} on the ingestion runner: "
                    "set the Keytab Path, or run the Kerberos renewer sidecar"
                )

    def _apply_krb5_conf(self) -> None:
        conf = self.settings.krb5_conf
        if conf and conf != DEFAULT_KRB5_CONF and os.environ.get("KRB5_CONFIG") != conf:
            if not Path(conf).is_file():
                raise KerberosError(f"krb5.conf not found on the ingestion runner: {conf}")
            os.environ["KRB5_CONFIG"] = conf

    def http_auth(self) -> Any:
        """A requests auth object doing SPNEGO with this principal's ticket."""
        self.ensure()
        try:
            import gssapi
            from requests_gssapi import OPTIONAL, HTTPSPNEGOAuth
        except ImportError as exc:
            raise KerberosError(
                "requests-gssapi is not installed on the ingestion runner (extra `liga-hadoop`)"
            ) from exc
        store = {"ccache": self.ccache} if self.ccache else None
        name = gssapi.Name(self.settings.principal, gssapi.NameType.kerberos_principal)
        credentials = gssapi.Credentials(name=name, usage="initiate", store=store)
        return HTTPSPNEGOAuth(creds=credentials, mutual_authentication=OPTIONAL)


@lru_cache(maxsize=TICKET_CACHE_SIZE)
def ticket_for(settings: KerberosSettings) -> KerberosTicket:
    """One ticket per principal / keytab / krb5.conf in the process, shared by every connector."""
    return KerberosTicket(settings)
