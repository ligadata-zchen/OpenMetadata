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
HTTP settings shared by the AI Fabric clients.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from metadata.generated.schema.security.ssl.verifySSLConfig import VerifySSL
from metadata.utils.ssl_registry import get_verify_ssl_fn

if TYPE_CHECKING:
    from metadata.generated.schema.security.ssl.verifySSLConfig import SslConfig


def verify_for(verify_ssl: VerifySSL | None, ssl_config: SslConfig | None) -> bool | str:
    """The `requests` verify value: a CA bundle path, False to skip, True for the default store."""
    verify = get_verify_ssl_fn(verify_ssl or VerifySSL.no_ssl)(ssl_config)
    return True if verify is None else verify
