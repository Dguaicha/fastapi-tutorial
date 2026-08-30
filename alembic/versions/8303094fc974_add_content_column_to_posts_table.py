"""add content column to posts table

Revision ID: 8303094fc974
Revises: d62f9edb593b
Create Date: 2026-08-30 10:18:43.413517

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8303094fc974'
down_revision: Union[str, Sequence[str], None] = 'd62f9edb593b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('posts', sa.Column('content', sa.String(), nullable=False))
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('posts', 'content')
    pass
