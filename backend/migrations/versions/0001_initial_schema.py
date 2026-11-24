"""initial schema

Revision ID: 0001
Revises: 
Create Date: 2026-11-03 01:30:25.260882

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('companies',
    sa.Column('company_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('industry', sa.String(), nullable=True),
    sa.Column('description', sa.String(), nullable=True),
    sa.Column('state', sa.String(length=2), nullable=True),
    sa.Column('employee_reviews', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.PrimaryKeyConstraint('company_id', name=op.f('pk_companies')),
    sa.UniqueConstraint('name', name=op.f('uq_companies_name'))
    )
    op.create_table('users',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('email', sa.String(), nullable=False),
    sa.Column('password_hash', sa.String(), nullable=True),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_users'))
    )
    op.create_index('uq_users_email_lower', 'users', [sa.literal_column('lower(email)')], unique=True)
    op.create_table('job_listings',
    sa.Column('listing_id', sa.Uuid(), nullable=False),
    sa.Column('company_id', sa.Uuid(), nullable=True),
    sa.Column('title', sa.String(), nullable=False),
    sa.Column('description', sa.String(), nullable=True),
    sa.Column('required_skills', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('salary', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.ForeignKeyConstraint(['company_id'], ['companies.company_id'], name=op.f('fk_job_listings_company_id_companies'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('listing_id', name=op.f('pk_job_listings'))
    )
    op.create_index(op.f('ix_job_listings_company_id'), 'job_listings', ['company_id'], unique=False)
    op.create_table('match_criteria',
    sa.Column('criteria_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('minimum_salary', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('minimum_match_score', sa.Integer(), nullable=False),
    sa.Column('work_preference', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('mandatory_requirements', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.CheckConstraint('minimum_match_score BETWEEN 75 AND 100', name=op.f('ck_match_criteria_minimum_match_score_range')),
    sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], name=op.f('fk_match_criteria_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('criteria_id', name=op.f('pk_match_criteria')),
    sa.UniqueConstraint('user_id', name=op.f('uq_match_criteria_user_id'))
    )
    op.create_table('user_profiles',
    sa.Column('profile_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('resume_text', sa.String(), nullable=True),
    sa.Column('education', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('work_experience', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('projects', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('skills', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], name=op.f('fk_user_profiles_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('profile_id', name=op.f('pk_user_profiles')),
    sa.UniqueConstraint('user_id', name=op.f('uq_user_profiles_user_id'))
    )
    op.create_table('evaluation_results',
    sa.Column('result_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('listing_id', sa.Uuid(), nullable=False),
    sa.Column('match_score', sa.Integer(), nullable=True),
    sa.Column('resume_score', sa.Integer(), nullable=True),
    sa.Column('company_score', sa.Integer(), nullable=True),
    sa.Column('failed_criteria', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('explanation', sa.String(), nullable=True),
    sa.Column('auto_apply_eligible', sa.Boolean(), nullable=True),
    sa.Column('evaluated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('auto_apply_eligible IS NOT TRUE OR COALESCE(match_score, 0) >= 75', name=op.f('ck_evaluation_results_eligible_needs_passing_score')),
    sa.CheckConstraint('company_score BETWEEN 0 AND 100', name=op.f('ck_evaluation_results_company_score_range')),
    sa.CheckConstraint('match_score BETWEEN 0 AND 100', name=op.f('ck_evaluation_results_match_score_range')),
    sa.CheckConstraint('resume_score BETWEEN 0 AND 100', name=op.f('ck_evaluation_results_resume_score_range')),
    sa.ForeignKeyConstraint(['listing_id'], ['job_listings.listing_id'], name=op.f('fk_evaluation_results_listing_id_job_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], name=op.f('fk_evaluation_results_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('result_id', name=op.f('pk_evaluation_results')),
    sa.UniqueConstraint('user_id', 'listing_id', name=op.f('uq_evaluation_results_user_id'))
    )
    op.create_index(op.f('ix_evaluation_results_listing_id'), 'evaluation_results', ['listing_id'], unique=False)
    op.create_table('job_applications',
    sa.Column('application_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('listing_id', sa.Uuid(), nullable=False),
    sa.Column('status', sa.Enum('draft', 'pending_review', 'approved', 'discarded', name='status', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('autofill_status', sa.Enum('not_started', 'form_detected', 'data_retrieved', 'mapping_fields', 'populating_form', 'review_required', 'ready_for_review', 'completed', 'error', name='autofill_status', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('submission_status', sa.Enum('not_submitted', 'submitted', 'failed', name='submission_status', native_enum=False, create_constraint=True), nullable=False),
    sa.CheckConstraint("submission_status = 'not_submitted' OR status = 'approved'", name=op.f('ck_job_applications_submit_requires_approval')),
    sa.ForeignKeyConstraint(['listing_id'], ['job_listings.listing_id'], name=op.f('fk_job_applications_listing_id_job_listings')),
    sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], name=op.f('fk_job_applications_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('application_id', name=op.f('pk_job_applications')),
    sa.UniqueConstraint('user_id', 'listing_id', name=op.f('uq_job_applications_user_id'))
    )
    op.create_index(op.f('ix_job_applications_listing_id'), 'job_applications', ['listing_id'], unique=False)
    op.create_table('skill_recommendations',
    sa.Column('recommendation_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('listing_id', sa.Uuid(), nullable=False),
    sa.Column('skill_gap', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('suggested_skills', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('learning_resources', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.ForeignKeyConstraint(['listing_id'], ['job_listings.listing_id'], name=op.f('fk_skill_recommendations_listing_id_job_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], name=op.f('fk_skill_recommendations_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('recommendation_id', name=op.f('pk_skill_recommendations')),
    sa.UniqueConstraint('user_id', 'listing_id', name=op.f('uq_skill_recommendations_user_id'))
    )
    op.create_index(op.f('ix_skill_recommendations_listing_id'), 'skill_recommendations', ['listing_id'], unique=False)
    op.create_table('application_fields',
    sa.Column('field_id', sa.Uuid(), nullable=False),
    sa.Column('application_id', sa.Uuid(), nullable=False),
    sa.Column('field_name', sa.String(), nullable=False),
    sa.Column('value', sa.String(), nullable=True),
    sa.Column('required_field', sa.Boolean(), nullable=False),
    sa.Column('validation_status', sa.Enum('pending', 'valid', 'invalid', 'manual_entry_required', name='validation_status', native_enum=False, create_constraint=True), nullable=False),
    sa.ForeignKeyConstraint(['application_id'], ['job_applications.application_id'], name=op.f('fk_application_fields_application_id_job_applications'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('field_id', name=op.f('pk_application_fields')),
    sa.UniqueConstraint('application_id', 'field_name', name=op.f('uq_application_fields_application_id'))
    )
    op.create_table('check_ins',
    sa.Column('check_in_id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('application_id', sa.Uuid(), nullable=True),
    sa.Column('due_date', sa.DateTime(timezone=True), nullable=False),
    sa.Column('completion_status', sa.Enum('pending', 'sent', 'completed', 'failed', name='completion_status', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('user_feedback', sa.String(), nullable=True),
    sa.Column('frequency_in_days', sa.Integer(), nullable=False),
    sa.CheckConstraint('frequency_in_days > 0', name=op.f('ck_check_ins_frequency_positive')),
    sa.ForeignKeyConstraint(['application_id'], ['job_applications.application_id'], name=op.f('fk_check_ins_application_id_job_applications'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], name=op.f('fk_check_ins_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('check_in_id', name=op.f('pk_check_ins'))
    )
    op.create_index(op.f('ix_check_ins_application_id'), 'check_ins', ['application_id'], unique=False)
    op.create_index(op.f('ix_check_ins_user_id'), 'check_ins', ['user_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_check_ins_user_id'), table_name='check_ins')
    op.drop_index(op.f('ix_check_ins_application_id'), table_name='check_ins')
    op.drop_table('check_ins')
    op.drop_table('application_fields')
    op.drop_index(op.f('ix_skill_recommendations_listing_id'), table_name='skill_recommendations')
    op.drop_table('skill_recommendations')
    op.drop_index(op.f('ix_job_applications_listing_id'), table_name='job_applications')
    op.drop_table('job_applications')
    op.drop_index(op.f('ix_evaluation_results_listing_id'), table_name='evaluation_results')
    op.drop_table('evaluation_results')
    op.drop_table('user_profiles')
    op.drop_table('match_criteria')
    op.drop_index(op.f('ix_job_listings_company_id'), table_name='job_listings')
    op.drop_table('job_listings')
    op.drop_index('uq_users_email_lower', table_name='users')
    op.drop_table('users')
    op.drop_table('companies')
