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
  Badge,
  Box,
  Button,
  HintText,
  Typography,
} from '@openmetadata/ui-core-components';
import { FieldProps } from '@rjsf/utils';
import { AxiosError } from 'axios';
import { omit } from 'lodash';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { BrowseAction } from '../../../../../generated/entity/automations/ligaSourceBrowseRequest';
import {
  BrowseItem,
  Kind,
  LigaSourceBrowseResponse,
} from '../../../../../generated/entity/automations/response/ligaSourceBrowseResponse';
import { browseLigaSource } from '../../../../../rest/ligaSourceAPI';
import { showErrorToast } from '../../../../../utils/ToastUtils';
import LigaDslPreviewDialog from './LigaDslPreviewDialog';
import {
  LigaSourceContext,
  LigaSourcePickerOptions,
} from './LigaSourcePicker.types';
import {
  isItemSelected,
  isPreviewable,
  parentPath,
  previewPath,
  selectedValues,
  selectionValue,
  withSelection,
} from './LigaSourcePicker.utils';

interface LigaSourceItemProps {
  item: BrowseItem;
  isSelected: boolean;
  isDisabled: boolean;
  onOpen: (path: string) => void;
  onPreview: (item: BrowseItem) => void;
  onSelect: (item: BrowseItem) => void;
}

const LigaSourceItem = ({
  item,
  isSelected,
  isDisabled,
  onOpen,
  onPreview,
  onSelect,
}: LigaSourceItemProps) => {
  const { t } = useTranslation();
  const folderDetail =
    item.dslFileCount === undefined
      ? undefined
      : `${t('label.file-plural')}: ${item.dslFileCount}`;
  const detail =
    item.kind === Kind.Folder
      ? folderDetail
      : item.version ?? item.status ?? item.description;

  return (
    <li data-testid={`liga-source-item-${item.id}`}>
      <Box align="center" gap={2} justify="between">
        <Box align="center" gap={2}>
          <Typography size="text-sm">{item.name}</Typography>
          {detail && (
            <Badge color="gray" size="sm" type="pill-color">
              {detail}
            </Badge>
          )}
        </Box>
        <Box gap={1}>
          {item.kind === Kind.Folder && (
            <Button
              color="tertiary"
              data-testid={`liga-source-open-${item.id}`}
              isDisabled={isDisabled}
              size="sm"
              onPress={() => onOpen(item.path ?? item.id)}>
              {t('label.open')}
            </Button>
          )}
          {isPreviewable(item) && (
            <Button
              color="tertiary"
              data-testid={`liga-source-preview-${item.id}`}
              isDisabled={isDisabled}
              size="sm"
              onPress={() => onPreview(item)}>
              {t('label.preview')}
            </Button>
          )}
          <Button
            color="secondary"
            data-testid={`liga-source-select-${item.id}`}
            isDisabled={isDisabled || isSelected}
            size="sm"
            onPress={() => onSelect(item)}>
            {isSelected ? t('label.selected') : t('label.select')}
          </Button>
        </Box>
      </Box>
    </li>
  );
};

interface LigaSourceResultsProps {
  listing: LigaSourceBrowseResponse;
  selected: Set<string>;
  isDisabled: boolean;
  onOpen: (path: string) => void;
  onPreview: (item: BrowseItem) => void;
  onSelect: (item: BrowseItem) => void;
}

const LigaSourceResults = ({
  listing,
  selected,
  isDisabled,
  onOpen,
  onPreview,
  onSelect,
}: LigaSourceResultsProps) => {
  const { t } = useTranslation();
  const items = listing.items ?? [];

  if (listing.error) {
    return <HintText isInvalid>{listing.error}</HintText>;
  }

  return (
    <ul aria-label={t('label.browse')} className="tw:flex tw:flex-col tw:gap-1">
      {items.length === 0 ? (
        <li>
          <Typography size="text-sm">{t('label.no-data-found')}</Typography>
        </li>
      ) : (
        items.map((item) => (
          <LigaSourceItem
            isDisabled={isDisabled}
            isSelected={isItemSelected(selected, item)}
            item={item}
            key={item.id}
            onOpen={onOpen}
            onPreview={onPreview}
            onSelect={onSelect}
          />
        ))
      )}
    </ul>
  );
};

interface LigaSourceToolbarProps {
  action: BrowseAction;
  canBrowse: boolean;
  isLoading: boolean;
  path: string;
  showFolderNavigation: boolean;
  onLoad: (path: string) => void;
}

const LigaSourceToolbar = ({
  action,
  canBrowse,
  isLoading,
  path,
  showFolderNavigation,
  onLoad,
}: LigaSourceToolbarProps) => {
  const { t } = useTranslation();

  return (
    <Box align="center" gap={2}>
      <Button
        color="secondary"
        data-testid={`liga-source-browse-${action}`}
        isDisabled={!canBrowse}
        isLoading={isLoading}
        size="sm"
        onPress={() => onLoad(path)}>
        {t('label.browse')}
      </Button>
      {showFolderNavigation && (
        <>
          <Button
            color="tertiary"
            data-testid="liga-source-back"
            isDisabled={!canBrowse || !path || isLoading}
            size="sm"
            onPress={() => onLoad(parentPath(path))}>
            {t('label.back')}
          </Button>
          <Typography size="text-sm">{path || t('label.root')}</Typography>
        </>
      )}
    </Box>
  );
};

/**
 * RJSF field for the Liga-DI / Liga-BSL source: the usual input (or chips, for a
 * list) plus a Browse action listing what the ingestion runner sees - Flare
 * environments, deployed pipelines, or the folders of the mounted volume - and a
 * Preview of one DSL file or deployed pipeline.
 */
const LigaSourcePicker = (props: FieldProps) => {
  const { disabled, formData, onChange, readonly, registry, schema, uiSchema } =
    props;
  const { action } = (uiSchema?.['ui:options'] ??
    {}) as unknown as LigaSourcePickerOptions;
  const context = registry.formContext?.ligaSource as
    | LigaSourceContext
    | undefined;
  const isMultiple = schema.type === 'array';
  const [path, setPath] = useState('');
  const [listing, setListing] = useState<LigaSourceBrowseResponse>();
  const [isLoading, setIsLoading] = useState(false);
  const [previewItem, setPreviewItem] = useState<BrowseItem>();
  const [preview, setPreview] = useState<LigaSourceBrowseResponse>();
  const abortRef = useRef<AbortController>();
  const previewAbortRef = useRef<AbortController>();

  useEffect(
    () => () => {
      abortRef.current?.abort();
      previewAbortRef.current?.abort();
    },
    []
  );

  const selected = useMemo(
    () => selectedValues(formData, isMultiple),
    [formData, isMultiple]
  );

  const load = useCallback(
    async (nextPath: string) => {
      if (!context) {
        return;
      }
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;
      setIsLoading(true);
      try {
        const response = await browseLigaSource(
          { ...context, action, path: nextPath },
          controller.signal
        );
        setPath(nextPath);
        setListing(response);
      } catch (error) {
        showErrorToast(error as AxiosError);
      } finally {
        setIsLoading(false);
      }
    },
    [action, context]
  );

  const handlePreview = useCallback(
    async (item: BrowseItem) => {
      if (!context) {
        return;
      }
      previewAbortRef.current?.abort();
      const controller = new AbortController();
      previewAbortRef.current = controller;
      setPreviewItem(item);
      setPreview(undefined);
      try {
        setPreview(
          await browseLigaSource(
            {
              ...context,
              action: BrowseAction.Preview,
              path: previewPath(item),
            },
            controller.signal
          )
        );
      } catch (error) {
        showErrorToast(error as AxiosError);
        setPreviewItem(undefined);
      }
    },
    [context]
  );

  const closePreview = useCallback(() => {
    previewAbortRef.current?.abort();
    setPreviewItem(undefined);
    setPreview(undefined);
  }, []);

  const handleSelect = useCallback(
    (item: BrowseItem) =>
      onChange(withSelection(formData, isMultiple, selectionValue(item))),
    [formData, isMultiple, onChange]
  );

  const DefaultField = isMultiple
    ? registry.fields.ArrayField
    : registry.fields.StringField;
  const isDisabled = Boolean(disabled || readonly);
  const showFolderNavigation = action === BrowseAction.ListFolder && listing;

  return (
    <Box direction="col" gap={2}>
      <DefaultField {...props} uiSchema={omit(uiSchema, 'ui:field')} />
      <LigaSourceToolbar
        action={action}
        canBrowse={!isDisabled && Boolean(context)}
        isLoading={isLoading}
        path={path}
        showFolderNavigation={Boolean(showFolderNavigation)}
        onLoad={load}
      />
      {listing && (
        <LigaSourceResults
          isDisabled={isDisabled || isLoading}
          listing={listing}
          selected={selected}
          onOpen={load}
          onPreview={handlePreview}
          onSelect={handleSelect}
        />
      )}
      {previewItem && (
        <LigaDslPreviewDialog
          name={previewItem.name}
          preview={preview}
          onClose={closePreview}
        />
      )}
    </Box>
  );
};

export default LigaSourcePicker;
