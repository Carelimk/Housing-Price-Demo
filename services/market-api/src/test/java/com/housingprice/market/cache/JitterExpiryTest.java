package com.housingprice.market.cache;

import org.junit.jupiter.api.Test;

import java.time.Duration;

import static org.assertj.core.api.Assertions.assertThat;

class JitterExpiryTest {

    @Test
    void ttlStaysWithinBasePlusJitterAndDoesNotExpireEarly() {
        JitterExpiry expiry = new JitterExpiry(Duration.ofSeconds(60), 0.10);
        long base = expiry.baseNanos();
        long jitter = expiry.jitterNanos();

        for (int index = 0; index < 100; index++) {
            long ttl = expiry.ttlWithJitter();
            assertThat(ttl).isGreaterThanOrEqualTo(base);
            assertThat(ttl).isLessThanOrEqualTo(base + jitter);
        }
    }

    @Test
    void readDoesNotExtendTtl() {
        JitterExpiry expiry = new JitterExpiry(Duration.ofSeconds(60), 0.10);
        long current = 1234L;
        assertThat(expiry.expireAfterRead("key", new Object(), 0, current)).isEqualTo(current);
    }
}
