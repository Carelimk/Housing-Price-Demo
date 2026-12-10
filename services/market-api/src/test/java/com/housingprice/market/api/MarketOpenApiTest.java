package com.housingprice.market.api;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.housingprice.market.ml.MlClient;
import com.housingprice.market.service.ExportService;
import com.housingprice.market.service.MarketQueryService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.http.ResponseEntity;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import java.util.ArrayList;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(
        webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {
                "spring.flyway.enabled=false",
                "spring.datasource.hikari.initialization-fail-timeout=-1",
                "ml.base-url=http://127.0.0.1:1"
        }
)
class MarketOpenApiTest {

    @LocalServerPort
    private int port;

    @Autowired
    private TestRestTemplate restTemplate;

    @Autowired
    private ObjectMapper objectMapper;

    @MockitoBean
    private MarketQueryService queryService;

    @MockitoBean
    private MlClient mlClient;

    @MockitoBean
    private ExportService exportService;

    @Test
    void filterParametersAreFlattenedAndGroupByHasAWorkingDefault() throws Exception {
        ResponseEntity<String> response = restTemplate.getForEntity(
                "http://localhost:" + port + "/v3/api-docs",
                String.class
        );
        assertThat(response.getStatusCode().value()).isEqualTo(200);

        JsonNode paths = objectMapper.readTree(response.getBody()).path("paths");
        JsonNode overview = paths.path("/api/v1/market/overview").path("get");
        JsonNode statistics = paths.path("/api/v1/market/statistics").path("get");
        JsonNode properties = paths.path("/api/v1/market/properties").path("get");

        List<String> overviewNames = parameterNames(overview);
        assertThat(overviewNames)
                .contains("price_min", "price_max", "bedrooms", "bathrooms_min",
                        "year_min", "year_max", "lot_min", "distance_max", "school_min")
                .doesNotContain("params");

        List<String> statisticsNames = parameterNames(statistics);
        assertThat(statisticsNames).contains("group_by");
        assertThat(statisticsNames).doesNotContain("params");
        JsonNode groupBy = parameter(statistics, "group_by");
        assertThat(groupBy.path("required").asBoolean()).isFalse();
        assertThat(groupBy.path("schema").path("default").asText()).isEqualTo("bedrooms");

        assertThat(parameterNames(properties)).doesNotContain("params");

        JsonNode whatIf = objectMapper.readTree(response.getBody())
                .path("components").path("schemas").path("WhatIfRequest");
        assertThat(whatIf.path("properties").path("baseline_id").path("example").asInt())
                .isEqualTo(1);
        JsonNode features = objectMapper.readTree(response.getBody())
                .path("components").path("schemas").path("HouseFeatures");
        assertThat(features.path("properties").path("square_footage").path("example").asInt())
                .isEqualTo(1400);
    }

    @Test
    void documentedDefaultRequestsDoNotReturnClientErrors() {
        List<String> paths = List.of(
                "/api/v1/market/filters",
                "/api/v1/market/overview",
                "/api/v1/market/statistics",
                "/api/v1/market/properties",
                "/api/v1/market/model-info",
                "/api/v1/market/cache-stats",
                "/api/v1/market/export.csv",
                "/api/v1/market/export.pdf"
        );

        for (String path : paths) {
            ResponseEntity<String> response = restTemplate.getForEntity(
                    "http://localhost:" + port + path,
                    String.class
            );
            assertThat(response.getStatusCode().is2xxSuccessful())
                    .as(path + " should accept documented defaults")
                    .isTrue();
        }
    }

    private List<String> parameterNames(JsonNode operation) {
        List<String> names = new ArrayList<>();
        operation.path("parameters").forEach(parameter -> names.add(parameter.path("name").asText()));
        return names;
    }

    private JsonNode parameter(JsonNode operation, String name) {
        for (JsonNode parameter : operation.path("parameters")) {
            if (name.equals(parameter.path("name").asText())) {
                return parameter;
            }
        }
        throw new AssertionError("Missing OpenAPI parameter: " + name);
    }
}
