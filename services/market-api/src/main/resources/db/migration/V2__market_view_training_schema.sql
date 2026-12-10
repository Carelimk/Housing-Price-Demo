-- The source table now lives in the training schema. Keep V1 unchanged so
-- existing Flyway histories remain valid; this migration upgrades both fresh
-- and already-migrated databases.
CREATE OR REPLACE VIEW analytics.v_market_properties AS
SELECT
    id,
    square_footage,
    bedrooms,
    bathrooms,
    year_built,
    lot_size,
    distance_to_city_center,
    school_rating,
    price,
    ingested_at,
    ROUND(price / NULLIF(square_footage, 0), 2) AS price_per_sqft,
    EXTRACT(YEAR FROM CURRENT_DATE)::int - year_built AS age,
    CASE
        WHEN price < 200000 THEN '<200k'
        WHEN price < 300000 THEN '200-300k'
        WHEN price < 400000 THEN '300-400k'
        ELSE '400k+'
    END AS price_band,
    CASE
        WHEN square_footage < 1200 THEN '<1200'
        WHEN square_footage < 1800 THEN '1200-1800'
        WHEN square_footage < 2400 THEN '1800-2400'
        ELSE '2400+'
    END AS size_band,
    CASE
        WHEN school_rating < 7 THEN '<7'
        WHEN school_rating < 8 THEN '7-8'
        WHEN school_rating < 9 THEN '8-9'
        ELSE '9+'
    END AS school_band,
    CASE
        WHEN distance_to_city_center < 3 THEN '<3'
        WHEN distance_to_city_center < 5 THEN '3-5'
        WHEN distance_to_city_center < 7 THEN '5-7'
        ELSE '7+'
    END AS distance_band
FROM training.housing_training_data;

-- Task 1 revision 0002 creates this only as a temporary bridge for V1 on a
-- fresh database. It is no longer part of the public schema contract.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relname = 'housing_training_data'
          AND c.relkind = 'v'
    ) THEN
        EXECUTE 'DROP VIEW public.housing_training_data';
    END IF;
END
$$;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'market_reader') THEN
        EXECUTE 'GRANT USAGE ON SCHEMA analytics TO market_reader';
        EXECUTE 'GRANT SELECT ON analytics.v_market_properties TO market_reader';
    END IF;
END
$$;
