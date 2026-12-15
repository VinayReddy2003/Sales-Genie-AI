"""Google identity and administrator access approval."""

from alembic import op
import sqlalchemy as sa

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'google_access_requests',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('google_subject', sa.String(255),
                  unique=True, nullable=False),
        sa.Column('email', sa.String(320), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('user_id', sa.Integer(),
                  sa.ForeignKey('auth_users.id',
                                ondelete='SET NULL'),
                  unique=True, nullable=True),
        sa.Column('requested_at', sa.Integer(), nullable=False),
        sa.Column('reviewed_at', sa.Integer(), nullable=True),
        sa.Column('reviewed_by', sa.Integer(),
                  sa.ForeignKey('auth_users.id',
                                ondelete='SET NULL'),
                  nullable=True)
    )


def downgrade():
    op.drop_table('google_access_requests')
