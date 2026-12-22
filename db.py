"""Base de datos SQLite: recuerda qué ofertas ya se vieron para no repetirlas."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from modelo import Oferta

ESQUEMA = """
CREATE TABLE IF NOT EXISTS ofertas (
    clave       TEXT PRIMARY KEY,   -- fuente:id
    huella      TEXT,               -- titulo|empresa normalizado
    fuente      TEXT,
    categoria   TEXT,
    titulo      TEXT,
    empresa     TEXT,
    ubicacion   TEXT,
    sueldo      TEXT,
    url         TEXT,
    estado      TEXT,               -- enviada / descartada
    motivo      TEXT,
    visto_en    TEXT
);
CREATE INDEX IF NOT EXISTS idx_huella ON ofertas(huella);
"""


class BaseDatos:
    def __init__(self, ruta: Path):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(ruta)
        self.con.executescript(ESQUEMA)

    def ya_vista(self, o: Oferta) -> bool:
        fila = self.con.execute(
            "SELECT 1 FROM ofertas WHERE clave = ? OR huella = ? LIMIT 1", (o.clave, o.huella)
        ).fetchone()
        return fila is not None

    def guardar(self, o: Oferta, estado: str, motivo: str = "") -> None:
        self.con.execute(
            "INSERT OR IGNORE INTO ofertas VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                o.clave, o.huella, o.fuente, o.categoria, o.titulo, o.empresa,
                o.ubicacion, o.sueldo, o.url, estado, motivo,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )

    def confirmar(self) -> None:
        self.con.commit()

    def cerrar(self) -> None:
        self.con.commit()
        self.con.close()
