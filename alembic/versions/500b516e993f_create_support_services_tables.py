"""create support services tables

Revision ID: 500b516e993f
Revises: 410ef089f842
Create Date: 2026-12-13 07:44:30.493847

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '500b516e993f'
down_revision: Union[str, Sequence[str], None] = '410ef089f842'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "support_services",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("slug", sa.String(64), nullable=False, unique=True),
        sa.Column("domain", sa.String(100), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.true()
        ),
    )
    op.add_column(
        "tickets",
        sa.Column("support_service_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_tickets_support_service_id",
        "tickets",
        "support_services",
        ["support_service_id"],
        ["id"],
    )
    op.create_index(
        "ix_tickets_support_service_id",
        "tickets",
        ["support_service_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_tickets_support_service_id", table_name="tickets")
    op.drop_constraint(
        "fk_tickets_support_service_id",
        "tickets",
        type_="foreignkey",
    )
    op.drop_column("tickets", "support_service_id")
    op.drop_table("support_services")
