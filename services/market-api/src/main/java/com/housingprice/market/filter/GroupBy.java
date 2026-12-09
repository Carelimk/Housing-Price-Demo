package com.housingprice.market.filter;

import com.housingprice.market.error.BadRequestException;

import java.util.Arrays;

public enum GroupBy {
    PRICE_BAND(
            "price_band",
            "CASE price_band WHEN '<200k' THEN 1 WHEN '200-300k' THEN 2 "
                    + "WHEN '300-400k' THEN 3 ELSE 4 END"
    ),
    SIZE_BAND(
            "size_band",
            "CASE size_band WHEN '<1200' THEN 1 WHEN '1200-1800' THEN 2 "
                    + "WHEN '1800-2400' THEN 3 ELSE 4 END"
    ),
    BEDROOMS("bedrooms", "bedrooms"),
    BATHROOMS("bathrooms", "bathrooms"),
    SCHOOL_BAND(
            "school_band",
            "CASE school_band WHEN '<7' THEN 1 WHEN '7-8' THEN 2 "
                    + "WHEN '8-9' THEN 3 ELSE 4 END"
    ),
    DISTANCE_BAND(
            "distance_band",
            "CASE distance_band WHEN '<3' THEN 1 WHEN '3-5' THEN 2 "
                    + "WHEN '5-7' THEN 3 ELSE 4 END"
    );

    private final String expression;
    private final String orderExpression;

    GroupBy(String expression, String orderExpression) {
        this.expression = expression;
        this.orderExpression = orderExpression;
    }

    public String expression() {
        return expression;
    }

    public String orderExpression() {
        return orderExpression;
    }

    public static GroupBy from(String value) {
        return Arrays.stream(values())
                .filter(item -> item.name().equalsIgnoreCase(value))
                .findFirst()
                .orElseThrow(() -> new BadRequestException("Unknown group_by value: " + value));
    }

    public String apiName() {
        return name().toLowerCase();
    }
}
