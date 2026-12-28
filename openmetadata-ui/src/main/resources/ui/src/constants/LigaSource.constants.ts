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
import { BrowseAction } from '../generated/entity/automations/ligaSourceBrowseRequest';
import { PipelineServiceType } from '../generated/entity/services/pipelineService';

export const LIGA_SOURCE_PICKER_FIELD = 'LigaSourcePicker';

// The runner answers a listing within seconds; a minute covers a cold Flare login.
export const LIGA_BROWSE_TIMEOUT_MS = 60_000;

const LIGA_SERVICE_TYPES = new Set<string>([
  PipelineServiceType.LigaDI,
  PipelineServiceType.LigaBSL,
]);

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
