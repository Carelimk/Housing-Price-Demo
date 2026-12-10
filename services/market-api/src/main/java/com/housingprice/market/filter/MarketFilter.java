package com.housingprice.market.filter;

import com.housingprice.market.error.BadRequestException;

import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Objects;

public record MarketFilter(
        BigDecimal priceMin,
        BigDecimal priceMax,
        List<BigDecimal> bedrooms,
        BigDecimal bathroomsMin,
        Integer yearMin,
        Integer yearMax,
        BigDecimal lotMin,
        BigDecimal distanceMax,
        BigDecimal schoolMin
) {
    public MarketFilter normalized() {
        var normalizedBedrooms = bedrooms == null
                ? List.<BigDecimal>of()
                : bedrooms.stream()
                        .filter(Objects::nonNull)
                        .map(MarketFilter::normalize)
                        .distinct()
                        .sorted()
                        .toList();
        return new MarketFilter(
                normalize(priceMin),
                normalize(priceMax),
                normalizedBedrooms,
                normalize(bathroomsMin),
                yearMin,
                yearMax,
                normalize(lotMin),
                normalize(distanceMax),
                normalize(schoolMin)
        );
    }

    public void validate() {
        if (isNegative(priceMin) || isNegative(priceMax) || isNegative(bathroomsMin)
                || isNegative(lotMin) || isNegative(distanceMax) || isNegative(schoolMin)) {
            throw new BadRequestException("Filter values cannot be negative");
        }
        if (priceMin != null && priceMax != null && priceMin.compareTo(priceMax) > 0) {
            throw new BadRequestException("price_min cannot exceed price_max");
        }
        if (yearMin != null && yearMax != null && yearMin > yearMax) {
            throw new BadRequestException("year_min cannot exceed year_max");
        }
        if ((yearMin != null && (yearMin < 1800 || yearMin > 2100))
                || (yearMax != null && (yearMax < 1800 || yearMax > 2100))) {
            throw new BadRequestException("year must be between 1800 and 2100");
        }
        if (schoolMin != null && schoolMin.compareTo(BigDecimal.TEN) > 0) {
            throw new BadRequestException("school_min cannot exceed 10");
        }
        if (bedrooms.stream().anyMatch(value -> value == null || value.signum() < 0)) {
            throw new BadRequestException("bedrooms values must be non-negative");
        }
    }

    public String filterHash() {
        String canonical = String.join("|",
                text(priceMin),
                text(priceMax),
                bedrooms.stream().map(MarketFilter::text).reduce("", (a, b) -> a + "," + b),
                text(bathroomsMin),
                text(yearMin),
                text(yearMax),
                text(lotMin),
                text(distanceMax),
                text(schoolMin)
        );
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256")
                    .digest(canonical.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(digest).substring(0, 24);
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 is unavailable", exception);
        }
    }

    private static String text(BigDecimal value) {
        return value == null ? "" : value.stripTrailingZeros().toPlainString();
    }

    private static String text(Integer value) {
        return value == null ? "" : value.toString();
    }

    private static BigDecimal normalize(BigDecimal value) {
        return value == null ? null : value.stripTrailingZeros();
    }

    private static boolean isNegative(BigDecimal value) {
        return value != null && value.signum() < 0;
    }
}
