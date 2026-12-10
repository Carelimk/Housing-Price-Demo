"""Create housing_training_data.

Revision ID: 0001
Revises:
Create Date: 2026-12-09
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS training")
    op.create_table(
        "housing_training_data",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("square_footage", sa.Integer(), nullable=False),
        sa.Column("bedrooms", sa.SmallInteger(), nullable=False),
        sa.Column("bathrooms", sa.Numeric(4, 1), nullable=False),
        sa.Column("year_built", sa.SmallInteger(), nullable=False),
        sa.Column("lot_size", sa.Numeric(12, 2), nullable=False),
        sa.Column("distance_to_city_center", sa.Numeric(10, 2), nullable=False),
        sa.Column("school_rating", sa.Numeric(5, 2), nullable=False),
        sa.Column("price", sa.Numeric(14, 2), nullable=False),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("square_footage > 0", name="ck_housing_square_footage_positive"),
        sa.CheckConstraint("bedrooms >= 0", name="ck_housing_bedrooms_non_negative"),
        sa.CheckConstraint("bathrooms >= 0", name="ck_housing_bathrooms_non_negative"),
        sa.CheckConstraint(
            "year_built BETWEEN 1800 AND 2100", name="ck_housing_year_built_range"
        ),
        sa.CheckConstraint("lot_size > 0", name="ck_housing_lot_size_positive"),
        sa.CheckConstraint(
            "distance_to_city_center >= 0", name="ck_housing_distance_non_negative"
        ),
        sa.CheckConstraint(
            "school_rating BETWEEN 0 AND 10", name="ck_housing_school_rating_range"
        ),
        sa.CheckConstraint("price > 0", name="ck_housing_price_positive"),
        sa.PrimaryKeyConstraint("id"),
        schema="training",
    )


def downgrade() -> None:
    op.drop_table("housing_training_data", schema="training")
