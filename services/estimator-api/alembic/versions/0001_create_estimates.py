"""Create estimator.estimates.

Revision ID: 0001
Revises:
Create Date: 2026-12-09
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS estimator")
    op.create_table(
        "estimates",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("label", sa.String(length=80), nullable=True),
        sa.Column("square_footage", sa.Integer(), nullable=False),
        sa.Column("bedrooms", sa.SmallInteger(), nullable=False),
        sa.Column("bathrooms", sa.Numeric(4, 1), nullable=False),
        sa.Column("year_built", sa.SmallInteger(), nullable=False),
        sa.Column("lot_size", sa.Numeric(12, 2), nullable=False),
        sa.Column("distance_to_city_center", sa.Numeric(10, 2), nullable=False),
        sa.Column("school_rating", sa.Numeric(5, 2), nullable=False),
        sa.Column("predicted_price", sa.Numeric(14, 2), nullable=False),
        sa.Column(
            "warnings",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("square_footage > 0", name="ck_estimates_square_footage"),
        sa.CheckConstraint("bedrooms >= 0", name="ck_estimates_bedrooms"),
        sa.CheckConstraint("bathrooms >= 0", name="ck_estimates_bathrooms"),
        sa.CheckConstraint(
            "year_built BETWEEN 1800 AND 2100", name="ck_estimates_year_built"
        ),
        sa.CheckConstraint("lot_size > 0", name="ck_estimates_lot_size"),
        sa.CheckConstraint(
            "distance_to_city_center >= 0", name="ck_estimates_distance"
        ),
        sa.CheckConstraint(
            "school_rating BETWEEN 0 AND 10", name="ck_estimates_school_rating"
        ),
        sa.CheckConstraint("predicted_price > 0", name="ck_estimates_predicted_price"),
        sa.PrimaryKeyConstraint("id"),
        schema="estimator",
    )
    op.create_index(
        "ix_estimates_created",
        "estimates",
        ["created_at"],
        unique=False,
        schema="estimator",
    )


def downgrade() -> None:
    op.drop_index("ix_estimates_created", table_name="estimates", schema="estimator")
    op.drop_table("estimates", schema="estimator")
