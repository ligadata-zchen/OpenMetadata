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
import { uniq } from 'lodash';
import {
  BrowseItem,
  Kind,
} from '../../../../../generated/entity/automations/response/ligaSourceBrowseResponse';

/** The parent of a volume path; the root's parent is the root. */
export const parentPath = (path: string) =>
  path.includes('/') ? path.slice(0, path.lastIndexOf('/')) : '';

/** The values a picker field currently holds: one (a string field) or many (a list field). */
export const selectedValues = (value: unknown, isMultiple: boolean) => {
  const values = isMultiple ? (value as string[] | undefined) : [value];

  return new Set((values ?? []).filter(Boolean) as string[]);
};

/** The field value after picking `id`: replaced, or appended once to a list. */
export const withSelection = (
  value: unknown,
  isMultiple: boolean,
  id: string
) => (isMultiple ? uniq([...((value as string[] | undefined) ?? []), id]) : id);

/** Volume DSL files and deployed Flare pipelines have DSL text to preview. */
export const isPreviewable = (item: BrowseItem) =>
  item.kind === Kind.File || item.kind === Kind.Pipeline;

/**
 * What picking `item` stores. A Flare environment is stored by name, so the connection reads
 * "prod" rather than a UUID; the runner resolves an environment by name or id, and pipelines
 * are stored by name too.
 */
export const selectionValue = (item: BrowseItem) =>
  item.kind === Kind.Environment ? item.name : item.id;

/** Whether `item` is already picked; an environment saved by id before it was stored by name still counts. */
export const isItemSelected = (selected: Set<string>, item: BrowseItem) =>
  selected.has(selectionValue(item)) || selected.has(item.id);
