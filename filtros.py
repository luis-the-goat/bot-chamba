"""Reglas para descartar ofertas y marcar alertas / cosas buenas."""

from __future__ import annotations

import re

from modelo import Oferta


def _compilar(patrones: list[str]) -> re.Pattern | None:
    return re.compile("|".join(f"(?:{p})" for p in patrones), re.I) if patrones else None


class Filtros:
    def __init__(self, cfg: dict):
        self.titulo = _compilar(cfg.get("excluir_titulo", []))
        self.titulo_tech = _compilar(cfg.get("excluir_titulo_tech", []))
        self.incluir_tech = _compilar(cfg.get("incluir_titulo_tech", []))
        self.lugares = _compilar(cfg.get("excluir_lugares", []))
        self.requisitos = _compilar(cfg.get("excluir_requisitos", []))
        self.ubicacion_no_tech = [u.lower() for u in cfg.get("ubicacion_no_tech", [])]

    # ---------- 1) Filtro rápido, solo con el título ----------
    def pasa_titulo(self, o: Oferta) -> bool:
        texto = f"{o.titulo} {o.empresa}"
        if self.titulo and self.titulo.search(texto):
            return False
        if self.lugares and o.categoria == "no_tech" and self.lugares.search(f"{texto} {o.ubicacion}"):
            return False
        if o.categoria == "tech":
            if self.titulo_tech and self.titulo_tech.search(texto):
                return False
            if self.incluir_tech and not self.incluir_tech.search(o.titulo):
                return False
        if o.categoria == "no_tech" and self.ubicacion_no_tech:
            if not any(u in o.ubicacion.lower() for u in self.ubicacion_no_tech):
                return False
        return True

    # ---------- 2) Filtro con la descripción (requisitos) ----------
    def pasa_requisitos(self, o: Oferta) -> bool:
        if self.requisitos and o.descripcion and self.requisitos.search(o.descripcion):
            return False
        return True


# Patrones para dar contexto en el mensaje (no descartan, solo informan)
_ALERTAS = [
    (re.compile(r"ingl[eé]s|english", re.I), "Menciona inglés"),
    (re.compile(r"bachiller|egresad[oa]|titulad", re.I), "Menciona bachiller/egresado"),
    (re.compile(r"rotativo", re.I), "Turnos rotativos"),
    (re.compile(r"carn[eé]t? de sanidad", re.I), "Carné de sanidad"),
    (re.compile(r"h[ií]brid", re.I), "Híbrido"),
    (re.compile(r"presencial", re.I), "Dice presencial"),
]
_POSITIVOS = [
    (re.compile(r"part[- ]?time|medio tiempo|tiempo parcial|media jornada", re.I), "Part time"),
    (re.compile(r"sin experiencia|con o sin experiencia|no se requiere experiencia", re.I), "Sin experiencia"),
    (re.compile(r"100\s?% remot|totalmente remot|fully remote", re.I), "100% remoto"),
    (re.compile(r"estudiante|[uú]ltimos ciclos", re.I), "Acepta estudiantes"),
    (re.compile(r"planilla", re.I), "Planilla"),
]
# Años de experiencia que PIDEN (no "empresa con 20 años de experiencia")
_ANIOS = re.compile(
    r"experiencia (?:laboral |profesional |comprobada |previa )?(?:m[ií]nima )?(?:de )?"
    r"(?:al menos |m[aá]s de |\+)?(\d{1,2})\+?\s*(?:a\s*\d+\s*)?años"
    r"|(\d{1,2})\+?\s*(?:a\s*\d+\s*)?años? (?:de )?experiencia "
    r"(?:en|como|desarrollando|laboral|profesional|comprobada|previa|m[ií]nima|similar)"
    r"|(\d{1,2})\+ years",
    re.I,
)
_SUELDO = re.compile(r"S/\.?\s?\d[\d,.]*(?:\s?(?:a|-)\s?S/\.?\s?\d[\d,.]*)?", re.I)


def anotar(o: Oferta) -> None:
    """Llena o.alertas, o.positivos y, si falta, o.sueldo."""
    texto = f"{o.titulo} {o.descripcion}"
    o.alertas = [msg for rx, msg in _ALERTAS if rx.search(texto)]
    o.positivos = [msg for rx, msg in _POSITIVOS if rx.search(texto)]

    m = _ANIOS.search(texto)
    anios = int(next(g for g in m.groups() if g)) if m else None
    if anios is not None and anios <= 15:
        if anios >= 3:
            o.alertas.append(f"Pide {anios}+ años")
        elif anios <= 1:
            o.positivos.append(f"{anios} año de experiencia" if anios else "Sin experiencia")

    if not o.sueldo:
        s = _SUELDO.search(texto)
        if s:
            o.sueldo = s.group(0)
