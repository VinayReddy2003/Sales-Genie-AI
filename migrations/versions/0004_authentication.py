"""Local user accounts and revocable login sessions."""
from alembic import op
import sqlalchemy as sa
revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('auth_users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('username', sa.String(64), unique=True, nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('role', sa.String(16), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False))
    op.create_table('auth_sessions',
        sa.Column('jti', sa.String(64), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('auth_users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('expires_at', sa.Integer(), nullable=False))

def downgrade():
    op.drop_table('auth_sessions')
    op.drop_table('auth_users')
