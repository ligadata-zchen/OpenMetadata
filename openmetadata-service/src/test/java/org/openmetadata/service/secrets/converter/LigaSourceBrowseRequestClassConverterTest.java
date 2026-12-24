package org.openmetadata.service.secrets.converter;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.Map;
import org.junit.jupiter.api.Test;
import org.openmetadata.schema.entity.automations.LigaSourceBrowseRequest;
import org.openmetadata.schema.entity.automations.Workflow;
import org.openmetadata.schema.services.connections.pipeline.LigaBSLConnection;
import org.openmetadata.schema.services.connections.pipeline.LigaDIConnection;
import org.openmetadata.schema.services.connections.pipeline.liga.BslApiSource;
import org.openmetadata.schema.services.connections.pipeline.liga.FlareSource;
import org.openmetadata.schema.services.connections.pipeline.liga.VolumeSource;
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
        assertInstanceOf(LigaDIConnection.class, request.getConnection().getConfig());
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
        assertInstanceOf(LigaBSLConnection.class, request.getConnection().getConfig());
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
        assertInstanceOf(LigaBSLConnection.class, request.getConnection().getConfig());
    BslApiSource source = assertInstanceOf(BslApiSource.class, config.getDslSource());
    assertEquals("s3cret", source.getPassword());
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
    assertInstanceOf(LigaDIConnection.class, request.getConnection().getConfig());
  }
}
