"""Estructura común para una oferta de trabajo, venga de donde venga."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


@dataclass
class Oferta:
    fuente: str          # "linkedin", "getonboard", "convocatorias"
    id: str              # id dentro de la fuente
    titulo: str
    empresa: str
    url: str
    categoria: str       # "tech" o "no_tech"
    ubicacion: str = ""
    fecha: str = ""
    sueldo: str = ""
    modalidad: str = ""  # "Remoto", "Presencial", etc.
    descripcion: str = ""
    alertas: list[str] = field(default_factory=list)    # cosas a tener en cuenta
    positivos: list[str] = field(default_factory=list)  # cosas buenas

    @property
    def clave(self) -> str:
        """Identificador único en la base de datos."""
        return f"{self.fuente}:{self.id}"

    @property
    def huella(self) -> str:
        """Para detectar el mismo aviso publicado varias veces (título + empresa)."""
        return normalizar(f"{self.titulo}|{self.empresa}")


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes y sin espacios repetidos."""
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto).strip().lower()
