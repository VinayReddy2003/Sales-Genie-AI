"""Database-backed login rate limiting."""

from alembic import op
import sqlalchemy as sa

revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'login_rate_limits',
        sa.Column('key', sa.String(80), primary_key=True),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('expires_at', sa.Integer(), nullable=False),
    )
    op.create_index(
        'ix_login_rate_limits_expires_at',
        'login_rate_limits',
        ['expires_at'],
    )


def downgrade():
    op.drop_index(
        'ix_login_rate_limits_expires_at',
        table_name='login_rate_limits',
    )
    op.drop_table('login_rate_limits')
