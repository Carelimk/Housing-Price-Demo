package com.housingprice.market.dto;

public record HealthResponse(
        String status,
        boolean database,
        boolean mlService,
        String cache
) {
}
