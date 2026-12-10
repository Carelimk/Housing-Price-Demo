package com.housingprice.market.filter;

import com.housingprice.market.error.BadRequestException;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class MarketFilterTest {

    @Test
    void normalizesBedroomsAndProducesStableHash() {
        MarketFilter first = new MarketFilter(
                new BigDecimal("200000"), null,
                List.of(new BigDecimal("3"), new BigDecimal("2"), new BigDecimal("3.0")),
                null, null, null, null, null, null
        ).normalized();
        MarketFilter second = new MarketFilter(
                new BigDecimal("200000.00"), null,
                List.of(new BigDecimal("2"), new BigDecimal("3")),
                null, null, null, null, null, null
        ).normalized();

        assertThat(first.bedrooms()).containsExactly(
                new BigDecimal("2"), new BigDecimal("3")
        );
        assertThat(first.filterHash()).isEqualTo(second.filterHash());
    }

    @Test
    void rejectsInvertedPriceRange() {
        MarketFilter filter = new MarketFilter(
                new BigDecimal("300000"), new BigDecimal("200000"), List.of(),
                null, null, null, null, null, null
        );
        assertThatThrownBy(filter::validate)
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("price_min");
    }

    @Test
    void rejectsOutOfRangeYear() {
        MarketFilter filter = new MarketFilter(
                null, null, List.of(), null, 1700, 2100, null, null, null
        );
        assertThatThrownBy(filter::validate)
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("year");
    }
}
