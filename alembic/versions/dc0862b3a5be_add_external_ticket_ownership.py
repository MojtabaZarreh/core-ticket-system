"""Add external ticket ownership.

Revision ID: dc0862b3a5be
Revises: 53ef799dad3a
"""

from alembic import op
import sqlalchemy as sa


revision = "dc0862b3a5be"
down_revision = "53ef799dad3a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tickets", sa.Column("external_user_id", sa.String(128), nullable=True)
    )
    op.alter_column("tickets", "user_id", existing_type=sa.Integer(), nullable=True)
    op.alter_column("messages", "sender_id", existing_type=sa.Integer(), nullable=True)
    op.create_check_constraint(
        "ck_tickets_owner",
        "tickets",
        "(user_id IS NOT NULL AND external_user_id IS NULL) OR "
        "(user_id IS NULL AND support_service_id IS NOT NULL "
        "AND external_user_id IS NOT NULL)",
    )
    op.create_index(
        "ix_tickets_external_owner", "tickets", ["support_service_id", "external_user_id"]
    )


def downgrade() -> None:
    op.alter_column("messages", "sender_id", existing_type=sa.Integer(), nullable=False)
    op.alter_column("tickets", "user_id", existing_type=sa.Integer(), nullable=False)
    op.drop_index("ix_tickets_external_owner", table_name="tickets")
    op.drop_constraint("ck_tickets_owner", "tickets", type_="check")
    op.drop_column("tickets", "external_user_id")
