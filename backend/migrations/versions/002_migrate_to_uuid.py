"""Migrate from integer IDs to UUIDs

Revision ID: 002
Revises: 001
Create Date: 2026-03-16 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Migrate all tables from integer IDs to UUIDs.
    
    Strategy:
    1. Add new UUID columns with temporary names
    2. Generate UUIDs for existing rows
    3. Update foreign keys to reference the new UUID columns
    4. Drop old integer columns and constraints
    5. Rename UUID columns to 'id' and recreate constraints
    """
    
    # Enable UUID extension if not already enabled
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    
    # =========================================
    # 1. PROJECTS TABLE
    # =========================================
    # Add new UUID column
    op.add_column('projects', sa.Column('uuid_id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False))
    op.create_index('ix_projects_uuid_id', 'projects', ['uuid_id'])
    
    # =========================================
    # 2. SESSIONS TABLE
    # =========================================
    # Add new UUID columns
    op.add_column('sessions', sa.Column('uuid_id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False))
    op.add_column('sessions', sa.Column('uuid_project_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index('ix_sessions_uuid_id', 'sessions', ['uuid_id'])
    
    # Copy project_id relationships to UUID column
    op.execute("""
        UPDATE sessions s
        SET uuid_project_id = p.uuid_id
        FROM projects p
        WHERE s.project_id = p.id
    """)
    
    # Make uuid_project_id not nullable
    op.alter_column('sessions', 'uuid_project_id', nullable=False)
    
    # =========================================
    # 3. MESSAGES TABLE
    # =========================================
    op.add_column('messages', sa.Column('uuid_id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False))
    op.add_column('messages', sa.Column('uuid_session_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index('ix_messages_uuid_id', 'messages', ['uuid_id'])
    
    op.execute("""
        UPDATE messages m
        SET uuid_session_id = s.uuid_id
        FROM sessions s
        WHERE m.session_id = s.id
    """)
    
    op.alter_column('messages', 'uuid_session_id', nullable=False)
    
    # =========================================
    # 4. CODE_EXECUTIONS TABLE
    # =========================================
    op.add_column('code_executions', sa.Column('uuid_id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False))
    op.add_column('code_executions', sa.Column('uuid_message_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index('ix_code_executions_uuid_id', 'code_executions', ['uuid_id'])
    
    op.execute("""
        UPDATE code_executions ce
        SET uuid_message_id = m.uuid_id
        FROM messages m
        WHERE ce.message_id = m.id
    """)
    
    op.alter_column('code_executions', 'uuid_message_id', nullable=False)
    
    # =========================================
    # 5. UPLOADED_FILES TABLE
    # =========================================
    op.add_column('uploaded_files', sa.Column('uuid_id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False))
    op.add_column('uploaded_files', sa.Column('uuid_session_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index('ix_uploaded_files_uuid_id', 'uploaded_files', ['uuid_id'])
    
    op.execute("""
        UPDATE uploaded_files uf
        SET uuid_session_id = s.uuid_id
        FROM sessions s
        WHERE uf.session_id = s.id
    """)
    
    op.alter_column('uploaded_files', 'uuid_session_id', nullable=False)
    
    # =========================================
    # 6. ARTIFACTS TABLE
    # =========================================
    op.add_column('artifacts', sa.Column('uuid_id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False))
    op.add_column('artifacts', sa.Column('uuid_session_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column('artifacts', sa.Column('uuid_code_execution_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index('ix_artifacts_uuid_id', 'artifacts', ['uuid_id'])
    
    op.execute("""
        UPDATE artifacts a
        SET uuid_session_id = s.uuid_id
        FROM sessions s
        WHERE a.session_id = s.id
    """)
    
    op.execute("""
        UPDATE artifacts a
        SET uuid_code_execution_id = ce.uuid_id
        FROM code_executions ce
        WHERE a.code_execution_id = ce.id
    """)
    
    op.alter_column('artifacts', 'uuid_session_id', nullable=False)
    
    # =========================================
    # 7. VERSIONS TABLE
    # =========================================
    op.add_column('versions', sa.Column('uuid_id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False))
    op.add_column('versions', sa.Column('uuid_session_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index('ix_versions_uuid_id', 'versions', ['uuid_id'])
    
    op.execute("""
        UPDATE versions v
        SET uuid_session_id = s.uuid_id
        FROM sessions s
        WHERE v.session_id = s.id
    """)
    
    op.alter_column('versions', 'uuid_session_id', nullable=False)
    
    # =========================================
    # 8. SHARED_EXPERIMENTS TABLE
    # =========================================
    op.add_column('shared_experiments', sa.Column('uuid_id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False))
    op.add_column('shared_experiments', sa.Column('uuid_session_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index('ix_shared_experiments_uuid_id', 'shared_experiments', ['uuid_id'])
    
    op.execute("""
        UPDATE shared_experiments se
        SET uuid_session_id = s.uuid_id
        FROM sessions s
        WHERE se.session_id = s.id
    """)
    
    op.alter_column('shared_experiments', 'uuid_session_id', nullable=False)
    
    # =========================================
    # DROP OLD CONSTRAINTS AND COLUMNS
    # =========================================
    
    # Drop foreign key constraints (must be done before dropping columns)
    op.drop_constraint('shared_experiments_session_id_fkey', 'shared_experiments', type_='foreignkey')
    op.drop_constraint('versions_session_id_fkey', 'versions', type_='foreignkey')
    op.drop_constraint('artifacts_code_execution_id_fkey', 'artifacts', type_='foreignkey')
    op.drop_constraint('artifacts_session_id_fkey', 'artifacts', type_='foreignkey')
    op.drop_constraint('uploaded_files_session_id_fkey', 'uploaded_files', type_='foreignkey')
    op.drop_constraint('code_executions_message_id_fkey', 'code_executions', type_='foreignkey')
    op.drop_constraint('messages_session_id_fkey', 'messages', type_='foreignkey')
    op.drop_constraint('sessions_project_id_fkey', 'sessions', type_='foreignkey')
    
    # Drop old primary keys and indices
    op.drop_constraint('shared_experiments_pkey', 'shared_experiments', type_='primary')
    op.drop_index('ix_shared_experiments_id', 'shared_experiments')
    
    op.drop_constraint('versions_pkey', 'versions', type_='primary')
    op.drop_index('ix_versions_id', 'versions')
    
    op.drop_constraint('artifacts_pkey', 'artifacts', type_='primary')
    op.drop_index('ix_artifacts_id', 'artifacts')
    
    op.drop_constraint('code_executions_pkey', 'code_executions', type_='primary')
    op.drop_constraint('code_executions_message_id_key', 'code_executions', type_='unique')
    op.drop_index('ix_code_executions_id', 'code_executions')
    
    op.drop_constraint('uploaded_files_pkey', 'uploaded_files', type_='primary')
    op.drop_index('ix_uploaded_files_id', 'uploaded_files')
    
    op.drop_constraint('messages_pkey', 'messages', type_='primary')
    op.drop_index('ix_messages_id', 'messages')
    
    op.drop_constraint('sessions_pkey', 'sessions', type_='primary')
    op.drop_index('ix_sessions_id', 'sessions')
    
    op.drop_constraint('projects_pkey', 'projects', type_='primary')
    op.drop_index('ix_projects_id', 'projects')
    
    # Drop old integer ID columns
    op.drop_column('shared_experiments', 'id')
    op.drop_column('shared_experiments', 'session_id')
    
    op.drop_column('versions', 'id')
    op.drop_column('versions', 'session_id')
    
    op.drop_column('artifacts', 'id')
    op.drop_column('artifacts', 'session_id')
    op.drop_column('artifacts', 'code_execution_id')
    
    op.drop_column('uploaded_files', 'id')
    op.drop_column('uploaded_files', 'session_id')
    
    op.drop_column('code_executions', 'id')
    op.drop_column('code_executions', 'message_id')
    
    op.drop_column('messages', 'id')
    op.drop_column('messages', 'session_id')
    
    op.drop_column('sessions', 'id')
    op.drop_column('sessions', 'project_id')
    
    op.drop_column('projects', 'id')
    
    # =========================================
    # RENAME UUID COLUMNS TO ID
    # =========================================
    
    op.alter_column('projects', 'uuid_id', new_column_name='id')
    
    op.alter_column('sessions', 'uuid_id', new_column_name='id')
    op.alter_column('sessions', 'uuid_project_id', new_column_name='project_id')
    
    op.alter_column('messages', 'uuid_id', new_column_name='id')
    op.alter_column('messages', 'uuid_session_id', new_column_name='session_id')
    
    op.alter_column('code_executions', 'uuid_id', new_column_name='id')
    op.alter_column('code_executions', 'uuid_message_id', new_column_name='message_id')
    
    op.alter_column('uploaded_files', 'uuid_id', new_column_name='id')
    op.alter_column('uploaded_files', 'uuid_session_id', new_column_name='session_id')
    
    op.alter_column('artifacts', 'uuid_id', new_column_name='id')
    op.alter_column('artifacts', 'uuid_session_id', new_column_name='session_id')
    op.alter_column('artifacts', 'uuid_code_execution_id', new_column_name='code_execution_id')
    
    op.alter_column('versions', 'uuid_id', new_column_name='id')
    op.alter_column('versions', 'uuid_session_id', new_column_name='session_id')
    
    op.alter_column('shared_experiments', 'uuid_id', new_column_name='id')
    op.alter_column('shared_experiments', 'uuid_session_id', new_column_name='session_id')
    
    # =========================================
    # RECREATE PRIMARY KEYS AND CONSTRAINTS
    # =========================================
    
    # Recreate primary keys
    op.create_primary_key('projects_pkey', 'projects', ['id'])
    op.create_primary_key('sessions_pkey', 'sessions', ['id'])
    op.create_primary_key('messages_pkey', 'messages', ['id'])
    op.create_primary_key('code_executions_pkey', 'code_executions', ['id'])
    op.create_primary_key('uploaded_files_pkey', 'uploaded_files', ['id'])
    op.create_primary_key('artifacts_pkey', 'artifacts', ['id'])
    op.create_primary_key('versions_pkey', 'versions', ['id'])
    op.create_primary_key('shared_experiments_pkey', 'shared_experiments', ['id'])
    
    # Recreate foreign keys
    op.create_foreign_key('sessions_project_id_fkey', 'sessions', 'projects', ['project_id'], ['id'])
    op.create_foreign_key('messages_session_id_fkey', 'messages', 'sessions', ['session_id'], ['id'])
    op.create_foreign_key('code_executions_message_id_fkey', 'code_executions', 'messages', ['message_id'], ['id'])
    op.create_foreign_key('uploaded_files_session_id_fkey', 'uploaded_files', 'sessions', ['session_id'], ['id'])
    op.create_foreign_key('artifacts_session_id_fkey', 'artifacts', 'sessions', ['session_id'], ['id'])
    op.create_foreign_key('artifacts_code_execution_id_fkey', 'artifacts', 'code_executions', ['code_execution_id'], ['id'])
    op.create_foreign_key('versions_session_id_fkey', 'versions', 'sessions', ['session_id'], ['id'])
    op.create_foreign_key('shared_experiments_session_id_fkey', 'shared_experiments', 'sessions', ['session_id'], ['id'])
    
    # Recreate unique constraints
    op.create_unique_constraint('code_executions_message_id_key', 'code_executions', ['message_id'])
    
    # Drop old UUID indices (since we renamed columns)
    op.drop_index('ix_projects_uuid_id', 'projects')
    op.drop_index('ix_sessions_uuid_id', 'sessions')
    op.drop_index('ix_messages_uuid_id', 'messages')
    op.drop_index('ix_code_executions_uuid_id', 'code_executions')
    op.drop_index('ix_uploaded_files_uuid_id', 'uploaded_files')
    op.drop_index('ix_artifacts_uuid_id', 'artifacts')
    op.drop_index('ix_versions_uuid_id', 'versions')
    op.drop_index('ix_shared_experiments_uuid_id', 'shared_experiments')
    
    # Recreate indices with new names
    op.create_index('ix_projects_id', 'projects', ['id'])
    op.create_index('ix_sessions_id', 'sessions', ['id'])
    op.create_index('ix_messages_id', 'messages', ['id'])
    op.create_index('ix_code_executions_id', 'code_executions', ['id'])
    op.create_index('ix_uploaded_files_id', 'uploaded_files', ['id'])
    op.create_index('ix_artifacts_id', 'artifacts', ['id'])
    op.create_index('ix_versions_id', 'versions', ['id'])
    op.create_index('ix_shared_experiments_id', 'shared_experiments', ['id'])


def downgrade() -> None:
    """
    Downgrade is intentionally not implemented.
    Converting UUIDs back to integers would lose the UUID values,
    and there's no reliable way to restore the original integer IDs.
    
    If you need to downgrade, you should restore from a database backup
    taken before running this migration.
    """
    raise NotImplementedError(
        "Downgrade from UUIDs to integers is not supported. "
        "Please restore from a database backup if needed."
    )
