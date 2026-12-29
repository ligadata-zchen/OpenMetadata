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

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertSame;

import java.net.URI;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.openmetadata.schema.entity.services.ServiceType;
import org.openmetadata.schema.security.ssl.ValidateSSLClientConfig;
import org.openmetadata.schema.services.connections.database.LigaHBaseConnection;
import org.openmetadata.schema.services.connections.metadata.LigaRangerConnection;
import org.openmetadata.schema.services.connections.mlmodel.LigaMLflowConnection;
import org.openmetadata.schema.services.connections.pipeline.LigaJupyterHubConnection;
import org.openmetadata.schema.services.connections.storage.LigaHDFSConnection;
import org.openmetadata.schema.utils.JsonUtils;
import org.openmetadata.service.util.ReflectionUtil;

/**
 * The CA certificate and client key of the AI Fabric connections sit in an untyped {@code
 * sslConfig}; it is re-typed so the password masker and the secrets manager reach the key.
 */
class LigaAiFabricConnectionClassConverterTest {

  private static final Map<String, String> SSL_CONFIG =
      Map.of("caCertificate", "-----BEGIN CERTIFICATE-----", "sslKey", "client-key");

  @Test
  void typesTheSslConfigOfLigaMlflow() {
    LigaMLflowConnection input =
        new LigaMLflowConnection()
            .withApiUrl(URI.create("http://mlflow:8686"))
            .withSslConfig(SSL_CONFIG);

    LigaMLflowConnection result = (LigaMLflowConnection) convert(LigaMLflowConnection.class, input);

    ValidateSSLClientConfig ssl =
        assertInstanceOf(ValidateSSLClientConfig.class, result.getSslConfig());
    assertEquals("client-key", ssl.getSslKey());
  }

  @Test
  void typesTheSslConfigOfLigaJupyterHub() {
    LigaJupyterHubConnection input =
        new LigaJupyterHubConnection()
            .withHubUrl(URI.create("http://aifabric:8686"))
            .withSslConfig(SSL_CONFIG);

    LigaJupyterHubConnection result =
        (LigaJupyterHubConnection) convert(LigaJupyterHubConnection.class, input);

    ValidateSSLClientConfig ssl =
        assertInstanceOf(ValidateSSLClientConfig.class, result.getSslConfig());
    assertEquals("-----BEGIN CERTIFICATE-----", ssl.getCaCertificate());
  }

  /** The test-connection converter derives the class name from the service type. */
  @Test
  void findsBothConnectionClassesFromTheirServiceType() throws ClassNotFoundException {
    assertSame(
        LigaMLflowConnection.class,
        ReflectionUtil.createConnectionConfigClass("LigaMLflow", ServiceType.ML_MODEL));
    assertSame(
        LigaJupyterHubConnection.class,
        ReflectionUtil.createConnectionConfigClass("LigaJupyterHub", ServiceType.PIPELINE));
  }

  /** The Liga Hadoop connections resolve the same way, each in its service category. */
  @Test
  void findsTheLigaHadoopConnectionClassesFromTheirServiceType() throws ClassNotFoundException {
    assertSame(
        LigaHDFSConnection.class,
        ReflectionUtil.createConnectionConfigClass("LigaHDFS", ServiceType.STORAGE));
    assertSame(
        LigaHBaseConnection.class,
        ReflectionUtil.createConnectionConfigClass("LigaHBase", ServiceType.DATABASE));
    assertSame(
        LigaRangerConnection.class,
        ReflectionUtil.createConnectionConfigClass("LigaRanger", ServiceType.METADATA));
  }

  @Test
  void typesTheSslConfigOfLigaRanger() {
    LigaRangerConnection input =
        new LigaRangerConnection()
            .withHostPort(URI.create("http://ranger:6080"))
            .withSslConfig(SSL_CONFIG);

    LigaRangerConnection result = (LigaRangerConnection) convert(LigaRangerConnection.class, input);

    assertInstanceOf(ValidateSSLClientConfig.class, result.getSslConfig());
  }

  private static Object convert(Class<?> connectionClass, Object connection) {
    Object rawInput = JsonUtils.readValue(JsonUtils.pojoToJson(connection), Object.class);
    return ClassConverterFactory.getConverter(connectionClass).convert(rawInput);
  }
}
