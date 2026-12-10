package com.housingprice.market.dto;

import java.math.BigDecimal;
import java.util.List;

public record FilterOptionsResponse(
        Range<BigDecimal> price,
        Range<Integer> squareFootage,
        List<BigDecimal> bedrooms,
        List<BigDecimal> bathrooms,
        Range<Integer> yearBuilt,
        Range<BigDecimal> lotSize,
        Range<BigDecimal> distanceToCityCenter,
        Range<BigDecimal> schoolRating
) {
}
