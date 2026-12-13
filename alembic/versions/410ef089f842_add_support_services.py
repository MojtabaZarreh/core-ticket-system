"""add support services

Revision ID: 410ef089f842
Revises: 4de127e337df
Create Date: 2026-12-13 07:12:35.187449

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '410ef089f842'
down_revision: Union[str, Sequence[str], None] = '4de127e337df'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass

def downgrade() -> None:
    pass
