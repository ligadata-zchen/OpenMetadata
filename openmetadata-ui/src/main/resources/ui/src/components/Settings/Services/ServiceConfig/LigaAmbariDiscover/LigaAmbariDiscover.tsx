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
import { Box, Button, HintText } from '@openmetadata/ui-core-components';
import { FieldProps } from '@rjsf/utils';
import { AxiosError } from 'axios';
import { omit } from 'lodash';
import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { BrowseAction } from '../../../../../generated/entity/automations/ligaSourceBrowseRequest';
import { LigaSourceBrowseResponse } from '../../../../../generated/entity/automations/response/ligaSourceBrowseResponse';
import { browseLigaSource } from '../../../../../rest/ligaSourceAPI';
import { showErrorToast } from '../../../../../utils/ToastUtils';
import { LigaSourceContext } from '../LigaSourcePicker/LigaSourcePicker.types';
import { discoveryPatch } from './LigaAmbariDiscover.utils';

/**
 * RJSF field for the `ambari` section of the Liga-HDFS, Liga-HBase and Liga-Ranger forms: the
 * usual fields plus "Discover from Ambari", which reads the cluster settings on the ingestion
 * runner and fills the form with them.
 */
const LigaAmbariDiscover = (props: FieldProps) => {
  const { disabled, formData, readonly, registry, uiSchema } = props;
  const { t } = useTranslation();
  const context = registry.formContext?.ligaSource as
    | LigaSourceContext
    | undefined;
  const [result, setResult] = useState<LigaSourceBrowseResponse>();
  const [isLoading, setIsLoading] = useState(false);
  const abortRef = useRef<AbortController>();

  useEffect(() => () => abortRef.current?.abort(), []);

  const discover = useCallback(async () => {
    if (!context) {
      return;
    }
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setIsLoading(true);
    try {
      const response = await browseLigaSource(
        { ...context, action: BrowseAction.Discover, path: '' },
        controller.signal
      );
      setResult(response);
      if (response.discovery) {
        context.applyFormData?.(
          discoveryPatch(
            context.connectionType,
            response.discovery,
            context.config
          )
        );
      }
    } catch (error) {
      showErrorToast(error as AxiosError);
    } finally {
      setIsLoading(false);
    }
  }, [context]);

  const ambariUrl = (formData as Record<string, unknown> | undefined)
    ?.ambariUrl;
  const canDiscover =
    !disabled && !readonly && Boolean(context) && Boolean(ambariUrl);
  const discovery = result?.discovery;
  const DefaultField = registry.fields.ObjectField;

  return (
    <Box direction="col" gap={2}>
      <DefaultField {...props} uiSchema={omit(uiSchema, 'ui:field')} />
      <Box>
        <Button
          color="secondary"
          data-testid="liga-ambari-discover"
          isDisabled={!canDiscover || isLoading}
          isLoading={isLoading}
          size="sm"
          onPress={discover}>
          {t('label.discover-from-ambari')}
        </Button>
      </Box>
      {result?.error && <HintText isInvalid>{result.error}</HintText>}
      {discovery && (
        <HintText data-testid="liga-ambari-discovered">
          {t('message.ambari-discovery-filled', {
            cluster: discovery.cluster ?? '',
            stack: discovery.stack ?? '',
          })}
        </HintText>
      )}
      {discovery?.problems?.map((problem) => (
        <HintText isInvalid key={problem}>
          {problem}
        </HintText>
      ))}
    </Box>
  );
};

export default LigaAmbariDiscover;
