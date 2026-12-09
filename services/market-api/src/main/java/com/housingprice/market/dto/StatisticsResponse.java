package com.housingprice.market.dto;

import java.util.List;

public record StatisticsResponse(String groupBy, List<StatisticBucket> buckets) {
}
