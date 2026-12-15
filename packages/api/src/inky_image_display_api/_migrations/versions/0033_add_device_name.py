"""Give devices an optional friendly name.

Revision ID: 0033
Revises: 0032
Create Date: 2026-12-16

Until now a frame was known only by ``device_id`` (from the controller's
config) and an optional, non-unique ``room``. Operators and agents talk about
"frame 3" or "the hallway frame", so ``devices.name`` holds a name set from the
UI. It is nullable — existing rows keep showing their ``device_id`` — and
unique, so a name always identifies exactly one frame.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0033"
down_revision = "0032"
branch_labels = None
depends_on = None

_INDEX = "ix_devices_name"


def upgrade() -> None:
    """Add the nullable ``name`` column and its unique index (idempotent)."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "devices" not in inspector.get_table_names():
        return
    if "name" not in {c["name"] for c in inspector.get_columns("devices")}:
        with op.batch_alter_table("devices") as batch:
            batch.add_column(sa.Column("name", sa.String(), nullable=True))
    if _INDEX not in {i["name"] for i in sa.inspect(bind).get_indexes("devices")}:
        op.create_index(_INDEX, "devices", ["name"], unique=True)


def downgrade() -> None:
    """One-way migration."""
    return
