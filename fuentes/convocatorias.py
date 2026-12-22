"""convocatoriasdetrabajo.com: listado por departamento (sector público y privado)."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from fuentes.http import Cliente
from modelo import Oferta

TECH = re.compile(
    r"sistemas|inform[aá]tic|programador|desarrollador|software|soporte t[eé]cnico|"
    r"\bti\b|datos|computaci",
    re.I,
)


def buscar(cliente: Cliente, cfg: dict) -> list[Oferta]:
    ofertas: list[Oferta] = []
    for url in cfg["urls"]:
        r = cliente.get(url)
        if r is None:
            continue
        ofertas.extend(_parsear(r.text))
    return ofertas


def _parsear(html: str) -> list[Oferta]:
    soup = BeautifulSoup(html, "html.parser")
    ofertas = []
    for h2 in soup.select("h2.convocatoria__title"):
        enlace = h2.find("a")
        if not enlace:
            continue
        url = enlace.get("href", "")
        m = re.search(r"-(\d+)\.html", url)
        if not m:
            continue
        card = h2.parent
        empresa = card.select_one(".convocatoria__logo h3")
        requisito = card.select_one(".convocatoria__info p span")
        datos = {
            _txt(i.select_one(".item__title")): _txt(i.select_one(".item__value"))
            for i in card.select(".convocatoria__info--grid .item")
        }
        titulo = _txt(enlace)
        sueldo = datos.get("Sueldo", "")
        ofertas.append(
            Oferta(
                fuente="convocatorias",
                id=m.group(1),
                titulo=titulo,
                empresa=(empresa.get("title") if empresa else "") or _txt(empresa),
                url=url,
                categoria="tech" if TECH.search(titulo) else "no_tech",
                ubicacion=datos.get("Departamento", ""),
                sueldo=sueldo if sueldo and sueldo != "S/. 0" else "",
                descripcion=_txt(requisito),
            )
        )
    return ofertas


def _txt(nodo) -> str:
    return " ".join(nodo.get_text(" ").split()) if nodo else ""
