"""Add global ticket access to users."""

from alembic import op
import sqlalchemy as sa


revision = "dc8bfa61d9d4"
down_revision = "dc0862b3a5be"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "has_global_ticket_access",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "has_global_ticket_access")
