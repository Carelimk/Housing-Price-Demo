package com.housingprice.market.config;

import com.github.benmanes.caffeine.cache.Caffeine;
import com.housingprice.market.cache.CacheNames;
import com.housingprice.market.cache.JitterExpiry;
import org.springframework.cache.CacheManager;
import org.springframework.cache.caffeine.CaffeineCache;
import org.springframework.cache.support.SimpleCacheManager;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.time.Duration;
import java.util.List;

@Configuration
public class CacheConfig {

    @Bean
    public CacheManager cacheManager() {
        SimpleCacheManager manager = new SimpleCacheManager();
        manager.setCaches(List.of(
                cache(CacheNames.FILTERS, Duration.ofMinutes(10), 10),
                cache(CacheNames.OVERVIEW, Duration.ofMinutes(5), 500),
                cache(CacheNames.STATISTICS, Duration.ofMinutes(5), 1000),
                cache(CacheNames.PROPERTIES, Duration.ofSeconds(60), 500),
                cache(CacheNames.MODEL_INFO, Duration.ofMinutes(5), 10),
                cache(CacheNames.DATASET_VERSION, Duration.ofSeconds(30), 1)
        ));
        manager.afterPropertiesSet();
        return manager;
    }

    private CaffeineCache cache(String name, Duration ttl, long maxSize) {
        return new CaffeineCache(
                name,
                Caffeine.newBuilder()
                        .expireAfter(new JitterExpiry(ttl, 0.10))
                        .maximumSize(maxSize)
                        .recordStats()
                        .build()
        );
    }
}
