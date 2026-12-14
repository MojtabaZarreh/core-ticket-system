"""add support service api key hash

Revision ID: 53ef799dad3a
Revises: 500b516e993f
Create Date: 2026-12-14 00:26:41.056832

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '53ef799dad3a'
down_revision: Union[str, Sequence[str], None] = '500b516e993f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "support_services",
        sa.Column("api_key_hash", sa.String(64), nullable=True),
    )
    op.create_index(
        "ix_support_services_api_key_hash",
        "support_services",
        ["api_key_hash"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_support_services_api_key_hash",
        table_name="support_services",
    )
    op.drop_column("support_services", "api_key_hash")
