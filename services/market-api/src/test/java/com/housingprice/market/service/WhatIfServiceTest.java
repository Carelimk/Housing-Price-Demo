package com.housingprice.market.service;

import com.housingprice.market.dto.HouseFeatures;
import com.housingprice.market.dto.PropertyRow;
import com.housingprice.market.dto.WhatIfRequest;
import com.housingprice.market.dto.WhatIfResponse;
import com.housingprice.market.error.NotFoundException;
import com.housingprice.market.ml.MlClient;
import com.housingprice.market.ml.PredictionResult;
import com.housingprice.market.repository.MarketRepository;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class WhatIfServiceTest {

    private final MarketRepository repository = mock(MarketRepository.class);
    private final MlClient mlClient = mock(MlClient.class);
    private final WhatIfService service = new WhatIfService(repository, mlClient);

    private final HouseFeatures house = new HouseFeatures(
            1400, new BigDecimal("3.0"), new BigDecimal("2.0"), 1995,
            new BigDecimal("6500"), new BigDecimal("4.0"), new BigDecimal("7.8")
    );

    @Test
    void calculatesDeltaAgainstBaseline() {
        when(repository.findById(1)).thenReturn(Optional.of(new PropertyRow(
                1, 1550, new BigDecimal("3.0"), new BigDecimal("2.0"), 1997,
                new BigDecimal("6800"), new BigDecimal("4.1"), new BigDecimal("7.6"),
                new BigDecimal("185000"), new BigDecimal("119.35")
        )));
        when(mlClient.predict(house)).thenReturn(new PredictionResult(
                new BigDecimal("270383.69"), List.of(), "1.0.0"
        ));

        WhatIfResponse response = service.run(new WhatIfRequest(1, house));

        assertThat(response.baselinePrice()).isEqualByComparingTo("185000");
        assertThat(response.predictedPrice()).isEqualByComparingTo("270383.69");
        assertThat(response.delta()).isEqualByComparingTo("85383.69");
        assertThat(response.modelVersion()).isEqualTo("1.0.0");
    }

    @Test
    void missingBaselineReturnsNotFound() {
        when(repository.findById(99)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service.run(new WhatIfRequest(99, house)))
                .isInstanceOf(NotFoundException.class);
    }
}
