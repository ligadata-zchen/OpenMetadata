/*
 *  Copyright 2026 Collate.
 *  Licensed under the Apache License, Version 2.0 (the "License");
 *  you may not use this file except in compliance with the License.
 *  You may obtain a copy of the License at
 *  http://www.apache.org/licenses/LICENSE-2.0
 *  Unless required by applicable law or agreed to in writing, software
 *  distributed under the License is distributed on an "AS IS" BASIS,
 *  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 *  See the License for the specific language governing permissions and
 *  limitations under the License.
 */
/**
 * Kerberos login of the Liga Hadoop connectors (always on). The keytab is a file mounted on
 * the ingestion runner from a secret; it is never stored in OpenMetadata.
 */
export interface KerberosAuth {
    /**
     * Path of the principal's keytab on the ingestion runner (a mounted secret). Empty: use the
     * runner's ticket cache, kept fresh by the Kerberos renewer sidecar.
     */
    keytabPath?: string;
    /**
     * Path of krb5.conf on the ingestion runner.
     */
    krb5ConfPath?: string;
    /**
     * Kerberos principal of the ingestion account, e.g. om_ingest@LDP.REALM or
     * om_ingest/host@LDP.REALM.
     */
    principal: string;
}
