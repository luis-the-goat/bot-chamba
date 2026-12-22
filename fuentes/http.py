"""Cliente HTTP compartido, con pausas y reintentos para no saturar las páginas."""

from __future__ import annotations

import time

import httpx

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)


class Cliente:
    def __init__(self, pausa: float = 1.5):
        self.pausa = pausa
        self.http = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept-Language": "es-PE,es;q=0.9"},
            timeout=30,
            follow_redirects=True,
        )

    def get(self, url: str, params: dict | None = None, intentos: int = 3) -> httpx.Response | None:
        """GET con reintentos. Devuelve None si no se pudo."""
        for intento in range(intentos):
            time.sleep(self.pausa)
            try:
                r = self.http.get(url, params=params)
            except httpx.HTTPError:
                continue
            if r.status_code == 200:
                return r
            if r.status_code in (429, 500, 502, 503):
                time.sleep(self.pausa * (intento + 2) * 2)  # espera más y reintenta
                continue
            return None  # 403, 404, etc.: no insistir
        return None

    def cerrar(self) -> None:
        self.http.close()
