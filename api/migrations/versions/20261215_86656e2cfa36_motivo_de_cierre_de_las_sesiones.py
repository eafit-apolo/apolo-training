"""Motivo de cierre de las sesiones (B-09).

Agrega `sesiones.motivo_cierre` y sus dos CHECK. Solo agrega: las sesiones que
ya estaban cerradas quedan con el motivo en NULL, y la API las trata como antes
de la B-09 (un refresh viejo después de 30 s cuenta como reuso). Se vencen solas
en 7 días.

Escrita a mano a partir de autogenerate: autogenerate no ve los CHECK.

Revision ID: 86656e2cfa36
Revises: dd3ec210722f
Create Date: 2026-12-15 16:31:45.690293+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "86656e2cfa36"
down_revision: str | Sequence[str] | None = "dd3ec210722f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Los valores de app/models/valores.py (MOTIVOS_CIERRE) el día de la migración:
# si la lista cambia, una migración nueva borra y vuelve a crear el CHECK.
MOTIVOS = ("rotacion", "logout", "cambio_clave", "baja", "reinicio_clave", "reuso")


def upgrade() -> None:
    op.add_column("sesiones", sa.Column("motivo_cierre", sa.Text(), nullable=True))
    lista = ", ".join(f"'{motivo}'" for motivo in MOTIVOS)
    op.create_check_constraint(
        op.f("ck_sesiones_motivo_cierre"), "sesiones", f"motivo_cierre IN ({lista})"
    )
    op.create_check_constraint(
        op.f("ck_sesiones_motivo_con_cierre"),
        "sesiones",
        "motivo_cierre IS NULL OR revocada_en IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_sesiones_motivo_con_cierre"), "sesiones", type_="check")
    op.drop_constraint(op.f("ck_sesiones_motivo_cierre"), "sesiones", type_="check")
    op.drop_column("sesiones", "motivo_cierre")
