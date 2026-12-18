"""Feedback form: reply-to and a screenshot on queued email, and a log of submissions

"Report a problem or suggestion" (record 0012) sends one email to the team through the outbox.
The message may carry the reporter's own address (Reply-To) and one image; the image is removed
from the row once the email is sent. ``feedback_submissions`` keeps only when, from which
address and which account a report came, for the hourly limits; the worker purges it with the
login attempts.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-18 12:00:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("email_outbox", sa.Column("reply_to", sa.Text(), nullable=True))
    op.add_column("email_outbox", sa.Column("attachment", sa.LargeBinary(), nullable=True))
    op.add_column("email_outbox", sa.Column("attachment_name", sa.Text(), nullable=True))
    op.add_column("email_outbox", sa.Column("attachment_type", sa.Text(), nullable=True))

    op.create_table(
        "feedback_submissions",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), server_default=sa.func.now(),
                  nullable=False),
        sa.Column("ip", sa.Text(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL",
                                name=op.f("fk_feedback_submissions_user_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_feedback_submissions")),
    )
    op.create_index("ix_feedback_submissions_ip_at", "feedback_submissions", ["ip", "at"])
    op.create_index("ix_feedback_submissions_user_id_at", "feedback_submissions",
                    ["user_id", "at"])


def downgrade() -> None:
    op.drop_table("feedback_submissions")
    op.drop_column("email_outbox", "attachment_type")
    op.drop_column("email_outbox", "attachment_name")
    op.drop_column("email_outbox", "attachment")
    op.drop_column("email_outbox", "reply_to")
