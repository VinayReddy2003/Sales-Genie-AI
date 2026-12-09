"""Optional estimated deal value in whole INR; existing rows remain NULL."""
from alembic import op
import sqlalchemy as sa

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('leads', sa.Column('estimated_deal_value_inr', sa.Integer(),
        sa.CheckConstraint('estimated_deal_value_inr >= 0 AND estimated_deal_value_inr <= 1000000000', name='ck_lead_deal_value'),
        nullable=True))


def downgrade():
    # This removes saved estimates; not used during normal installation.
    op.drop_column('leads', 'estimated_deal_value_inr')
