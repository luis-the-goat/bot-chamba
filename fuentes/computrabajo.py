"""Computrabajo Perú: listados públicos (sin cuenta) y detalle de cada aviso."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from fuentes.http import Cliente
from modelo import Oferta

BASE = "https://pe.computrabajo.com"

# Para decidir si un aviso es "tech" (el resto va a "no_tech")
TECH = re.compile(
    r"desarroll|developer|programad|software|python|django|react|front|back|full ?stack|"
    r"laravel|php|node|javascript|typescript|flutter|automatizaci|sistemas|inform[aá]tic|"
    r"\bti\b|\bweb\b|cloud|\baws\b|datos|data|"
    r"inteligencia artificial|\bia\b|automation|\bsql\b|\brpa\b|\bn8n\b|power (?:automate|bi)|"
    r"\bbi\b|business intelligence|inteligencia de negocios|chatbot",
    re.I,
)


def buscar(cliente: Cliente, cfg: dict, ciudad: str = "") -> list[Oferta]:
    dias = cfg.get("dias", 2)
    urls: list[str] = []
    if ciudad:
        # 1) Listado general de la ciudad (varias páginas)
        for p in range(1, cfg.get("paginas_ciudad", 3) + 1):
            urls.append(f"{BASE}/empleos-en-{_slug(ciudad)}?pubdate={dias}&p={p}")
        # 2) Palabras no tech, solo en la ciudad
        for kw in cfg.get("keywords_no_tech", []):
            urls.append(f"{BASE}/trabajo-de-{_slug(kw)}-en-{_slug(ciudad)}?pubdate={dias}")
    # 3) Palabras tech en todo el Perú (luego se queda solo lo remoto o de la ciudad)
    for kw in cfg.get("keywords_tech", []):
        urls.append(f"{BASE}/trabajo-de-{_slug(kw)}?pubdate={dias}")

    ofertas: dict[str, Oferta] = {}
    for url in urls:
        r = cliente.get(url)
        if r is None:
            continue
        for o in _parsear(r.text):
            ofertas.setdefault(o.id, o)
    return [o for o in ofertas.values() if _sirve_lugar(o, ciudad)]


def _sirve_lugar(o: Oferta, ciudad: str) -> bool:
    """La ciudad configurada siempre; fuera de ella solo si es 100% remoto."""
    return bool(ciudad and ciudad.lower() in o.ubicacion.lower()) or o.modalidad == "Remoto"


def _parsear(html: str) -> list[Oferta]:
    soup = BeautifulSoup(html, "html.parser")
    ofertas = []
    for art in soup.select("article.box_offer"):
        enlace = art.select_one("a.js-o-link")
        oid = art.get("data-id") or ""
        if not enlace or not oid:
            continue
        empresa = art.select_one("a[offer-grid-article-company-url]") or art.select_one("p.dFlex")
        lugar = art.select_one("p.fs16:not(.dFlex) span")
        texto = _txt(art)
        sueldo = re.search(r"S/\.?\s?[\d.,]+(?:\s*\([^)]*\))?", texto)
        if re.search(r"presencial y remoto", texto, re.I):
            modalidad = "Híbrido"
        elif re.search(r"\bremoto\b", texto, re.I):
            modalidad = "Remoto"
        else:
            modalidad = ""
        titulo = _txt(enlace)
        ofertas.append(
            Oferta(
                fuente="computrabajo",
                id=oid,
                titulo=titulo,
                empresa=_txt(empresa).replace("Empresa verificada", "").strip(),
                url=BASE + enlace.get("href", "").split("#")[0],
                categoria="tech" if TECH.search(titulo) else "no_tech",
                ubicacion=_txt(lugar),
                sueldo=sueldo.group(0) if sueldo else "",
                modalidad=modalidad,
            )
        )
    return ofertas


def completar_detalle(cliente: Cliente, o: Oferta) -> None:
    """Entra al aviso para leer requisitos, jornada y modalidad."""
    r = cliente.get(o.url)
    if r is None:
        return
    soup = BeautifulSoup(r.text, "html.parser")
    etiquetas = [_txt(t) for t in soup.select("span.tag.base")]
    requisitos = [_txt(li) for li in soup.select("li.mb10")]
    descripcion = " ".join(_txt(p) for p in soup.select("p.mbB"))
    for t in etiquetas:
        if "S/" in t and not o.sueldo:
            o.sueldo = t
        if re.search(r"remoto", t, re.I):
            o.modalidad = "Híbrido" if re.search(r"presencial", t, re.I) else "Remoto"
        elif t.lower() == "presencial":
            o.modalidad = "Presencial"
    extra = [t for t in etiquetas if re.search(r"tiempo|horas|contrato|indefinido|temporal", t, re.I)]
    o.descripcion = " ".join([descripcion, *requisitos, *extra]).strip()


def _slug(kw: str) -> str:
    return re.sub(r"\s+", "-", kw.strip().lower())


def _txt(nodo) -> str:
    return " ".join(nodo.get_text(" ").split()) if nodo else ""
