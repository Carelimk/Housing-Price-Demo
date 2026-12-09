package com.housingprice.market.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.housingprice.market.cache.CacheNames;
import com.housingprice.market.cache.MarketCacheService;
import com.housingprice.market.dataset.DatasetVersionService;
import com.housingprice.market.dto.FilterOptionsResponse;
import com.housingprice.market.dto.OverviewResponse;
import com.housingprice.market.dto.PagedProperties;
import com.housingprice.market.dto.PropertyRow;
import com.housingprice.market.dto.StatisticsResponse;
import com.housingprice.market.filter.Direction;
import com.housingprice.market.filter.GroupBy;
import com.housingprice.market.filter.MarketFilter;
import com.housingprice.market.filter.SortField;
import com.housingprice.market.ml.MlClient;
import com.housingprice.market.repository.MarketRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

@Service
public class MarketQueryService {

    private final MarketRepository repository;
    private final DatasetVersionService datasetVersionService;
    private final MarketCacheService cache;
    private final MlClient mlClient;
    private final int maxPageSize;

    public MarketQueryService(
            MarketRepository repository,
            DatasetVersionService datasetVersionService,
            MarketCacheService cache,
            MlClient mlClient,
            @Value("${market.max-page-size:100}") int maxPageSize
    ) {
        this.repository = repository;
        this.datasetVersionService = datasetVersionService;
        this.cache = cache;
        this.mlClient = mlClient;
        this.maxPageSize = maxPageSize;
    }

    public FilterOptionsResponse filters() {
        String version = datasetVersionService.current();
        String key = "v1:filters:" + version;
        return cache.get(CacheNames.FILTERS, key, FilterOptionsResponse.class, repository::filterOptions);
    }

    public OverviewResponse overview(MarketFilter filter) {
        filter.validate();
        String version = datasetVersionService.current();
        String key = "v1:overview:" + filter.filterHash() + ":" + version;
        return cache.get(CacheNames.OVERVIEW, key, OverviewResponse.class, () -> repository.overview(filter));
    }

    public StatisticsResponse statistics(String groupByValue, MarketFilter filter) {
        filter.validate();
        GroupBy groupBy = GroupBy.from(groupByValue);
        String version = datasetVersionService.current();
        String key = "v1:statistics:" + groupBy.apiName() + ":" + filter.filterHash() + ":" + version;
        return cache.get(
                CacheNames.STATISTICS,
                key,
                StatisticsResponse.class,
                () -> repository.statistics(filter, groupBy)
        );
    }

    public PagedProperties properties(
            MarketFilter filter,
            int page,
            int size,
            String sortValue,
            String directionValue
    ) {
        filter.validate();
        if (page < 1) {
            throw new com.housingprice.market.error.BadRequestException("page must be at least 1");
        }
        if (size < 1 || size > maxPageSize) {
            throw new com.housingprice.market.error.BadRequestException(
                    "size must be between 1 and " + maxPageSize
            );
        }
        SortField sort = SortField.from(sortValue);
        Direction direction = Direction.from(directionValue);
        String version = datasetVersionService.current();
        String key = "v1:properties:" + page + ":" + size + ":" + sort.name().toLowerCase()
                + ":" + direction.name().toLowerCase() + ":" + filter.filterHash() + ":" + version;
        return cache.get(
                CacheNames.PROPERTIES,
                key,
                PagedProperties.class,
                () -> {
                    long total = repository.count(filter);
                    List<PropertyRow> items = repository.properties(filter, sort, direction, page, size);
                    return new PagedProperties(items, total, page, size);
                }
        );
    }

    public JsonNode modelInfo() {
        return cache.get(
                CacheNames.MODEL_INFO,
                "v1:model-info:current",
                JsonNode.class,
                mlClient::modelInfo
        );
    }

    public Map<String, Map<String, Object>> cacheStats() {
        return cache.stats();
    }
}
