package com.housingprice.market.filter;

import io.swagger.v3.oas.annotations.media.Schema;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

/**
 * Spring MVC query-parameter binding target.
 */
@Schema(description = "Optional market filters. All fields are query parameters.")
public class FilterParams {
    @Schema(name = "price_min", description = "Minimum price")
    private BigDecimal priceMin;

    @Schema(name = "price_max", description = "Maximum price")
    private BigDecimal priceMax;

    @Schema(name = "bedrooms", description = "Repeatable bedroom filter")
    private List<BigDecimal> bedrooms = new ArrayList<>();

    @Schema(name = "bathrooms_min", description = "Minimum bathrooms")
    private BigDecimal bathroomsMin;

    @Schema(name = "year_min", description = "Minimum year built")
    private Integer yearMin;

    @Schema(name = "year_max", description = "Maximum year built")
    private Integer yearMax;

    @Schema(name = "lot_min", description = "Minimum lot size")
    private BigDecimal lotMin;

    @Schema(name = "distance_max", description = "Maximum distance to city centre")
    private BigDecimal distanceMax;

    @Schema(name = "school_min", description = "Minimum school rating")
    private BigDecimal schoolMin;

    public BigDecimal getPriceMin() {
        return priceMin;
    }

    // Spring MVC binds query parameter names, which are snake_case. Expose
    // underscore aliases in addition to the normal camelCase properties.
    public void setPrice_min(BigDecimal value) {
        this.priceMin = value;
    }

    public void setPrice_max(BigDecimal value) {
        this.priceMax = value;
    }

    public void setBathrooms_min(BigDecimal value) {
        this.bathroomsMin = value;
    }

    public void setYear_min(Integer value) {
        this.yearMin = value;
    }

    public void setYear_max(Integer value) {
        this.yearMax = value;
    }

    public void setLot_min(BigDecimal value) {
        this.lotMin = value;
    }

    public void setDistance_max(BigDecimal value) {
        this.distanceMax = value;
    }

    public void setSchool_min(BigDecimal value) {
        this.schoolMin = value;
    }

    public void setPriceMin(BigDecimal priceMin) {
        this.priceMin = priceMin;
    }

    public BigDecimal getPriceMax() {
        return priceMax;
    }

    public void setPriceMax(BigDecimal priceMax) {
        this.priceMax = priceMax;
    }

    public List<BigDecimal> getBedrooms() {
        return bedrooms;
    }

    public void setBedrooms(List<BigDecimal> bedrooms) {
        this.bedrooms = bedrooms == null ? new ArrayList<>() : bedrooms;
    }

    public BigDecimal getBathroomsMin() {
        return bathroomsMin;
    }

    public void setBathroomsMin(BigDecimal bathroomsMin) {
        this.bathroomsMin = bathroomsMin;
    }

    public Integer getYearMin() {
        return yearMin;
    }

    public void setYearMin(Integer yearMin) {
        this.yearMin = yearMin;
    }

    public Integer getYearMax() {
        return yearMax;
    }

    public void setYearMax(Integer yearMax) {
        this.yearMax = yearMax;
    }

    public BigDecimal getLotMin() {
        return lotMin;
    }

    public void setLotMin(BigDecimal lotMin) {
        this.lotMin = lotMin;
    }

    public BigDecimal getDistanceMax() {
        return distanceMax;
    }

    public void setDistanceMax(BigDecimal distanceMax) {
        this.distanceMax = distanceMax;
    }

    public BigDecimal getSchoolMin() {
        return schoolMin;
    }

    public void setSchoolMin(BigDecimal schoolMin) {
        this.schoolMin = schoolMin;
    }

    public MarketFilter toFilter() {
        return new MarketFilter(
                priceMin,
                priceMax,
                bedrooms,
                bathroomsMin,
                yearMin,
                yearMax,
                lotMin,
                distanceMax,
                schoolMin
        ).normalized();
    }
}
