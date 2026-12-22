"""LinkedIn: usa la búsqueda pública (sin iniciar sesión)."""

from __future__ import annotations

from bs4 import BeautifulSoup

from fuentes.http import Cliente
from modelo import Oferta

BUSQUEDA = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
DETALLE = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{id}"


def buscar(cliente: Cliente, busqueda: dict, horas: int) -> list[Oferta]:
    ofertas: list[Oferta] = []
    for kw in busqueda["keywords"]:
        params = {
            "keywords": kw,
            "location": busqueda["ubicacion"],
            "f_TPR": f"r{horas * 3600}",
            "start": 0,
        }
        if busqueda.get("geo_id"):
            params["geoId"] = busqueda["geo_id"]
        if busqueda.get("remoto"):
            params["f_WT"] = "2"  # 2 = remoto

        r = cliente.get(BUSQUEDA, params=params)
        if r is None:
            continue
        ofertas.extend(_parsear_lista(r.text, busqueda["categoria"], busqueda.get("remoto", False)))
    return ofertas


def _parsear_lista(html: str, categoria: str, remoto: bool) -> list[Oferta]:
    soup = BeautifulSoup(html, "html.parser")
    ofertas = []
    for card in soup.select("[data-entity-urn]"):
        urn = card.get("data-entity-urn", "")
        if "jobPosting" not in urn:
            continue
        job_id = urn.rsplit(":", 1)[-1]
        titulo = card.select_one(".base-search-card__title")
        empresa = card.select_one(".base-search-card__subtitle")
        ubicacion = card.select_one(".job-search-card__location")
        fecha = card.select_one("time")
        ofertas.append(
            Oferta(
                fuente="linkedin",
                id=job_id,
                titulo=_texto(titulo),
                empresa=_texto(empresa),
                ubicacion=_texto(ubicacion),
                fecha=fecha.get("datetime", "") if fecha else "",
                url=f"https://www.linkedin.com/jobs/view/{job_id}",
                categoria=categoria,
                modalidad="Remoto" if remoto else "",
            )
        )
    return ofertas


def completar_detalle(cliente: Cliente, oferta: Oferta) -> None:
    """Entra al aviso y guarda la descripción y los criterios (nivel, jornada)."""
    r = cliente.get(DETALLE.format(id=oferta.id))
    if r is None:
        return
    soup = BeautifulSoup(r.text, "html.parser")
    desc = soup.select_one(".show-more-less-html__markup")
    criterios = [_texto(c) for c in soup.select(".description__job-criteria-text")]
    oferta.descripcion = " ".join(filter(None, [_texto(desc), " / ".join(criterios)]))


def _texto(nodo) -> str:
    return " ".join(nodo.get_text(" ").split()) if nodo else ""
