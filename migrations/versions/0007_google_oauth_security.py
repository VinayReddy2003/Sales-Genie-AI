"""Secure Google OAuth state and login handoff."""

from alembic import op
import sqlalchemy as sa

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'google_oauth_states',
        sa.Column('state_hash', sa.String(64),
                  primary_key=True),
        sa.Column('nonce', sa.String(128),
                  nullable=False),
        sa.Column('code_verifier', sa.String(128),
                  nullable=False),
        sa.Column('expires_at', sa.Integer(),
                  nullable=False)
    )

    op.create_table(
        'google_login_handoffs',
        sa.Column('token_hash', sa.String(64),
                  primary_key=True),
        sa.Column('user_id', sa.Integer(),
                  sa.ForeignKey('auth_users.id',
                                ondelete='CASCADE'),
                  nullable=False),
        sa.Column('expires_at', sa.Integer(),
                  nullable=False)
    )


def downgrade():
    op.drop_table('google_login_handoffs')
    op.drop_table('google_oauth_states')
