package com.housingprice.market.ml;

import java.math.BigDecimal;
import java.util.List;

public record PredictionResult(
        BigDecimal predictedPrice,
        List<String> warnings,
        String modelVersion
) {
}
