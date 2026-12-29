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
import { FieldProps } from '@rjsf/utils';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { BrowseAction } from '../../../../../generated/entity/automations/ligaSourceBrowseRequest';
import { browseLigaSource } from '../../../../../rest/ligaSourceAPI';
import LigaAmbariDiscover from './LigaAmbariDiscover';
import { discoveryPatch } from './LigaAmbariDiscover.utils';

jest.mock('../../../../../rest/ligaSourceAPI', () => ({
  browseLigaSource: jest.fn(),
}));

jest.mock('../../../../../utils/ToastUtils', () => ({
  showErrorToast: jest.fn(),
}));

const DISCOVERY = {
  cluster: 'ldprod',
  stack: 'LDP-4.1.4',
  namenodeUrls: ['http://nn2:50070', 'http://nn1:50070'],
  hbaseRootDir: 'hdfs://ldpns/apps/hbase/data',
  rangerUrl: 'http://ranger:6080',
  problems: ['core-site hadoop.http.authentication.type is simple'],
};

const AMBARI = { ambariUrl: 'http://ambari:8080' };

const ObjectField = () => <span data-testid="object-field" />;

const renderField = (
  connectionType: string,
  formData: Record<string, unknown> = AMBARI
) => {
  const applyFormData = jest.fn();
  const props = {
    disabled: false,
    readonly: false,
    formData,
    name: 'ambari',
    schema: { type: 'object' },
    idSchema: { $id: 'root/ambari' },
    uiSchema: { 'ui:field': 'LigaAmbariDiscover' },
    onChange: jest.fn(),
    registry: {
      fields: { ObjectField },
      formContext: {
        ligaSource: {
          connectionType,
          config: { type: connectionType, ambari: formData },
          applyFormData,
        },
      },
    },
  } as unknown as FieldProps;

  render(<LigaAmbariDiscover {...props} />);

  return { applyFormData };
};

describe('LigaAmbariDiscover', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fills the Liga-HBase form from Ambari and shows the cluster problems', async () => {
    (browseLigaSource as jest.Mock).mockResolvedValue({
      items: [],
      discovery: DISCOVERY,
    });
    const { applyFormData } = renderField('LigaHBase');

    fireEvent.click(screen.getByTestId('liga-ambari-discover'));

    await waitFor(() =>
      expect(applyFormData).toHaveBeenCalledWith({
        ambari: { ...AMBARI, clusterName: 'ldprod' },
        namenodeUrls: DISCOVERY.namenodeUrls,
        hbaseRootDir: DISCOVERY.hbaseRootDir,
      })
    );

    expect(browseLigaSource).toHaveBeenCalledWith(
      expect.objectContaining({
        action: BrowseAction.Discover,
        connectionType: 'LigaHBase',
      }),
      expect.any(AbortSignal)
    );
    expect(screen.getByTestId('liga-ambari-discovered')).toBeInTheDocument();
    expect(screen.getByText(DISCOVERY.problems[0])).toBeInTheDocument();
  });

  it('shows why the discovery failed and changes nothing', async () => {
    (browseLigaSource as jest.Mock).mockResolvedValue({
      items: [],
      error: 'Ambari denied access',
    });
    const { applyFormData } = renderField('LigaHDFS');

    fireEvent.click(screen.getByTestId('liga-ambari-discover'));

    expect(await screen.findByText('Ambari denied access')).toBeInTheDocument();
    expect(applyFormData).not.toHaveBeenCalled();
  });

  it('needs an Ambari URL first', () => {
    renderField('LigaHDFS', {});

    expect(screen.getByTestId('liga-ambari-discover')).toBeDisabled();
  });

  it('fills what each form needs from the discovery', () => {
    expect(discoveryPatch('LigaRanger', DISCOVERY, {})).toEqual({
      ambari: { clusterName: 'ldprod' },
      hostPort: DISCOVERY.rangerUrl,
    });
    expect(discoveryPatch('LigaHDFS', DISCOVERY, { ambari: AMBARI })).toEqual({
      ambari: { ...AMBARI, clusterName: 'ldprod' },
      namenodeUrls: DISCOVERY.namenodeUrls,
    });
    expect(
      discoveryPatch('LigaHDFS', { cluster: 'c' }, { ambari: AMBARI })
    ).toEqual({ ambari: { ...AMBARI, clusterName: 'c' } });
  });
});
