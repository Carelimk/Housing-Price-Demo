package com.housingprice.market.filter;

import com.housingprice.market.error.BadRequestException;

import java.util.Arrays;

public enum SortField {
    PRICE("price", "price"),
    PRICE_PER_SQFT("price_per_sqft", "price_per_sqft"),
    SQUARE_FOOTAGE("square_footage", "square_footage"),
    YEAR_BUILT("year_built", "year_built"),
    SCHOOL_RATING("school_rating", "school_rating"),
    DISTANCE_TO_CITY_CENTER("distance_to_city_center", "distance_to_city_center");

    private final String apiName;
    private final String sqlColumn;

    SortField(String apiName, String sqlColumn) {
        this.apiName = apiName;
        this.sqlColumn = sqlColumn;
    }

    public String sqlColumn() {
        return sqlColumn;
    }

    public static SortField from(String value) {
        return Arrays.stream(values())
                .filter(item -> item.apiName.equalsIgnoreCase(value))
                .findFirst()
                .orElseThrow(() -> new BadRequestException("Unknown sort value: " + value));
    }
}
