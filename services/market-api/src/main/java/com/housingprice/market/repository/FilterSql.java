package com.housingprice.market.repository;

import com.housingprice.market.filter.MarketFilter;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;

import java.util.ArrayList;
import java.util.List;

public final class FilterSql {

    private FilterSql() {
    }

    public record Where(String sql, MapSqlParameterSource params) {
    }

    public static Where build(MarketFilter filter) {
        List<String> conditions = new ArrayList<>();
        MapSqlParameterSource params = new MapSqlParameterSource();

        if (filter.priceMin() != null) {
            conditions.add("price >= :priceMin");
            params.addValue("priceMin", filter.priceMin());
        }
        if (filter.priceMax() != null) {
            conditions.add("price <= :priceMax");
            params.addValue("priceMax", filter.priceMax());
        }
        if (!filter.bedrooms().isEmpty()) {
            conditions.add("bedrooms IN (:bedrooms)");
            params.addValue("bedrooms", filter.bedrooms());
        }
        if (filter.bathroomsMin() != null) {
            conditions.add("bathrooms >= :bathroomsMin");
            params.addValue("bathroomsMin", filter.bathroomsMin());
        }
        if (filter.yearMin() != null) {
            conditions.add("year_built >= :yearMin");
            params.addValue("yearMin", filter.yearMin());
        }
        if (filter.yearMax() != null) {
            conditions.add("year_built <= :yearMax");
            params.addValue("yearMax", filter.yearMax());
        }
        if (filter.lotMin() != null) {
            conditions.add("lot_size >= :lotMin");
            params.addValue("lotMin", filter.lotMin());
        }
        if (filter.distanceMax() != null) {
            conditions.add("distance_to_city_center <= :distanceMax");
            params.addValue("distanceMax", filter.distanceMax());
        }
        if (filter.schoolMin() != null) {
            conditions.add("school_rating >= :schoolMin");
            params.addValue("schoolMin", filter.schoolMin());
        }

        String sql = conditions.isEmpty() ? "" : " WHERE " + String.join(" AND ", conditions);
        return new Where(sql, params);
    }
}
