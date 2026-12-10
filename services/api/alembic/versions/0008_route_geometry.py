"""Aşama 3: gerçek rota sağlayıcısı için geometri saklama."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0008_route_geometry"
down_revision: str | None = "0007_access_token_revocation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "route_requests",
        sa.Column("geometry", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("route_requests", "geometry")
