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
import { FETCH_INTERVAL } from '../constants/ServiceType.constant';
import { WorkflowType } from '../generated/api/automations/createWorkflow';
import {
  BrowseAction,
  ServiceType,
} from '../generated/entity/automations/ligaSourceBrowseRequest';
import { WorkflowStatus } from '../generated/entity/automations/workflow';
import { browseLigaSource } from './ligaSourceAPI';
import {
  addWorkflow,
  deleteWorkflowById,
  getWorkflowById,
  triggerWorkflowById,
} from './workflowAPI';

jest.mock('./workflowAPI', () => ({
  addWorkflow: jest.fn(),
  deleteWorkflowById: jest.fn(),
  getWorkflowById: jest.fn(),
  triggerWorkflowById: jest.fn(),
}));

const PARAMS = {
  action: BrowseAction.ListFolder,
  connectionType: 'LigaBSL',
  config: { type: 'LigaBSL' },
  path: 'bsls',
  serviceName: 'bsl_prod',
};
const RESPONSE = {
  items: [{ id: 'bsls/voice', name: 'voice', kind: 'folder' }],
};

describe('browseLigaSource', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (addWorkflow as jest.Mock).mockResolvedValue({ id: 'wf-1' });
    (triggerWorkflowById as jest.Mock).mockResolvedValue(200);
  });

  it('runs a Liga browse workflow and returns its response', async () => {
    (getWorkflowById as jest.Mock).mockResolvedValue({
      status: WorkflowStatus.Successful,
      response: RESPONSE,
    });

    const response = await browseLigaSource(
      PARAMS,
      new AbortController().signal
    );

    expect(response).toEqual(RESPONSE);
    expect(addWorkflow).toHaveBeenCalledWith(
      expect.objectContaining({
        workflowType: WorkflowType.LigaSourceBrowse,
        request: {
          action: BrowseAction.ListFolder,
          connectionType: 'LigaBSL',
          serviceType: ServiceType.Pipeline,
          connection: {
            config: {
              type: 'LigaBSL',
              publish: { databaseServiceName: '', storageServiceName: '' },
            },
          },
          path: 'bsls',
          serviceName: 'bsl_prod',
        },
      }),
      expect.any(AbortSignal)
    );
    expect(deleteWorkflowById).toHaveBeenCalledWith('wf-1', true);
  });

  it('sends a half-filled Flare form so environments can be listed before one is picked', async () => {
    (getWorkflowById as jest.Mock).mockResolvedValue({
      status: WorkflowStatus.Successful,
      response: RESPONSE,
    });

    await browseLigaSource(
      {
        action: BrowseAction.ListEnvironments,
        connectionType: 'LigaDI',
        config: {
          type: 'LigaDI',
          dslSource: { sourceType: 'Flare', portalUrl: 'http://flare' },
          publish: { databaseServiceName: 'liga_db' },
        },
      },
      new AbortController().signal
    );

    expect(addWorkflow).toHaveBeenCalledWith(
      expect.objectContaining({
        request: expect.objectContaining({
          connection: {
            config: {
              type: 'LigaDI',
              dslSource: {
                sourceType: 'Flare',
                portalUrl: 'http://flare',
                environment: '',
              },
              publish: {
                databaseServiceName: 'liga_db',
                storageServiceName: '',
              },
            },
          },
        }),
      }),
      expect.any(AbortSignal)
    );
  });

  it('sends a Liga-HDFS connection as entered, as a storage connection', async () => {
    (getWorkflowById as jest.Mock).mockResolvedValue({
      status: WorkflowStatus.Successful,
      response: RESPONSE,
    });
    const config = {
      type: 'LigaHDFS',
      kerberos: { principal: 'om_ingest@LDP.TEST' },
      hdfsRoots: ['/user/ldprod/'],
    };

    await browseLigaSource(
      {
        action: BrowseAction.ListFolder,
        connectionType: 'LigaHDFS',
        config,
        path: '/user/ldprod',
      },
      new AbortController().signal
    );

    expect(addWorkflow).toHaveBeenCalledWith(
      expect.objectContaining({
        request: expect.objectContaining({
          connectionType: 'LigaHDFS',
          serviceType: ServiceType.Storage,
          connection: { config },
          path: '/user/ldprod',
        }),
      }),
      expect.any(AbortSignal)
    );
  });

  it('polls until the runner completes the workflow', async () => {
    jest.useFakeTimers();
    (getWorkflowById as jest.Mock)
      .mockResolvedValueOnce({ status: WorkflowStatus.Running })
      .mockResolvedValueOnce({
        status: WorkflowStatus.Successful,
        response: RESPONSE,
      });

    const pending = browseLigaSource(PARAMS, new AbortController().signal);
    await jest.advanceTimersByTimeAsync(FETCH_INTERVAL);

    await expect(pending).resolves.toEqual(RESPONSE);
    expect(getWorkflowById).toHaveBeenCalledTimes(2);

    jest.useRealTimers();
  });

  it('deletes the workflow even when it cannot be triggered', async () => {
    (triggerWorkflowById as jest.Mock).mockRejectedValue(new Error('denied'));

    await expect(
      browseLigaSource(PARAMS, new AbortController().signal)
    ).rejects.toThrow('denied');

    expect(deleteWorkflowById).toHaveBeenCalledWith('wf-1', true);
  });
});
