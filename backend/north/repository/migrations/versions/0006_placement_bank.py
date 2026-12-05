"""placement bank: passages, items (versioned) and anonymous item counters (record 0011)

The YAML bank of record 0008/T21 moves to the database. Items are keyed on (id, version);
editing an approved item makes a new version and the old one is retired, never deleted.
``placement_item_stats`` keeps aggregate counters per item version only, never a row per
person. The rows come from the ``placement.seed`` job (data/placement/seed) and the admin.

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-22 23:30:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

STATUS = "status in ('draft', 'approved', 'retired')"
BAND = "band in ('A2', 'B1', 'B2', 'C1')"


def upgrade() -> None:
    op.create_table(
        "placement_passages",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("skill", sa.Text(), nullable=False),
        sa.Column("band", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("audio_file", sa.Text(), nullable=True),
        sa.Column("voice", sa.Text(), nullable=True),
        sa.Column("speed", sa.Numeric(3, 2), nullable=True),
        sa.Column("status", sa.Text(), server_default="draft", nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(STATUS, name=op.f("ck_placement_passages_status")),
        sa.CheckConstraint(BAND, name=op.f("ck_placement_passages_band")),
        sa.CheckConstraint("skill in ('reading', 'listening')",
                           name=op.f("ck_placement_passages_skill")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_placement_passages")),
    )
    op.create_table(
        "placement_items",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("skill", sa.Text(), nullable=False),
        sa.Column("band", sa.Text(), nullable=False),
        sa.Column("passage_id", sa.Text(), nullable=True),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("options", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("answer", sa.Integer(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("author", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default="draft", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(STATUS, name=op.f("ck_placement_items_status")),
        sa.CheckConstraint(BAND, name=op.f("ck_placement_items_band")),
        sa.CheckConstraint("skill in ('grammar', 'vocabulary', 'reading', 'listening')",
                           name=op.f("ck_placement_items_skill")),
        sa.CheckConstraint("answer between 0 and 3", name=op.f("ck_placement_items_answer")),
        sa.ForeignKeyConstraint(["passage_id"], ["placement_passages.id"],
                                name=op.f("fk_placement_items_passage_id_placement_passages")),
        sa.PrimaryKeyConstraint("id", "version", name=op.f("pk_placement_items")),
    )
    op.create_index(op.f("ix_placement_items_passage_id"), "placement_items", ["passage_id"])
    op.create_index("ix_placement_items_status_skill_band", "placement_items",
                    ["status", "skill", "band"])
    op.create_index("uq_placement_items_approved", "placement_items", ["id"], unique=True,
                    postgresql_where=sa.text("status = 'approved'"))
    op.create_index("uq_placement_items_draft", "placement_items", ["id"], unique=True,
                    postgresql_where=sa.text("status = 'draft'"))
    op.create_table(
        "placement_item_stats",
        sa.Column("item_id", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("served", sa.Integer(), server_default="0", nullable=False),
        sa.Column("answered", sa.Integer(), server_default="0", nullable=False),
        sa.Column("correct", sa.Integer(), server_default="0", nullable=False),
        sa.Column("skipped", sa.Integer(), server_default="0", nullable=False),
        sa.Column("pick_0", sa.Integer(), server_default="0", nullable=False),
        sa.Column("pick_1", sa.Integer(), server_default="0", nullable=False),
        sa.Column("pick_2", sa.Integer(), server_default="0", nullable=False),
        sa.Column("pick_3", sa.Integer(), server_default="0", nullable=False),
        sa.Column("answered_below_a2", sa.Integer(), server_default="0", nullable=False),
        sa.Column("correct_below_a2", sa.Integer(), server_default="0", nullable=False),
        sa.Column("answered_a2", sa.Integer(), server_default="0", nullable=False),
        sa.Column("correct_a2", sa.Integer(), server_default="0", nullable=False),
        sa.Column("answered_b1", sa.Integer(), server_default="0", nullable=False),
        sa.Column("correct_b1", sa.Integer(), server_default="0", nullable=False),
        sa.Column("answered_b2", sa.Integer(), server_default="0", nullable=False),
        sa.Column("correct_b2", sa.Integer(), server_default="0", nullable=False),
        sa.Column("answered_c1", sa.Integer(), server_default="0", nullable=False),
        sa.Column("correct_c1", sa.Integer(), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(["item_id", "version"],
                                ["placement_items.id", "placement_items.version"],
                                name=op.f("fk_placement_item_stats_item_id_placement_items")),
        sa.PrimaryKeyConstraint("item_id", "version", name=op.f("pk_placement_item_stats")),
    )


def downgrade() -> None:
    op.drop_table("placement_item_stats")
    op.drop_table("placement_items")
    op.drop_table("placement_passages")
