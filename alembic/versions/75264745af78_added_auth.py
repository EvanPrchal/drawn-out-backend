"""added auth

Revision ID: 75264745af78
Revises: 962ba93d8c66
Create Date: 2025-09-04 08:52:14.622412

"""
from typing import Sequence

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = '75264745af78'
down_revision: str | Sequence[str] | None = '962ba93d8c66'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
