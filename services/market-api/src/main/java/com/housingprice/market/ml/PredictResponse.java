package com.housingprice.market.ml;

import java.math.BigDecimal;
import java.util.List;

public record PredictResponse(
        String serviceName,
        String modelVersion,
        List<Prediction> predictions
) {
    public record Prediction(
            int houseIndex,
            BigDecimal predictedPrice,
            List<String> warnings
    ) {
    }
}
