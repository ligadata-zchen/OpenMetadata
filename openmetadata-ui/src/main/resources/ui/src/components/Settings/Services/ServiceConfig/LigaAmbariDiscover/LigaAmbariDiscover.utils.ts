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
import { AmbariDiscovery } from '../../../../../generated/entity/automations/response/ligaSourceBrowseResponse';
import { DatabaseServiceType } from '../../../../../generated/entity/services/databaseService';
import { MetadataServiceType } from '../../../../../generated/entity/services/metadataService';

type FormSection = Record<string, unknown>;

/**
 * What the Ambari discovery fills in a Liga Hadoop form: the cluster name everywhere, the NameNodes
 * for Liga-HDFS and Liga-HBase, the HBase root for Liga-HBase and the Ranger Admin URL for
 * Liga-Ranger. Values the cluster does not report are left as they are.
 */
export const discoveryPatch = (
  connectionType: string,
  discovery: AmbariDiscovery,
  formData: FormSection
): FormSection => {
  const ambari = (formData.ambari ?? {}) as FormSection;
  const patch: FormSection = {
    ambari: { ...ambari, clusterName: discovery.cluster ?? ambari.clusterName },
  };
  const isRanger = connectionType === MetadataServiceType.LigaRanger;

  if (!isRanger && discovery.namenodeUrls?.length) {
    patch.namenodeUrls = discovery.namenodeUrls;
  }
  if (
    connectionType === DatabaseServiceType.LigaHBase &&
    discovery.hbaseRootDir
  ) {
    patch.hbaseRootDir = discovery.hbaseRootDir;
  }
  if (isRanger && discovery.rangerUrl) {
    patch.hostPort = discovery.rangerUrl;
  }

  return patch;
};
