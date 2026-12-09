package com.housingprice.market.service;

import com.housingprice.market.dto.PropertyRow;
import com.housingprice.market.dto.WhatIfRequest;
import com.housingprice.market.dto.WhatIfResponse;
import com.housingprice.market.error.NotFoundException;
import com.housingprice.market.ml.MlClient;
import com.housingprice.market.ml.PredictionResult;
import com.housingprice.market.repository.MarketRepository;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;

@Service
public class WhatIfService {

    private final MarketRepository repository;
    private final MlClient mlClient;

    public WhatIfService(MarketRepository repository, MlClient mlClient) {
        this.repository = repository;
        this.mlClient = mlClient;
    }

    public WhatIfResponse run(WhatIfRequest request) {
        PropertyRow baseline = repository.findById(request.baselineId())
                .orElseThrow(() -> new NotFoundException("Baseline property was not found"));
        PredictionResult prediction = mlClient.predict(request.house());
        BigDecimal delta = prediction.predictedPrice().subtract(baseline.price());
        return new WhatIfResponse(
                request.baselineId(),
                baseline.price(),
                prediction.predictedPrice(),
                delta,
                prediction.warnings(),
                prediction.modelVersion()
        );
    }
}
