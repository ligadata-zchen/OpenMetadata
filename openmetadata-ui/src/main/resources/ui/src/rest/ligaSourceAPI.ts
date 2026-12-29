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
import cryptoRandomString from 'crypto-random-string-with-promisify-polyfill';
import {
  isLigaStorageServiceType,
  LIGA_BROWSE_TIMEOUT_MS,
} from '../constants/LigaSource.constants';
import {
  FETCH_INTERVAL,
  WORKFLOW_COMPLETE_STATUS,
} from '../constants/ServiceType.constant';
import {
  CreateWorkflow,
  WorkflowType,
} from '../generated/api/automations/createWorkflow';
import {
  BrowseAction,
  ServiceType,
} from '../generated/entity/automations/ligaSourceBrowseRequest';
import { LigaSourceBrowseResponse } from '../generated/entity/automations/response/ligaSourceBrowseResponse';
import {
  Workflow,
  WorkflowStatus,
} from '../generated/entity/automations/workflow';
import {
  addWorkflow,
  deleteWorkflowById,
  getWorkflowById,
  triggerWorkflowById,
} from './workflowAPI';

export interface LigaBrowseParams {
  action: BrowseAction;
  connectionType: string;
  config: Record<string, unknown>;
  path?: string;
  serviceName?: string;
  ingestionRunner?: string;
}

const sleep = (milliseconds: number) =>
  new Promise((resolve) => setTimeout(resolve, milliseconds));

const waitForCompletion = async (
  workflowId: string,
  signal: AbortSignal,
  deadline: number
): Promise<Workflow> => {
  const workflow = await getWorkflowById(workflowId, signal);
  const isComplete = WORKFLOW_COMPLETE_STATUS.includes(
    workflow.status as WorkflowStatus
  );
  if (isComplete) {
    return workflow;
  }
  if (Date.now() > deadline) {
    throw new Error('The ingestion runner did not answer in time');
  }
  await sleep(FETCH_INTERVAL);

  return waitForCompletion(workflowId, signal, deadline);
};

type ConfigSection = Record<string, unknown>;

/**
 * The runner validates a browse request against the whole connection schema, yet browsing
 * is how the form gets filled: the Flare environment is picked from LIST_ENVIRONMENTS and
 * the publish targets are never read. Blank values satisfy those required fields; the
 * runner still answers LIST_PIPELINES without an environment with "Pick an environment".
 * A storage connection (Liga-HDFS) has neither, and is sent as entered.
 */
const browsableConfig = (
  connectionType: string,
  config: ConfigSection
): ConfigSection => {
  if (isLigaStorageServiceType(connectionType)) {
    return config;
  }
  const dslSource = config.dslSource as ConfigSection | undefined;
  const publish = (config.publish ?? {}) as ConfigSection;

  return {
    ...config,
    ...(dslSource && {
      dslSource:
        dslSource.sourceType === 'Flare'
          ? { ...dslSource, environment: dslSource.environment ?? '' }
          : dslSource,
    }),
    publish: {
      ...publish,
      databaseServiceName: publish.databaseServiceName ?? '',
      storageServiceName: publish.storageServiceName ?? '',
    },
  };
};

const browseWorkflow = (params: LigaBrowseParams): CreateWorkflow => ({
  name: `liga-browse-${cryptoRandomString({
    length: 8,
    type: 'alphanumeric',
  })}`,
  workflowType: WorkflowType.LigaSourceBrowse,
  request: {
    action: params.action,
    connectionType: params.connectionType,
    serviceType: isLigaStorageServiceType(params.connectionType)
      ? ServiceType.Storage
      : ServiceType.Pipeline,
    connection: {
      config: browsableConfig(params.connectionType, params.config),
    },
    path: params.path ?? '',
    ...(params.serviceName && { serviceName: params.serviceName }),
    ...(params.ingestionRunner && { ingestionRunner: params.ingestionRunner }),
  } as CreateWorkflow['request'],
});

/**
 * Lists what a Liga source offers. The listing runs on the ingestion runner (the
 * only place that reaches Flare and the mounted volume) as an automation workflow,
 * which is always deleted afterwards.
 */
export const browseLigaSource = async (
  params: LigaBrowseParams,
  signal: AbortSignal
): Promise<LigaSourceBrowseResponse> => {
  const workflow = await addWorkflow(browseWorkflow(params), signal);
  try {
    await triggerWorkflowById(workflow.id, signal);
    const completed = await waitForCompletion(
      workflow.id,
      signal,
      Date.now() + LIGA_BROWSE_TIMEOUT_MS
    );

    return (completed.response ?? { items: [] }) as LigaSourceBrowseResponse;
  } finally {
    await deleteWorkflowById(workflow.id, true);
  }
};
