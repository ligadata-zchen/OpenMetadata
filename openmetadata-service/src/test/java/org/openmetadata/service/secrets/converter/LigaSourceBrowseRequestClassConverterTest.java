package org.openmetadata.service.secrets.converter;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.Map;
import org.junit.jupiter.api.Test;
import org.openmetadata.schema.api.services.DatabaseConnection;
import org.openmetadata.schema.entity.automations.LigaSourceBrowseRequest;
import org.openmetadata.schema.entity.automations.Workflow;
import org.openmetadata.schema.entity.services.ServiceType;
import org.openmetadata.schema.security.ssl.ValidateSSLClientConfig;
import org.openmetadata.schema.services.connections.metadata.LigaRangerConnection;
import org.openmetadata.schema.services.connections.pipeline.LigaBSLConnection;
import org.openmetadata.schema.services.connections.pipeline.LigaDIConnection;
import org.openmetadata.schema.services.connections.pipeline.liga.BslApiSource;
import org.openmetadata.schema.services.connections.pipeline.liga.FlareSource;
import org.openmetadata.schema.services.connections.pipeline.liga.VolumeSource;
import org.openmetadata.schema.services.connections.storage.LigaHDFSConnection;
import org.openmetadata.schema.type.StorageConnection;
import org.openmetadata.service.exception.InvalidServiceConnectionException;

class LigaSourceBrowseRequestClassConverterTest {

  private static final Map<String, Object> PUBLISH =
      Map.of("databaseServiceName", "liga_db", "storageServiceName", "liga_lz");

  private final ClassConverter converter =
      ClassConverterFactory.getConverter(LigaSourceBrowseRequest.class);

  private static Map<String, Object> browseRequest(
      String connectionType, Map<String, Object> dslSource) {
    return Map.of(
        "action",
        "LIST_ENVIRONMENTS",
        "connectionType",
        connectionType,
        "connection",
        Map.of(
            "config", Map.of("type", connectionType, "dslSource", dslSource, "publish", PUBLISH)));
  }

  private static Map<String, Object> flareSource() {
    return Map.of(
        "sourceType",
        "Flare",
        "portalUrl",
        "http://flare/dataflare",
        "environment",
        "e1",
        "username",
        "svc",
        "password",
        "s3cret");
  }

  /** The password masker and the secrets manager only walk typed objects. */
  @Test
  void flareSourceIsTypedSoItsPasswordCanBeMaskedAndEncrypted() {
    LigaSourceBrowseRequest request =
        (LigaSourceBrowseRequest) converter.convert(browseRequest("LigaDI", flareSource()));

    LigaDIConnection config =
        assertInstanceOf(
            LigaDIConnection.class,
            LigaSourceBrowseRequestClassConverter.connectionOf(request).getConfig());
    FlareSource source = assertInstanceOf(FlareSource.class, config.getDslSource());
    assertEquals("s3cret", source.getPassword());
  }

  @Test
  void bslVolumeSourceIsTyped() {
    LigaSourceBrowseRequest request =
        (LigaSourceBrowseRequest)
            converter.convert(
                browseRequest("LigaBSL", Map.of("sourceType", "Volume", "rootPath", "/opt/bsl")));

    LigaBSLConnection config =
        assertInstanceOf(
            LigaBSLConnection.class,
            LigaSourceBrowseRequestClassConverter.connectionOf(request).getConfig());
    VolumeSource source = assertInstanceOf(VolumeSource.class, config.getDslSource());
    assertEquals("/opt/bsl", source.getRootPath());
  }

  @Test
  void bslDesignerSourceIsTypedSoItsPasswordCanBeMaskedAndEncrypted() {
    LigaSourceBrowseRequest request =
        (LigaSourceBrowseRequest)
            converter.convert(
                browseRequest(
                    "LigaBSL",
                    Map.of(
                        "sourceType",
                        "BslApi",
                        "hostPort",
                        "https://bsl:3955",
                        "username",
                        "me@example.com",
                        "password",
                        "s3cret")));

    LigaBSLConnection config =
        assertInstanceOf(
            LigaBSLConnection.class,
            LigaSourceBrowseRequestClassConverter.connectionOf(request).getConfig());
    BslApiSource source = assertInstanceOf(BslApiSource.class, config.getDslSource());
    assertEquals("s3cret", source.getPassword());
  }

  /** Liga-HDFS is a storage service: its connection is typed as one, whatever the client says. */
  @Test
  void hdfsConnectionIsATypedStorageConnection() {
    Map<String, Object> request =
        Map.of(
            "action",
            "LIST_FOLDER",
            "connectionType",
            "LigaHDFS",
            "serviceType",
            "Pipeline",
            "connection",
            Map.of(
                "config",
                Map.of(
                    "type",
                    "LigaHDFS",
                    "kerberos",
                    Map.of("principal", "om_ingest@LDP.TEST"),
                    "ambari",
                    Map.of(
                        "ambariUrl",
                        "http://ambari:8080",
                        "username",
                        "viewer",
                        "password",
                        "s3cret"),
                    "sslConfig",
                    Map.of("caCertificate", "-----BEGIN CERTIFICATE-----"))));

    LigaSourceBrowseRequest converted = (LigaSourceBrowseRequest) converter.convert(request);

    assertEquals(ServiceType.STORAGE, converted.getServiceType());
    assertInstanceOf(
        StorageConnection.class, LigaSourceBrowseRequestClassConverter.connectionOf(converted));
    LigaHDFSConnection config =
        assertInstanceOf(
            LigaHDFSConnection.class,
            LigaSourceBrowseRequestClassConverter.connectionOf(converted).getConfig());
    assertEquals("s3cret", config.getAmbari().getPassword());
    assertInstanceOf(ValidateSSLClientConfig.class, config.getSslConfig());
  }

  /** The Ambari discovery of the Liga-Ranger form carries a metadata connection with secrets. */
  @Test
  void rangerConnectionIsATypedMetadataConnection() {
    Map<String, Object> request =
        Map.of(
            "action",
            "DISCOVER",
            "connectionType",
            "LigaRanger",
            "connection",
            Map.of(
                "config",
                Map.of(
                    "type",
                    "LigaRanger",
                    "hostPort",
                    "http://ranger:6080",
                    "kerberos",
                    Map.of("principal", "om_ingest@LDP.TEST"),
                    "password",
                    "s3cret")));

    LigaSourceBrowseRequest converted = (LigaSourceBrowseRequest) converter.convert(request);

    assertEquals(ServiceType.METADATA, converted.getServiceType());
    LigaRangerConnection config =
        assertInstanceOf(
            LigaRangerConnection.class,
            LigaSourceBrowseRequestClassConverter.connectionOf(converted).getConfig());
    assertEquals("s3cret", config.getPassword());
  }

  @Test
  void hbaseConnectionIsATypedDatabaseConnection() {
    Map<String, Object> request =
        Map.of(
            "action",
            "DISCOVER",
            "connectionType",
            "LigaHBase",
            "connection",
            Map.of(
                "config",
                Map.of(
                    "type", "LigaHBase", "kerberos", Map.of("principal", "om_ingest@LDP.TEST"))));

    LigaSourceBrowseRequest converted = (LigaSourceBrowseRequest) converter.convert(request);

    assertEquals(ServiceType.DATABASE, converted.getServiceType());
    assertInstanceOf(
        DatabaseConnection.class, LigaSourceBrowseRequestClassConverter.connectionOf(converted));
  }

  /** The runner executes the request with its credentials, so only Liga connections pass. */
  @Test
  void otherConnectionTypesAreRejected() {
    Map<String, Object> request =
        Map.of(
            "action",
            "LIST_FOLDER",
            "connectionType",
            "Airflow",
            "connection",
            Map.of("config", Map.of("type", "Airflow")));

    InvalidServiceConnectionException failure =
        assertThrows(InvalidServiceConnectionException.class, () -> converter.convert(request));

    assertEquals(
        "Liga browse requests need a Liga connection, not [Airflow]", failure.getMessage());
  }

  @Test
  void workflowOfTheBrowseTypeCarriesATypedBrowseRequest() {
    Map<String, Object> workflow =
        Map.of(
            "name",
            "liga-browse",
            "workflowType",
            "LIGA_SOURCE_BROWSE",
            "request",
            browseRequest("LigaDI", flareSource()));

    Workflow converted =
        (Workflow) ClassConverterFactory.getConverter(Workflow.class).convert(workflow);

    LigaSourceBrowseRequest request =
        assertInstanceOf(LigaSourceBrowseRequest.class, converted.getRequest());
    assertInstanceOf(
        LigaDIConnection.class,
        LigaSourceBrowseRequestClassConverter.connectionOf(request).getConfig());
  }
}
