"""Move labelled training data from public to the training schema.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-10

The public compatibility view is intentionally temporary. It exists only so
App 2's historical Flyway V1 migration can still run against a fresh database;
Flyway V2 replaces the analytics view with a training-schema definition and
removes this compatibility view.
"""

from __future__ import annotations

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS training")
    op.execute(
        """
        DO $$
        BEGIN
            IF to_regclass('public.housing_training_data') IS NOT NULL
               AND to_regclass('training.housing_training_data') IS NULL THEN
                ALTER TABLE public.housing_training_data SET SCHEMA training;
            END IF;

            IF to_regclass('public.housing_training_data') IS NULL
               AND to_regclass('training.housing_training_data') IS NOT NULL THEN
                EXECUTE 'CREATE VIEW public.housing_training_data AS '
                        'SELECT * FROM training.housing_training_data';
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS public.housing_training_data")
    op.execute("ALTER TABLE training.housing_training_data SET SCHEMA public")
