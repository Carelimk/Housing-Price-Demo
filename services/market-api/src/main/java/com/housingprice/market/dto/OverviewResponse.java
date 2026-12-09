package com.housingprice.market.dto;

import java.math.BigDecimal;

public record OverviewResponse(
        long propertyCount,
        BigDecimal medianPrice,
        BigDecimal averagePrice,
        BigDecimal averagePricePerSqft,
        BigDecimal averageSchoolRating,
        BigDecimal minPrice,
        BigDecimal maxPrice
) {
}
