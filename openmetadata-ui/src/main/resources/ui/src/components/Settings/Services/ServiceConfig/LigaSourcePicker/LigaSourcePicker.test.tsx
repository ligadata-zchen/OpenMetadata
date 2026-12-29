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
import { Kind } from '../../../../../generated/entity/automations/response/ligaSourceBrowseResponse';
import { browseLigaSource } from '../../../../../rest/ligaSourceAPI';
import LigaSourcePicker from './LigaSourcePicker';
import { parentPath } from './LigaSourcePicker.utils';

jest.mock('../../../../../rest/ligaSourceAPI', () => ({
  browseLigaSource: jest.fn(),
}));

jest.mock('../../../../../utils/ToastUtils', () => ({
  showErrorToast: jest.fn(),
}));

const LIGA_CONTEXT = {
  connectionType: 'LigaBSL',
  config: { type: 'LigaBSL', dslSource: { rootPath: '/opt/bsl' } },
  serviceName: 'bsl_prod',
};

const DefaultField = () => <span data-testid="default-field" />;

const renderPicker = (
  action: BrowseAction,
  overrides: Partial<FieldProps> = {}
) => {
  const onChange = jest.fn();
  const props = {
    disabled: false,
    readonly: false,
    formData: undefined,
    name: 'field',
    schema: { type: 'string' },
    idSchema: { $id: 'root/field' },
    uiSchema: { 'ui:field': 'LigaSourcePicker', 'ui:options': { action } },
    onChange,
    registry: {
      fields: { StringField: DefaultField, ArrayField: DefaultField },
      formContext: { ligaSource: LIGA_CONTEXT },
    },
    ...overrides,
  } as unknown as FieldProps;

  render(<LigaSourcePicker {...props} />);

  return { onChange };
};

describe('LigaSourcePicker', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('keeps the default input so a value can still be typed', () => {
    renderPicker(BrowseAction.ListEnvironments);

    expect(screen.getByTestId('default-field')).toBeInTheDocument();
  });

  it('lists the Flare environments and stores the selected name', async () => {
    (browseLigaSource as jest.Mock).mockResolvedValue({
      items: [
        { id: 'e1', name: 'prod', kind: Kind.Environment },
        { id: 'e2', name: 'stage', kind: Kind.Environment },
      ],
    });
    const { onChange } = renderPicker(BrowseAction.ListEnvironments);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListEnvironments}`)
    );
    fireEvent.click(await screen.findByTestId('liga-source-select-e2'));

    expect(browseLigaSource).toHaveBeenCalledWith(
      { ...LIGA_CONTEXT, action: BrowseAction.ListEnvironments, path: '' },
      expect.any(AbortSignal)
    );
    expect(onChange).toHaveBeenCalledWith('stage');
  });

  it('marks the stored environment as selected whether it holds the name or the id', async () => {
    (browseLigaSource as jest.Mock).mockResolvedValue({
      items: [
        { id: 'e1', name: 'prod', kind: Kind.Environment },
        { id: 'e2', name: 'stage', kind: Kind.Environment },
      ],
    });
    renderPicker(BrowseAction.ListEnvironments, {
      formData: 'e1',
    } as Partial<FieldProps>);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListEnvironments}`)
    );

    expect(await screen.findByTestId('liga-source-select-e1')).toBeDisabled();
    expect(screen.getByTestId('liga-source-select-e2')).toBeEnabled();
  });

  it('adds a selected module folder to the list without duplicates', async () => {
    (browseLigaSource as jest.Mock).mockResolvedValue({
      items: [
        {
          id: 'bsls/voice',
          name: 'voice',
          kind: Kind.Folder,
          path: 'bsls/voice',
          dslFileCount: 6,
        },
        {
          id: 'bsls/sms',
          name: 'sms',
          kind: Kind.Folder,
          path: 'bsls/sms',
          dslFileCount: 3,
        },
      ],
    });
    const { onChange } = renderPicker(BrowseAction.ListFolder, {
      schema: { type: 'array', items: { type: 'string' } },
      formData: ['bsls/voice'],
    } as Partial<FieldProps>);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListFolder}`)
    );

    expect(
      await screen.findByTestId('liga-source-select-bsls/voice')
    ).toBeDisabled();

    fireEvent.click(screen.getByTestId('liga-source-select-bsls/sms'));

    expect(onChange).toHaveBeenCalledWith(['bsls/voice', 'bsls/sms']);
  });

  it('opens a folder and goes back to its parent', async () => {
    (browseLigaSource as jest.Mock).mockResolvedValue({
      items: [{ id: 'bsls', name: 'bsls', kind: Kind.Folder, path: 'bsls' }],
    });
    renderPicker(BrowseAction.ListFolder, {
      schema: { type: 'array', items: { type: 'string' } },
    } as Partial<FieldProps>);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListFolder}`)
    );
    fireEvent.click(await screen.findByTestId('liga-source-open-bsls'));
    await waitFor(() =>
      expect(browseLigaSource).toHaveBeenLastCalledWith(
        expect.objectContaining({ path: 'bsls' }),
        expect.any(AbortSignal)
      )
    );
    fireEvent.click(screen.getByTestId('liga-source-back'));

    await waitFor(() =>
      expect(browseLigaSource).toHaveBeenLastCalledWith(
        expect.objectContaining({ path: '' }),
        expect.any(AbortSignal)
      )
    );
  });

  it('shows the error the runner reported', async () => {
    (browseLigaSource as jest.Mock).mockResolvedValue({
      items: [],
      error: '[../] is outside the Root Path',
    });
    renderPicker(BrowseAction.ListFolder);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListFolder}`)
    );

    expect(
      await screen.findByText('[../] is outside the Root Path')
    ).toBeInTheDocument();
  });

  it('previews a DSL file of the volume without selecting it', async () => {
    (browseLigaSource as jest.Mock)
      .mockResolvedValueOnce({
        items: [
          {
            id: 'bsls/vas/ucl.vas.entity.dsl',
            name: 'ucl.vas.entity.dsl',
            kind: Kind.File,
            path: 'bsls/vas/ucl.vas.entity.dsl',
          },
          { id: 'bsls/sms', name: 'sms', kind: Kind.Folder, path: 'bsls/sms' },
        ],
      })
      .mockResolvedValueOnce({ items: [], content: 'entity vas { }' });
    const { onChange } = renderPicker(BrowseAction.ListFolder, {
      schema: { type: 'array', items: { type: 'string' } },
    } as Partial<FieldProps>);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListFolder}`)
    );
    fireEvent.click(
      await screen.findByTestId(
        'liga-source-preview-bsls/vas/ucl.vas.entity.dsl'
      )
    );

    expect(await screen.findByText('entity vas { }')).toBeInTheDocument();
    expect(browseLigaSource).toHaveBeenLastCalledWith(
      {
        ...LIGA_CONTEXT,
        action: BrowseAction.Preview,
        path: 'bsls/vas/ucl.vas.entity.dsl',
      },
      expect.any(AbortSignal)
    );
    expect(
      screen.queryByTestId('liga-source-preview-bsls/sms')
    ).not.toBeInTheDocument();
    expect(onChange).not.toHaveBeenCalled();
  });

  it('previews a deployed Flare pipeline and says when the text was cut', async () => {
    (browseLigaSource as jest.Mock)
      .mockResolvedValueOnce({
        items: [{ id: 'CCN_CDR', name: 'CCN_CDR', kind: Kind.Pipeline }],
      })
      .mockResolvedValueOnce({
        items: [],
        content: 'pipeline CCN_CDR',
        truncated: true,
      });
    renderPicker(BrowseAction.ListPipelines, {
      schema: { type: 'array', items: { type: 'string' } },
    } as Partial<FieldProps>);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListPipelines}`)
    );
    fireEvent.click(await screen.findByTestId('liga-source-preview-CCN_CDR'));

    expect(await screen.findByText('pipeline CCN_CDR')).toBeInTheDocument();
    expect(
      screen.getByText('message.dsl-preview-truncated')
    ).toBeInTheDocument();
  });

  it('shows why a preview failed', async () => {
    (browseLigaSource as jest.Mock)
      .mockResolvedValueOnce({
        items: [{ id: 'CCN_CDR', name: 'CCN_CDR', kind: Kind.Pipeline }],
      })
      .mockResolvedValueOnce({
        items: [],
        error: 'Pick an environment first',
      });
    renderPicker(BrowseAction.ListPipelines, {
      schema: { type: 'array', items: { type: 'string' } },
    } as Partial<FieldProps>);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListPipelines}`)
    );
    fireEvent.click(await screen.findByTestId('liga-source-preview-CCN_CDR'));

    expect(
      await screen.findByText('Pick an environment first')
    ).toBeInTheDocument();
  });

  it('lists the BSL Designer BSLs and stores the selected name', async () => {
    (browseLigaSource as jest.Mock).mockResolvedValue({
      items: [
        { id: 'b-1', name: 'DLH_DIM_SBSCRPTN', kind: Kind.Bsl, version: '1' },
        { id: 'b-2', name: 'ATHRZD_PRSN', kind: Kind.Bsl, version: '1' },
      ],
    });
    const { onChange } = renderPicker(BrowseAction.ListBsls, {
      schema: { type: 'array', items: { type: 'string' } },
      formData: ['ATHRZD_PRSN'],
    } as Partial<FieldProps>);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListBsls}`)
    );

    expect(await screen.findByTestId('liga-source-select-b-2')).toBeDisabled();

    fireEvent.click(screen.getByTestId('liga-source-select-b-1'));

    expect(onChange).toHaveBeenCalledWith(['ATHRZD_PRSN', 'DLH_DIM_SBSCRPTN']);
  });

  it('previews a BSL by name', async () => {
    (browseLigaSource as jest.Mock)
      .mockResolvedValueOnce({
        items: [{ id: 'b-1', name: 'DLH_DIM_SBSCRPTN', kind: Kind.Bsl }],
      })
      .mockResolvedValueOnce({ items: [], content: '// DLH.entity.dsl' });
    renderPicker(BrowseAction.ListBsls, {
      schema: { type: 'array', items: { type: 'string' } },
    } as Partial<FieldProps>);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListBsls}`)
    );
    fireEvent.click(await screen.findByTestId('liga-source-preview-b-1'));

    expect(await screen.findByText('// DLH.entity.dsl')).toBeInTheDocument();
    expect(browseLigaSource).toHaveBeenLastCalledWith(
      expect.objectContaining({
        action: BrowseAction.Preview,
        path: 'DLH_DIM_SBSCRPTN',
      }),
      expect.any(AbortSignal)
    );
  });

  it('marks HDFS datasets, previews them and goes up to the HDFS root', async () => {
    (browseLigaSource as jest.Mock)
      .mockResolvedValueOnce({
        items: [
          {
            id: '/user/ldprod/cdr',
            name: 'cdr',
            kind: Kind.Dataset,
            path: '/user/ldprod/cdr',
            description: 'dataset, partitioned by date_key',
          },
          {
            id: '/user/ldprod/raw',
            name: 'raw',
            kind: Kind.Folder,
            path: '/user/ldprod/raw',
          },
        ],
      })
      .mockResolvedValueOnce({ items: [], content: 'Columns (4):' })
      .mockResolvedValue({ items: [] });
    renderPicker(BrowseAction.ListFolder, {
      schema: { type: 'array', items: { type: 'string' } },
    } as Partial<FieldProps>);

    fireEvent.click(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListFolder}`)
    );

    expect(
      await screen.findByText('dataset, partitioned by date_key')
    ).toBeInTheDocument();
    expect(
      screen.queryByTestId('liga-source-open-/user/ldprod/cdr')
    ).not.toBeInTheDocument();
    expect(screen.queryByText(/label.file-plural/)).not.toBeInTheDocument();

    fireEvent.click(screen.getByTestId('liga-source-preview-/user/ldprod/cdr'));

    expect(await screen.findByText('Columns (4):')).toBeInTheDocument();
  });

  it('finds the parent of HDFS and volume paths', () => {
    expect(parentPath('/user/ldprod')).toBe('/user');
    expect(parentPath('/user')).toBe('/');
    expect(parentPath('bsls/vas')).toBe('bsls');
    expect(parentPath('bsls')).toBe('');
  });

  it('cannot browse outside a Liga service form', () => {
    renderPicker(BrowseAction.ListEnvironments, {
      registry: {
        fields: { StringField: DefaultField, ArrayField: DefaultField },
        formContext: {},
      },
    } as unknown as Partial<FieldProps>);

    expect(
      screen.getByTestId(`liga-source-browse-${BrowseAction.ListEnvironments}`)
    ).toBeDisabled();
  });
});
