"""jobs.traceparent and email_outbox.traceparent: the trace that queued the work (record 0010)

Queued work keeps the W3C traceparent of the request or schedule that queued it, so the run
in the worker (a job, an email) continues the same trace in Tempo. It holds only trace and span
ids and the sampling flag, nothing about the user.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-06 12:00:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("jobs", sa.Column("traceparent", sa.Text(), nullable=True))
    op.add_column("email_outbox", sa.Column("traceparent", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("email_outbox", "traceparent")
    op.drop_column("jobs", "traceparent")
