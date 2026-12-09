package com.housingprice.market.cache;

import com.housingprice.market.config.CacheConfig;
import org.junit.jupiter.api.Test;

import java.util.concurrent.atomic.AtomicInteger;

import static org.assertj.core.api.Assertions.assertThat;

class MarketCacheServiceTest {

    @Test
    void secondReadHitsTheCache() {
        MarketCacheService service = new MarketCacheService(new CacheConfig().cacheManager());
        AtomicInteger loads = new AtomicInteger();

        String first = service.get(CacheNames.OVERVIEW, "key-1", String.class, () -> {
            loads.incrementAndGet();
            return "value";
        });
        String second = service.get(CacheNames.OVERVIEW, "key-1", String.class, () -> {
            loads.incrementAndGet();
            return "other";
        });

        assertThat(first).isEqualTo("value");
        assertThat(second).isEqualTo("value");
        assertThat(loads).hasValue(1);
        assertThat(service.stats().get(CacheNames.OVERVIEW).get("hitCount")).isEqualTo(1L);
    }

    @Test
    void differentKeysDoNotShareValues() {
        MarketCacheService service = new MarketCacheService(new CacheConfig().cacheManager());

        String first = service.get(CacheNames.STATISTICS, "key-a", String.class, () -> "a");
        String second = service.get(CacheNames.STATISTICS, "key-b", String.class, () -> "b");

        assertThat(first).isEqualTo("a");
        assertThat(second).isEqualTo("b");
    }
}
