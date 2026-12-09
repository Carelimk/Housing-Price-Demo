package com.housingprice.market.dto;

import java.util.List;

public record PagedProperties(
        List<PropertyRow> items,
        long total,
        int page,
        int size
) {
}
