package com.housingprice.market.dto;

import java.math.BigDecimal;

public record StatisticBucket(
        String label,
        long propertyCount,
        BigDecimal averagePrice,
        BigDecimal medianPrice,
        BigDecimal averagePricePerSqft
) {
}
