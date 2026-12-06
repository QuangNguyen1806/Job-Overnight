"""Store one current resume per user for MVP integration."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
revision = '0002_resume_records'
down_revision = '0001'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('resume_records',
        sa.Column('resume_id', sa.Uuid(), primary_key=True),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('filename', sa.String(), nullable=False),
        sa.Column('pdf', sa.LargeBinary(), nullable=False),
        sa.Column('extracted_data', JSONB(), nullable=False),
        sa.Column('profile_data', JSONB(), nullable=False),
        sa.Column('analysis', JSONB(), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))

def downgrade():
    op.drop_table('resume_records')
