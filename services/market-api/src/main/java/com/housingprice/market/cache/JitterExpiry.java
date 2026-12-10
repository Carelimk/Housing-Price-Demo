package com.housingprice.market.cache;

import com.github.benmanes.caffeine.cache.Expiry;

import java.time.Duration;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Per-entry TTL with positive jitter.
 *
 * Without jitter, many entries created during a cache warm-up can expire in the
 * same instant and produce a burst of database/ML calls (cache avalanche). Each
 * entry gets its configured TTL plus a random fraction of that TTL.
 */
public final class JitterExpiry implements Expiry<Object, Object> {

    private final long baseNanos;
    private final long jitterNanos;

    public JitterExpiry(Duration baseTtl, double jitterRatio) {
        if (baseTtl.isNegative() || baseTtl.isZero()) {
            throw new IllegalArgumentException("baseTtl must be positive");
        }
        if (jitterRatio < 0 || jitterRatio > 1) {
            throw new IllegalArgumentException("jitterRatio must be between 0 and 1");
        }
        this.baseNanos = baseTtl.toNanos();
        this.jitterNanos = (long) (baseNanos * jitterRatio);
    }

    @Override
    public long expireAfterCreate(Object key, Object value, long currentTime) {
        return ttlWithJitter();
    }

    @Override
    public long expireAfterUpdate(
            Object key,
            Object value,
            long currentTime,
            long currentDuration
    ) {
        return ttlWithJitter();
    }

    @Override
    public long expireAfterRead(
            Object key,
            Object value,
            long currentTime,
            long currentDuration
    ) {
        return currentDuration;
    }

    long ttlWithJitter() {
        if (jitterNanos <= 0) {
            return baseNanos;
        }
        return baseNanos + ThreadLocalRandom.current().nextLong(jitterNanos + 1);
    }

    long baseNanos() {
        return baseNanos;
    }

    long jitterNanos() {
        return jitterNanos;
    }
}
