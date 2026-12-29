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

import java.util.Map;
import org.openmetadata.schema.ServiceConnectionEntityInterface;
import org.openmetadata.schema.api.services.DatabaseConnection;
import org.openmetadata.schema.entity.automations.LigaSourceBrowseRequest;
import org.openmetadata.schema.entity.services.MetadataConnection;
import org.openmetadata.schema.entity.services.ServiceType;
import org.openmetadata.schema.type.PipelineConnection;
import org.openmetadata.schema.type.StorageConnection;
import org.openmetadata.schema.utils.JsonUtils;
import org.openmetadata.service.exception.InvalidServiceConnectionException;
import org.openmetadata.service.util.ReflectionUtil;

/**
 * Types the connection a Liga browse request carries (a pipeline connection for Liga-DI / Liga-BSL,
 * a storage, database or metadata connection for Liga-HDFS, Liga-HBase and Liga-Ranger), so the password masker and the secrets manager can walk into
 * it. Only Liga connections are accepted: the runner executes the request with whatever credentials
 * it carries. The service category comes from the connection type, never from the client.
 */
public class LigaSourceBrowseRequestClassConverter extends ClassConverter {

  static final Map<String, ServiceType> LIGA_CONNECTION_TYPES =
      Map.of(
          "LigaDI", ServiceType.PIPELINE,
          "LigaBSL", ServiceType.PIPELINE,
          "LigaHDFS", ServiceType.STORAGE,
          "LigaHBase", ServiceType.DATABASE,
          "LigaRanger", ServiceType.METADATA);

  private static final Map<ServiceType, Class<? extends ServiceConnectionEntityInterface>>
      CONNECTION_CLASSES =
          Map.of(
              ServiceType.PIPELINE, PipelineConnection.class,
              ServiceType.STORAGE, StorageConnection.class,
              ServiceType.DATABASE, DatabaseConnection.class,
              ServiceType.METADATA, MetadataConnection.class);

  public LigaSourceBrowseRequestClassConverter() {
    super(LigaSourceBrowseRequest.class);
  }

  @Override
  public Object convert(Object object) {
    final LigaSourceBrowseRequest request =
        (LigaSourceBrowseRequest) JsonUtils.convertValue(object, this.clazz);
    final ServiceType serviceType = serviceTypeOf(request.getConnectionType());
    final ServiceConnectionEntityInterface connection =
        typedConnection(request.getConnection(), serviceType);
    connection.setConfig(
        ClassConverterFactory.getConverter(configClass(request.getConnectionType(), serviceType))
            .convert(connection.getConfig()));
    request.setServiceType(serviceType);
    request.setConnection(connection);
    return request;
  }

  /** The connection of a converted request. */
  public static ServiceConnectionEntityInterface connectionOf(LigaSourceBrowseRequest request) {
    return (ServiceConnectionEntityInterface) request.getConnection();
  }

  static ServiceType serviceTypeOf(String connectionType) {
    final ServiceType serviceType = LIGA_CONNECTION_TYPES.get(connectionType);
    if (serviceType == null) {
      throw new InvalidServiceConnectionException(
          String.format("Liga browse requests need a Liga connection, not [%s]", connectionType));
    }
    return serviceType;
  }

  private static ServiceConnectionEntityInterface typedConnection(
      Object connection, ServiceType serviceType) {
    return JsonUtils.convertValue(connection, CONNECTION_CLASSES.get(serviceType));
  }

  private static Class<?> configClass(String connectionType, ServiceType serviceType) {
    try {
      return ReflectionUtil.createConnectionConfigClass(connectionType, serviceType);
    } catch (ClassNotFoundException e) {
      throw new InvalidServiceConnectionException(
          String.format("Unknown Liga connection type [%s]", connectionType));
    }
  }
}
