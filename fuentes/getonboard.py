"""GetOnBoard: API pública de empleos tech en LATAM."""

from __future__ import annotations

import time

from bs4 import BeautifulSoup

from fuentes.http import Cliente
from modelo import Oferta

API = "https://www.getonbrd.com/api/v0/search/jobs"


def buscar(cliente: Cliente, cfg: dict, horas: int) -> list[Oferta]:
    limite = time.time() - horas * 3600
    paises = {p.lower() for p in cfg.get("paises", [])}
    ofertas: list[Oferta] = []

    for kw in cfg["keywords"]:
        r = cliente.get(API, params={"query": kw, "per_page": 50, "expand": '["company"]'})
        if r is None:
            continue
        for item in r.json().get("data", []):
            a = item["attributes"]
            if (a.get("published_at") or 0) < limite:
                continue

            seniority = int((a.get("seniority") or {}).get("data", {}).get("id") or 0)
            if seniority > cfg.get("seniority_maxima", 2):
                continue

            modalidad = a.get("remote_modality") or ""
            paises_oferta = {c.lower() for c in a.get("countries") or []}
            if modalidad == "fully_remote":
                pass
            elif modalidad == "remote_local" and paises & paises_oferta:
                pass
            else:
                continue  # presencial, híbrido o remoto solo para otro país

            empresa = (
                (a.get("company") or {}).get("data", {}).get("attributes", {}).get("name", "")
            )
            sueldo = ""
            if a.get("min_salary") or a.get("max_salary"):
                sueldo = f"US${a.get('min_salary') or '?'}-{a.get('max_salary') or '?'}"

            html = " ".join(
                a.get(k) or "" for k in ("description", "functions", "desirable", "benefits")
            )
            ofertas.append(
                Oferta(
                    fuente="getonboard",
                    id=item["id"],
                    titulo=a.get("title", ""),
                    empresa=empresa,
                    url=(item.get("links") or {}).get("public_url")
                    or f"https://www.getonbrd.com/jobs/{item['id']}",
                    categoria="tech",
                    ubicacion=", ".join(a.get("countries") or []),
                    fecha=time.strftime("%Y-%m-%d", time.localtime(a["published_at"])),
                    sueldo=sueldo,
                    modalidad="Remoto",
                    descripcion=BeautifulSoup(html, "html.parser").get_text(" "),
                )
            )
    return ofertas
