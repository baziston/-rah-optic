"""add authentication, RBAC and product options

Creates the users / roles / auth_sessions / audit_logs tables, seeds the five
built-in roles, and adds the `options` column that declares product variant axes.

Revision ID: b7c1d2e3f4a5
Revises: df74ee022aab
Create Date: 2026-11-28 12:00:00.000000

"""
import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7c1d2e3f4a5'
down_revision: Union[str, Sequence[str], None] = 'df74ee022aab'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Seeded roles. These lists are frozen here on purpose: a migration must not
# change behaviour when application code is edited later. Keep them in sync with
# backend/app/core/permissions.py (DEFAULT_ROLES) when adding permissions.
ALL_PERMISSIONS = [
    'products:read', 'products:write',
    'categories:read', 'categories:write',
    'variants:read', 'variants:write',
    'orders:read', 'orders:write',
    'customers:read', 'customers:write',
    'users:read', 'users:write',
    'roles:read', 'roles:write',
    'content:read', 'content:write',
    'reports:read', 'audit:read',
]

MANAGER_PERMISSIONS = [
    'products:read', 'products:write',
    'categories:read', 'categories:write',
    'variants:read', 'variants:write',
    'orders:read', 'orders:write',
    'customers:read', 'customers:write',
    'content:read', 'content:write',
    'reports:read',
]

SUPPORT_PERMISSIONS = [
    'products:read',
    'categories:read',
    'variants:read',
    'orders:read', 'orders:write',
    'customers:read', 'customers:write',
]

CONTENT_PERMISSIONS = [
    'products:read',
    'categories:read',
    'content:read', 'content:write',
]

ROLE_SEED = [
    {
        'id': uuid.UUID('3f1c9b1e-0000-4000-8000-000000000001'),
        'name': 'admin',
        'title': 'مدیر کل',
        'description': 'دسترسی کامل به تمام بخش‌های پنل مدیریت',
        'permissions': ALL_PERMISSIONS,
        'is_system': True,
    },
    {
        'id': uuid.UUID('3f1c9b1e-0000-4000-8000-000000000002'),
        'name': 'manager',
        'title': 'مدیر فروشگاه',
        'description': 'مدیریت محصولات، سفارش‌ها، مشتریان و محتوا',
        'permissions': MANAGER_PERMISSIONS,
        'is_system': True,
    },
    {
        'id': uuid.UUID('3f1c9b1e-0000-4000-8000-000000000003'),
        'name': 'support',
        'title': 'پشتیبانی',
        'description': 'پیگیری سفارش‌ها و پاسخ به مشتریان',
        'permissions': SUPPORT_PERMISSIONS,
        'is_system': True,
    },
    {
        'id': uuid.UUID('3f1c9b1e-0000-4000-8000-000000000004'),
        'name': 'content',
        'title': 'مدیر محتوا',
        'description': 'مدیریت صفحات، بنرها و اطلاعات سایت',
        'permissions': CONTENT_PERMISSIONS,
        'is_system': True,
    },
    {
        'id': uuid.UUID('3f1c9b1e-0000-4000-8000-000000000005'),
        'name': 'customer',
        'title': 'مشتری',
        'description': 'حساب مشتری فروشگاه؛ بدون دسترسی به پنل مدیریت',
        'permissions': [],
        'is_system': True,
    },
]


def upgrade() -> None:
    """Upgrade schema."""
    # --- products.options ---------------------------------------------------
    op.add_column(
        'products',
        sa.Column(
            'options',
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'::json"),
        ),
    )

    # --- roles --------------------------------------------------------------
    op.create_table(
        'roles',
        sa.Column('name', sa.String(length=60), nullable=False),
        sa.Column('title', sa.String(length=120), nullable=False),
        sa.Column('description', sa.String(length=300), nullable=True),
        sa.Column('permissions', sa.JSON(), nullable=False),
        sa.Column('is_system', sa.Boolean(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_roles_name'), 'roles', ['name'], unique=True)

    roles_table = sa.table(
        'roles',
        sa.column('id', sa.Uuid()),
        sa.column('name', sa.String(length=60)),
        sa.column('title', sa.String(length=120)),
        sa.column('description', sa.String(length=300)),
        sa.column('permissions', sa.JSON()),
        sa.column('is_system', sa.Boolean()),
    )
    op.bulk_insert(roles_table, ROLE_SEED)

    # --- users --------------------------------------------------------------
    op.create_table(
        'users',
        sa.Column('full_name', sa.String(length=150), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('phone', sa.String(length=20), nullable=True),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('role_id', sa.Uuid(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_verified', sa.Boolean(), nullable=False),
        sa.Column('is_superuser', sa.Boolean(), nullable=False),
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint('email IS NOT NULL OR phone IS NOT NULL', name='ck_users_email_or_phone'),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_phone'), 'users', ['phone'], unique=True)
    op.create_index(op.f('ix_users_role_id'), 'users', ['role_id'], unique=False)

    # --- auth_sessions ------------------------------------------------------
    op.create_table(
        'auth_sessions',
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('user_agent', sa.String(length=300), nullable=True),
        sa.Column('ip_address', sa.String(length=60), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_auth_sessions_user_id'), 'auth_sessions', ['user_id'], unique=False)
    op.create_index(op.f('ix_auth_sessions_token_hash'), 'auth_sessions', ['token_hash'], unique=True)
    op.create_index(op.f('ix_auth_sessions_expires_at'), 'auth_sessions', ['expires_at'], unique=False)

    # --- audit_logs ---------------------------------------------------------
    op.create_table(
        'audit_logs',
        sa.Column('user_id', sa.Uuid(), nullable=True),
        sa.Column('action', sa.String(length=100), nullable=False),
        sa.Column('entity_type', sa.String(length=60), nullable=True),
        sa.Column('entity_id', sa.String(length=64), nullable=True),
        sa.Column('ip_address', sa.String(length=60), nullable=True),
        sa.Column('user_agent', sa.String(length=300), nullable=True),
        sa.Column('details', sa.JSON(), nullable=True),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_audit_logs_user_id'), 'audit_logs', ['user_id'], unique=False)
    op.create_index(op.f('ix_audit_logs_action'), 'audit_logs', ['action'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_audit_logs_action'), table_name='audit_logs')
    op.drop_index(op.f('ix_audit_logs_user_id'), table_name='audit_logs')
    op.drop_table('audit_logs')

    op.drop_index(op.f('ix_auth_sessions_expires_at'), table_name='auth_sessions')
    op.drop_index(op.f('ix_auth_sessions_token_hash'), table_name='auth_sessions')
    op.drop_index(op.f('ix_auth_sessions_user_id'), table_name='auth_sessions')
    op.drop_table('auth_sessions')

    op.drop_index(op.f('ix_users_role_id'), table_name='users')
    op.drop_index(op.f('ix_users_phone'), table_name='users')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')

    op.drop_index(op.f('ix_roles_name'), table_name='roles')
    op.drop_table('roles')

    op.drop_column('products', 'options')
