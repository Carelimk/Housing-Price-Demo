package com.housingprice.market.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;

public record WhatIfRequest(
        @NotNull @Positive Integer baselineId,
        @NotNull @Valid HouseFeatures house
) {
}
