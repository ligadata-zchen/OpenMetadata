/*
 *  Copyright 2026 Collate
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

package org.openmetadata.service.secrets.converter;

import java.util.Set;
import org.openmetadata.schema.entity.automations.LigaSourceBrowseRequest;
import org.openmetadata.schema.entity.services.ServiceType;
import org.openmetadata.schema.type.PipelineConnection;
import org.openmetadata.schema.utils.JsonUtils;
import org.openmetadata.service.exception.InvalidServiceConnectionException;
import org.openmetadata.service.util.ReflectionUtil;

/**
 * Types the pipeline connection a Liga browse request carries, so the password masker and the
 * secrets manager can walk into it. Only Liga connections are accepted: the runner executes the
 * request with whatever credentials it carries.
 */
public class LigaSourceBrowseRequestClassConverter extends ClassConverter {

  static final Set<String> LIGA_CONNECTION_TYPES = Set.of("LigaDI", "LigaBSL");

  public LigaSourceBrowseRequestClassConverter() {
    super(LigaSourceBrowseRequest.class);
  }

  @Override
  public Object convert(Object object) {
    LigaSourceBrowseRequest request =
        (LigaSourceBrowseRequest) JsonUtils.convertValue(object, this.clazz);
    if (!LIGA_CONNECTION_TYPES.contains(request.getConnectionType())) {
      throw new InvalidServiceConnectionException(
          String.format(
              "Liga browse requests need a Liga connection, not [%s]",
              request.getConnectionType()));
    }
    final PipelineConnection connection = request.getConnection();
    connection.setConfig(
        ClassConverterFactory.getConverter(configClass(request.getConnectionType()))
            .convert(connection.getConfig()));
    return request;
  }

  private static Class<?> configClass(String connectionType) {
    try {
      return ReflectionUtil.createConnectionConfigClass(connectionType, ServiceType.PIPELINE);
    } catch (ClassNotFoundException e) {
      throw new InvalidServiceConnectionException(
          String.format("Unknown Liga connection type [%s]", connectionType));
    }
  }
}
