package com.housingprice.market.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.PositiveOrZero;

import java.math.BigDecimal;

@Schema(description = "Property features sent to Task 1 for prediction.")
public record HouseFeatures(
        @NotNull @Positive
        @Schema(name = "square_footage", example = "1400")
        Integer squareFootage,

        @NotNull @PositiveOrZero
        @Schema(name = "bedrooms", example = "3")
        Integer bedrooms,

        @NotNull @DecimalMin("0.0")
        @Schema(name = "bathrooms", example = "2.0")
        BigDecimal bathrooms,

        @NotNull @Min(1800) @Max(2100)
        @Schema(name = "year_built", example = "1995")
        Integer yearBuilt,

        @NotNull @Positive
        @Schema(name = "lot_size", example = "6500")
        BigDecimal lotSize,

        @NotNull @DecimalMin("0.0")
        @Schema(name = "distance_to_city_center", example = "4.0")
        BigDecimal distanceToCityCenter,

        @NotNull @DecimalMin("0.0") @DecimalMax("10.0")
        @Schema(name = "school_rating", example = "7.8")
        BigDecimal schoolRating
) {
}
