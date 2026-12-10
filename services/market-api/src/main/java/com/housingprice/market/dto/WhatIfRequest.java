package com.housingprice.market.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;

@Schema(description = "One selected baseline property and one scenario to predict.")
public record WhatIfRequest(
        @NotNull @Positive
        @Schema(name = "baseline_id", description = "Existing property ID", example = "1")
        Integer baselineId,

        @NotNull @Valid
        @Schema(description = "Scenario features")
        HouseFeatures house
) {
}
