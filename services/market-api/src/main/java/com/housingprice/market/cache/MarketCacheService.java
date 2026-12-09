package com.housingprice.market.cache;

import com.github.benmanes.caffeine.cache.stats.CacheStats;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.cache.caffeine.CaffeineCache;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.Supplier;

@Service
public class MarketCacheService {

    private final CacheManager cacheManager;

    public MarketCacheService(CacheManager cacheManager) {
        this.cacheManager = cacheManager;
    }

    public <T> T get(String cacheName, String key, Class<T> type, Supplier<T> loader) {
        Cache cache = requiredCache(cacheName);
        Object value = cache.get(key, loader::get);
        return type.cast(value);
    }

    public void evictAll() {
        for (String name : cacheManager.getCacheNames()) {
            Cache cache = cacheManager.getCache(name);
            if (cache != null) {
                cache.clear();
            }
        }
    }

    public Map<String, Map<String, Object>> stats() {
        Map<String, Map<String, Object>> result = new LinkedHashMap<>();
        for (String name : cacheManager.getCacheNames()) {
            Cache cache = requiredCache(name);
            CaffeineCache caffeine = (CaffeineCache) cache;
            CacheStats stats = caffeine.getNativeCache().stats();
            Map<String, Object> values = new LinkedHashMap<>();
            values.put("hitCount", stats.hitCount());
            values.put("missCount", stats.missCount());
            values.put("hitRate", stats.hitRate());
            values.put("evictionCount", stats.evictionCount());
            values.put("size", caffeine.getNativeCache().estimatedSize());
            result.put(name, values);
        }
        return result;
    }

    private Cache requiredCache(String name) {
        Cache cache = cacheManager.getCache(name);
        if (cache == null) {
            throw new IllegalStateException("Cache is not configured: " + name);
        }
        return cache;
    }
}
