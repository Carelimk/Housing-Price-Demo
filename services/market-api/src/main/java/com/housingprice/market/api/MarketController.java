package com.housingprice.market.api;

import com.fasterxml.jackson.databind.JsonNode;
import com.housingprice.market.dto.FilterOptionsResponse;
import com.housingprice.market.dto.HealthResponse;
import com.housingprice.market.dto.OverviewResponse;
import com.housingprice.market.dto.PagedProperties;
import com.housingprice.market.dto.StatisticsResponse;
import com.housingprice.market.filter.FilterParams;
import com.housingprice.market.ml.MlClient;
import com.housingprice.market.service.MarketQueryService;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springdoc.core.annotations.ParameterObject;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
@RequestMapping("/api/v1/market")
public class MarketController {

    private final MarketQueryService queryService;
    private final JdbcTemplate jdbcTemplate;
    private final MlClient mlClient;

    public MarketController(
            MarketQueryService queryService,
            JdbcTemplate jdbcTemplate,
            MlClient mlClient
    ) {
        this.queryService = queryService;
        this.jdbcTemplate = jdbcTemplate;
        this.mlClient = mlClient;
    }

    @GetMapping("/filters")
    public FilterOptionsResponse filters() {
        return queryService.filters();
    }

    @GetMapping("/overview")
    public OverviewResponse overview(@ParameterObject @ModelAttribute FilterParams params) {
        return queryService.overview(params.toFilter());
    }

    @GetMapping("/statistics")
    public StatisticsResponse statistics(
            @RequestParam(value = "group_by", defaultValue = "bedrooms") String groupBy,
            @ParameterObject @ModelAttribute FilterParams params
    ) {
        return queryService.statistics(groupBy, params.toFilter());
    }

    @GetMapping("/properties")
    public PagedProperties properties(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int size,
            @RequestParam(defaultValue = "price") String sort,
            @RequestParam(defaultValue = "desc") String direction,
            @ParameterObject @ModelAttribute FilterParams params
    ) {
        return queryService.properties(params.toFilter(), page, size, sort, direction);
    }

    @GetMapping("/model-info")
    public JsonNode modelInfo() {
        return queryService.modelInfo();
    }

    @GetMapping("/cache-stats")
    public Map<String, Map<String, Object>> cacheStats() {
        return queryService.cacheStats();
    }

    @GetMapping("/health")
    public ResponseEntity<HealthResponse> health() {
        boolean database;
        try {
            jdbcTemplate.queryForObject("SELECT 1", Integer.class);
            database = true;
        } catch (RuntimeException exception) {
            database = false;
        }
        boolean ml = mlClient.health();
        boolean healthy = database && ml;
        return ResponseEntity
                .status(healthy ? HttpStatus.OK : HttpStatus.SERVICE_UNAVAILABLE)
                .body(new HealthResponse(
                        healthy ? "healthy" : "unhealthy",
                        database,
                        ml,
                        "caffeine"
                ));
    }
}
