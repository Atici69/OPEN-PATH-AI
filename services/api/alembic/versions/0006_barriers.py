"""Aşama 4: engel bildirimleri ve alternatif rota alanları."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006_barriers"
down_revision: str | None = "0005_routes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "barrier_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("reporter_id", sa.Uuid(), nullable=True),
        sa.Column("place_id", sa.Uuid(), nullable=True),
        sa.Column("entrance_id", sa.Uuid(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("barrier_type", sa.String(length=32), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=True),
        sa.Column("severity", sa.String(length=16), nullable=False, server_default="medium"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
        sa.Column("expected_resolution_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["reporter_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["place_id"], ["places.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["entrance_id"], ["place_entrances.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["resolved_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_barrier_reports_place_id", "barrier_reports", ["place_id"])
    op.create_index("ix_barrier_reports_status", "barrier_reports", ["status"])
    op.create_index("ix_barrier_reports_coords", "barrier_reports", ["latitude", "longitude"])

    with op.batch_alter_table("route_requests") as batch_op:
        batch_op.add_column(sa.Column("parent_route_id", sa.Uuid(), nullable=True))
        batch_op.create_foreign_key(
            "fk_route_requests_parent_route_id",
            "route_requests",
            ["parent_route_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_route_requests_parent_route_id", ["parent_route_id"])
        batch_op.add_column(sa.Column("variant", sa.String(length=32), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("route_requests") as batch_op:
        batch_op.drop_column("variant")
        batch_op.drop_index("ix_route_requests_parent_route_id")
        batch_op.drop_constraint("fk_route_requests_parent_route_id", type_="foreignkey")
        batch_op.drop_column("parent_route_id")

    op.drop_index("ix_barrier_reports_coords", table_name="barrier_reports")
    op.drop_index("ix_barrier_reports_status", table_name="barrier_reports")
    op.drop_index("ix_barrier_reports_place_id", table_name="barrier_reports")
    op.drop_table("barrier_reports")
