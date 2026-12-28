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
  Dialog,
  HintText,
  Modal,
  ModalOverlay,
} from '@openmetadata/ui-core-components';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { LigaSourceBrowseResponse } from '../../../../../generated/entity/automations/response/ligaSourceBrowseResponse';
import { MAX_PREVIEW_TEXT_CHARS } from '../../../../common/FilePreviewer/FilePreviewer.constants';
import TextRenderer from '../../../../common/FilePreviewer/TextRenderer';
import Loader from '../../../../common/Loader/Loader';

interface LigaDslPreviewDialogProps {
  name: string;
  preview?: LigaSourceBrowseResponse;
  onClose: () => void;
}

/** The DSL text of one volume file or deployed Flare pipeline, as the runner read it. */
const LigaDslPreviewDialog = ({
  name,
  preview,
  onClose,
}: LigaDslPreviewDialogProps) => {
  const { t } = useTranslation();
  const content = useMemo(
    () => new Blob([preview?.content ?? ''], { type: 'text/plain' }),
    [preview?.content]
  );

  const renderBody = () => {
    if (!preview) {
      return <Loader />;
    }
    if (preview.error) {
      return <HintText isInvalid>{preview.error}</HintText>;
    }

    return (
      <>
        <TextRenderer content={content} objectUrl="" />
        {preview.truncated && (
          <HintText>
            {t('message.dsl-preview-truncated', {
              count: MAX_PREVIEW_TEXT_CHARS,
            })}
          </HintText>
        )}
      </>
    );
  };

  return (
    <ModalOverlay isOpen onOpenChange={(open) => !open && onClose()}>
      <Modal>
        <Dialog
          showCloseButton
          data-testid="liga-dsl-preview"
          dividers="scroll"
          title={name}
          width={900}
          onClose={onClose}>
          <Dialog.Content>{renderBody()}</Dialog.Content>
        </Dialog>
      </Modal>
    </ModalOverlay>
  );
};

export default LigaDslPreviewDialog;
