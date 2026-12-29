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
import {
  BrowseAction,
  ServiceType,
} from '../generated/entity/automations/ligaSourceBrowseRequest';
import { DatabaseServiceType } from '../generated/entity/services/databaseService';
import { MetadataServiceType } from '../generated/entity/services/metadataService';
import { PipelineServiceType } from '../generated/entity/services/pipelineService';
import { StorageServiceType } from '../generated/entity/services/storageService';

export const LIGA_SOURCE_PICKER_FIELD = 'LigaSourcePicker';
export const LIGA_AMBARI_DISCOVER_FIELD = 'LigaAmbariDiscover';

// The runner answers a listing within seconds; a minute covers a cold Flare login.
export const LIGA_BROWSE_TIMEOUT_MS = 60_000;

const LIGA_SERVICE_TYPES = new Set<string>([
  PipelineServiceType.LigaDI,
  PipelineServiceType.LigaBSL,
  StorageServiceType.LigaHDFS,
  DatabaseServiceType.LigaHBase,
  MetadataServiceType.LigaRanger,
]);

/** The service category of each Liga Hadoop connection (Liga-DI / Liga-BSL are pipelines). */
const LIGA_HADOOP_SERVICE_CATEGORIES: Record<string, ServiceType> = {
  [StorageServiceType.LigaHDFS]: ServiceType.Storage,
  [DatabaseServiceType.LigaHBase]: ServiceType.Database,
  [MetadataServiceType.LigaRanger]: ServiceType.Metadata,
};

/** Whether a Liga connection is a Hadoop one (Liga-HDFS, Liga-HBase, Liga-Ranger) rather than a pipeline one. */
export const isLigaHadoopServiceType = (serviceType: string) =>
  serviceType in LIGA_HADOOP_SERVICE_CATEGORIES;

/** The service category a Liga browse request carries for a connection type. */
export const ligaServiceCategory = (serviceType: string) =>
  LIGA_HADOOP_SERVICE_CATEGORIES[serviceType] ?? ServiceType.Pipeline;

export const isLigaServiceType = (serviceType: string) =>
  LIGA_SERVICE_TYPES.has(serviceType);

const pickerFor = (action: BrowseAction) => ({
  'ui:field': LIGA_SOURCE_PICKER_FIELD,
  'ui:options': { action },
});

/** Binds the pickers to the Liga connection form's source fields. */
export const LIGA_SOURCE_UI_SCHEMA = {
  dslSource: {
    sourceType: { 'ui:widget': 'hidden', 'ui:hideError': true },
    environment: pickerFor(BrowseAction.ListEnvironments),
    environmentName: { 'ui:widget': 'hidden', 'ui:hideError': true },
    pipelines: pickerFor(BrowseAction.ListPipelines),
    selections: pickerFor(BrowseAction.ListFolder),
    bsls: pickerFor(BrowseAction.ListBsls),
  },
};

/** Adds "Discover from Ambari" to the Ambari section of the Liga Hadoop forms. */
export const LIGA_AMBARI_UI_SCHEMA = {
  ambari: { 'ui:field': LIGA_AMBARI_DISCOVER_FIELD },
};

/** Binds the HDFS folder picker and the Ambari discovery to the Liga-HDFS connection form. */
export const LIGA_HDFS_UI_SCHEMA = {
  ...LIGA_AMBARI_UI_SCHEMA,
  hdfsRoots: pickerFor(BrowseAction.ListFolder),
};
