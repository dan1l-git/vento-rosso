"""add sort_order to trims and options

Revision ID: ea8162792a4d
Revises: 8dc1dff8f6cf
Create Date: 2026-08-11 10:43:39.078332

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ea8162792a4d'
down_revision = '8dc1dff8f6cf'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('trims', sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('options', sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'))


def downgrade():
    op.drop_column('options', 'sort_order')
    op.drop_column('trims', 'sort_order')
