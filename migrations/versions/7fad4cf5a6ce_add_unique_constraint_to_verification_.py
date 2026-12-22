"""add unique constraint to verification codes

Revision ID: 7fad4cf5a6ce
Revises: 0a1749782bc2
Create Date: 2026-12-22 17:11:33.160967

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7fad4cf5a6ce'
down_revision: Union[str, Sequence[str], None] = '0a1749782bc2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_verification_code_user_purpose",
        "verification_codes",
        ["user_id", "purpose"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_verification_code_user_purpose",
        "verification_codes",
        type_="unique",
    )
