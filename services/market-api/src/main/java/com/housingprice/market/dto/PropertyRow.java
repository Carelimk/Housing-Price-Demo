package com.housingprice.market.dto;

import java.math.BigDecimal;

public record PropertyRow(
        int id,
        int squareFootage,
        int bedrooms,
        BigDecimal bathrooms,
        int yearBuilt,
        BigDecimal lotSize,
        BigDecimal distanceToCityCenter,
        BigDecimal schoolRating,
        BigDecimal price,
        BigDecimal pricePerSqft
) {
}
