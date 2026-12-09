-- POSTGRES_DB (housing_price_db) is created by the postgres image entrypoint.
-- App 1 owns a separate database; it never writes the Task 1 training table.
-- Omitting OWNER makes POSTGRES_USER the owner, so custom credentials still work.
CREATE DATABASE housing_estimator_db;

-- App 2 runtime role: read-only market analytics.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'market_reader') THEN
        CREATE ROLE market_reader LOGIN PASSWORD 'market_reader';
    END IF;
END
$$;

GRANT CONNECT ON DATABASE housing_price_db TO market_reader;
-- The analytics view is created later by the market-api Flyway migration.
-- That migration grants USAGE on analytics and SELECT on the view.
