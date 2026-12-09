package com.housingprice.market.dto;

import java.math.BigDecimal;
import java.util.List;

public record WhatIfResponse(
        int baselineId,
        BigDecimal baselinePrice,
        BigDecimal predictedPrice,
        BigDecimal delta,
        List<String> warnings,
        String modelVersion
) {
}
