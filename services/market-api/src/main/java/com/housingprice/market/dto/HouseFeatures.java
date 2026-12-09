package com.housingprice.market.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.PositiveOrZero;

import java.math.BigDecimal;

public record HouseFeatures(
        @NotNull @Positive Integer squareFootage,
        @NotNull @PositiveOrZero Integer bedrooms,
        @NotNull @DecimalMin("0.0") BigDecimal bathrooms,
        @NotNull @Min(1800) @Max(2100) Integer yearBuilt,
        @NotNull @Positive BigDecimal lotSize,
        @NotNull @DecimalMin("0.0") BigDecimal distanceToCityCenter,
        @NotNull @DecimalMin("0.0") @DecimalMax("10.0") BigDecimal schoolRating
) {
}
