"""rent_benchmarks, and the title source of Irish English courses

- ``rent_benchmarks`` as in UML §8 (FR-06, FR-33, record 0008/T7): one monthly rent per
  locality, source, period and bedroom count, with the source file it came from. Ireland loads
  CSO RIQ02 (job ``ie.rent``): localities of scheme ``ie_cso_riq02`` (the RIQ02 location label
  is the code) and, for the 26 counties, also the ``ie_county`` locality the campuses link to.
  A missing official cell has no row (BR-02).
- ``programs.academic.title_source`` = ``list_title`` for every language course: their title is
  the one printed on the ILEP or TrustEd list. Until now the API fell back to ``cip_title``, a
  US term. The loader writes it for new and reloaded courses from now on.

Revision ID: 0007
Revises: 0005 (re-chain onto 0006 if 0006_placement_bank is merged first)
Create Date: 2026-11-22 23:00:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rent_benchmarks",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("locality_id", sa.BigInteger(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("period", sa.Text(), nullable=False),
        sa.Column("bedrooms", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("source_file_id", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(["locality_id"], ["localities.id"],
                                name=op.f("fk_rent_benchmarks_locality_id_localities")),
        sa.ForeignKeyConstraint(["source_file_id"], ["source_files.id"],
                                name=op.f("fk_rent_benchmarks_source_file_id_source_files")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rent_benchmarks")),
        sa.UniqueConstraint("locality_id", "source", "period", "bedrooms",
                            name="uq_rent_benchmarks_locality_source_period_bedrooms"),
        sa.CheckConstraint("amount > 0", name=op.f("ck_rent_benchmarks_amount_positive")),
    )
    op.create_index(op.f("ix_rent_benchmarks_locality_id"), "rent_benchmarks", ["locality_id"])
    op.create_index(op.f("ix_rent_benchmarks_source"), "rent_benchmarks", ["source"])
    op.create_index(op.f("ix_rent_benchmarks_source_file_id"), "rent_benchmarks",
                    ["source_file_id"])
    op.execute("""update programs
                  set academic = academic || '{"title_source": "list_title"}'::jsonb
                  where kind = 'language_course'
                    and coalesce(academic->>'title_source', 'cip_title') = 'cip_title'""")


def downgrade() -> None:
    op.execute("""update programs set academic = academic - 'title_source'
                  where kind = 'language_course'
                    and academic->>'title_source' = 'list_title'""")
    op.drop_table("rent_benchmarks")
