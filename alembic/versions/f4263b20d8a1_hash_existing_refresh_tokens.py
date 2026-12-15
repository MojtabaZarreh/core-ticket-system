"""Hash existing refresh tokens.

Revision ID: f4263b20d8a1
Revises: dc0862b3a5be
"""

from alembic import op


revision = "f4263b20d8a1"
down_revision = "dc0862b3a5be"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE refresh_tokens SET token = encode(sha256(convert_to(token, 'UTF8')), 'hex')")


def downgrade() -> None:
    # Plaintext credentials cannot be recovered from their digests.
    op.execute("UPDATE refresh_tokens SET is_revoked = TRUE")
