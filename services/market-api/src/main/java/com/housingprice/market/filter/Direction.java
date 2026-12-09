package com.housingprice.market.filter;

import com.housingprice.market.error.BadRequestException;

import java.util.Arrays;

public enum Direction {
    ASC,
    DESC;

    public static Direction from(String value) {
        return Arrays.stream(values())
                .filter(item -> item.name().equalsIgnoreCase(value))
                .findFirst()
                .orElseThrow(() -> new BadRequestException("Unknown direction: " + value));
    }

    public String sql() {
        return name();
    }
}
