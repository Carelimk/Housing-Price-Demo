-- POSTGRES_DB (housing_price_db) is created by the postgres image entrypoint.
-- App 1 owns a separate database; it never writes the Task 1 training table.
CREATE DATABASE housing_estimator_db OWNER housing;
