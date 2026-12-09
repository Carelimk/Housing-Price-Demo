-- POSTGRES_DB (housing_price_db) is created by the postgres image entrypoint.
-- App 1 owns a separate database; it never writes the Task 1 training table.
-- Omitting OWNER makes POSTGRES_USER the owner, so custom credentials still work.
CREATE DATABASE housing_estimator_db;
