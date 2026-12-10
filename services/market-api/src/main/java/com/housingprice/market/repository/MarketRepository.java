package com.housingprice.market.repository;

import com.housingprice.market.dto.FilterOptionsResponse;
import com.housingprice.market.dto.OverviewResponse;
import com.housingprice.market.dto.PropertyRow;
import com.housingprice.market.dto.Range;
import com.housingprice.market.dto.StatisticBucket;
import com.housingprice.market.dto.StatisticsResponse;
import com.housingprice.market.filter.Direction;
import com.housingprice.market.filter.GroupBy;
import com.housingprice.market.filter.MarketFilter;
import com.housingprice.market.filter.SortField;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Optional;

@Repository
public class MarketRepository {

    private static final String VIEW = "analytics.v_market_properties";

    private static final RowMapper<PropertyRow> PROPERTY_ROW_MAPPER = (rs, rowNum) -> new PropertyRow(
            rs.getInt("id"),
            rs.getInt("square_footage"),
            rs.getBigDecimal("bedrooms"),
            rs.getBigDecimal("bathrooms"),
            rs.getInt("year_built"),
            rs.getBigDecimal("lot_size"),
            rs.getBigDecimal("distance_to_city_center"),
            rs.getBigDecimal("school_rating"),
            rs.getBigDecimal("price"),
            rs.getBigDecimal("price_per_sqft")
    );

    private final NamedParameterJdbcTemplate jdbc;

    public MarketRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public FilterOptionsResponse filterOptions() {
        String sql = """
                SELECT
                    MIN(price) AS min_price,
                    MAX(price) AS max_price,
                    MIN(square_footage) AS min_sqft,
                    MAX(square_footage) AS max_sqft,
                    MIN(year_built) AS min_year,
                    MAX(year_built) AS max_year,
                    MIN(lot_size) AS min_lot,
                    MAX(lot_size) AS max_lot,
                    MIN(distance_to_city_center) AS min_distance,
                    MAX(distance_to_city_center) AS max_distance,
                    MIN(school_rating) AS min_school,
                    MAX(school_rating) AS max_school
                FROM %s
                """.formatted(VIEW);

        List<BigDecimal> bedrooms = jdbc.getJdbcTemplate().queryForList(
                "SELECT DISTINCT bedrooms FROM " + VIEW + " ORDER BY bedrooms", BigDecimal.class);
        List<BigDecimal> bathrooms = jdbc.getJdbcTemplate().queryForList(
                "SELECT DISTINCT bathrooms FROM " + VIEW + " ORDER BY bathrooms", BigDecimal.class);

        return jdbc.query(sql, rs -> {
            if (!rs.next()) {
                return new FilterOptionsResponse(
                        new Range<>(null, null),
                        new Range<>(null, null),
                        bedrooms,
                        bathrooms,
                        new Range<>(null, null),
                        new Range<>(null, null),
                        new Range<>(null, null),
                        new Range<>(null, null)
                );
            }
            return new FilterOptionsResponse(
                    new Range<>(rs.getBigDecimal("min_price"), rs.getBigDecimal("max_price")),
                    new Range<>(rs.getInt("min_sqft"), rs.getInt("max_sqft")),
                    bedrooms,
                    bathrooms,
                    new Range<>(rs.getInt("min_year"), rs.getInt("max_year")),
                    new Range<>(rs.getBigDecimal("min_lot"), rs.getBigDecimal("max_lot")),
                    new Range<>(
                            rs.getBigDecimal("min_distance"),
                            rs.getBigDecimal("max_distance")
                    ),
                    new Range<>(rs.getBigDecimal("min_school"), rs.getBigDecimal("max_school"))
            );
        });
    }

    public OverviewResponse overview(MarketFilter filter) {
        FilterSql.Where where = FilterSql.build(filter);
        String sql = """
                SELECT
                    COUNT(*) AS property_count,
                    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) AS median_price,
                    AVG(price) AS average_price,
                    AVG(price_per_sqft) AS average_price_per_sqft,
                    AVG(school_rating) AS average_school_rating,
                    MIN(price) AS min_price,
                    MAX(price) AS max_price
                FROM %s%s
                """.formatted(VIEW, where.sql());

        return jdbc.queryForObject(sql, where.params(), (rs, rowNum) -> new OverviewResponse(
                rs.getLong("property_count"),
                rs.getBigDecimal("median_price"),
                rs.getBigDecimal("average_price"),
                rs.getBigDecimal("average_price_per_sqft"),
                rs.getBigDecimal("average_school_rating"),
                rs.getBigDecimal("min_price"),
                rs.getBigDecimal("max_price")
        ));
    }

    public StatisticsResponse statistics(MarketFilter filter, GroupBy groupBy) {
        FilterSql.Where where = FilterSql.build(filter);
        String sql = """
                SELECT
                    %s::text AS label,
                    COUNT(*) AS property_count,
                    AVG(price) AS average_price,
                    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) AS median_price,
                    AVG(price_per_sqft) AS average_price_per_sqft
                FROM %s%s
                GROUP BY %s
                ORDER BY %s
                """.formatted(
                groupBy.expression(),
                VIEW,
                where.sql(),
                groupBy.expression(),
                groupBy.orderExpression()
        );

        List<StatisticBucket> buckets = jdbc.query(sql, where.params(), (rs, rowNum) -> new StatisticBucket(
                rs.getString("label"),
                rs.getLong("property_count"),
                rs.getBigDecimal("average_price"),
                rs.getBigDecimal("median_price"),
                rs.getBigDecimal("average_price_per_sqft")
        ));
        return new StatisticsResponse(groupBy.apiName(), buckets);
    }

    public long count(MarketFilter filter) {
        FilterSql.Where where = FilterSql.build(filter);
        String sql = "SELECT COUNT(*) FROM " + VIEW + where.sql();
        Long count = jdbc.queryForObject(sql, where.params(), Long.class);
        return count == null ? 0 : count;
    }

    public List<PropertyRow> properties(
            MarketFilter filter,
            SortField sort,
            Direction direction,
            int page,
            int size
    ) {
        FilterSql.Where where = FilterSql.build(filter);
        MapSqlParameterSource params = where.params()
                .addValue("limit", size)
                .addValue("offset", (long) (page - 1) * size);
        String sql = """
                SELECT id, square_footage, bedrooms, bathrooms, year_built, lot_size,
                       distance_to_city_center, school_rating, price, price_per_sqft
                FROM %s%s
                ORDER BY %s %s, id ASC
                LIMIT :limit OFFSET :offset
                """.formatted(VIEW, where.sql(), sort.sqlColumn(), direction.sql());
        return jdbc.query(sql, params, PROPERTY_ROW_MAPPER);
    }

    public List<PropertyRow> exportRows(
            MarketFilter filter,
            SortField sort,
            Direction direction,
            int maxRows
    ) {
        FilterSql.Where where = FilterSql.build(filter);
        MapSqlParameterSource params = where.params().addValue("limit", maxRows);
        String sql = """
                SELECT id, square_footage, bedrooms, bathrooms, year_built, lot_size,
                       distance_to_city_center, school_rating, price, price_per_sqft
                FROM %s%s
                ORDER BY %s %s, id ASC
                LIMIT :limit
                """.formatted(VIEW, where.sql(), sort.sqlColumn(), direction.sql());
        return jdbc.query(sql, params, PROPERTY_ROW_MAPPER);
    }

    public Optional<PropertyRow> findById(int id) {
        String sql = """
                SELECT id, square_footage, bedrooms, bathrooms, year_built, lot_size,
                       distance_to_city_center, school_rating, price, price_per_sqft
                FROM %s WHERE id = :id
                """.formatted(VIEW);
        return jdbc.query(sql, new MapSqlParameterSource("id", id), PROPERTY_ROW_MAPPER)
                .stream()
                .findFirst();
    }

    public String datasetVersion() {
        String sql = """
                SELECT COUNT(*) AS row_count,
                       COALESCE(MAX(id), 0) AS max_id,
                       COALESCE(MAX(ingested_at)::text, '') AS last_ingested
                FROM %s
                """.formatted(VIEW);
        String raw = jdbc.queryForObject(sql, new MapSqlParameterSource(), (rs, rowNum) ->
                rs.getLong("row_count") + ":" + rs.getInt("max_id") + ":" + rs.getString("last_ingested"));
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256")
                    .digest((raw == null ? "" : raw).getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(digest).substring(0, 24);
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 is unavailable", exception);
        }
    }
}
