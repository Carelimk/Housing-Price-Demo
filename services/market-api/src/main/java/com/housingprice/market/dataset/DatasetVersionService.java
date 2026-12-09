package com.housingprice.market.dataset;

import com.housingprice.market.cache.CacheNames;
import com.housingprice.market.cache.MarketCacheService;
import com.housingprice.market.repository.MarketRepository;
import org.springframework.stereotype.Service;

@Service
public class DatasetVersionService {

    private final MarketRepository repository;
    private final MarketCacheService cache;

    public DatasetVersionService(MarketRepository repository, MarketCacheService cache) {
        this.repository = repository;
        this.cache = cache;
    }

    public String current() {
        return cache.get(
                CacheNames.DATASET_VERSION,
                "current",
                String.class,
                repository::datasetVersion
        );
    }
}
