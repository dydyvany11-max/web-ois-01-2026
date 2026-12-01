"""Align the session table with the AuthSession model."""

from alembic import op

revision = "a165a5b35101"
down_revision = "7222c5e25ea9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.rename_table("session", "sessions")
    op.execute("ALTER INDEX session_user_id_idx RENAME TO sessions_user_id_idx")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT session_pkey TO sessions_pkey")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT session_token_hash_key TO sessions_token_hash_key")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT session_user_id_fkey TO sessions_user_id_fkey")


def downgrade() -> None:
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT sessions_user_id_fkey TO session_user_id_fkey")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT sessions_token_hash_key TO session_token_hash_key")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT sessions_pkey TO session_pkey")
    op.execute("ALTER INDEX sessions_user_id_idx RENAME TO session_user_id_idx")
    op.rename_table("sessions", "session")
