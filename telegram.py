"""Arma el mensaje y lo envía por Telegram (o lo imprime si no hay token)."""

from __future__ import annotations

import html
from datetime import date

import httpx

from modelo import Oferta

LIMITE = 3900  # Telegram permite 4096 caracteres por mensaje

TITULOS = {"tech": "💻 <b>TECH</b>", "no_tech": "📋 <b>NO TECH</b>"}


def formatear(ofertas: list[Oferta], revisadas: int, max_por_categoria: int) -> list[str]:
    e = html.escape
    cabecera = (
        f"🤖 <b>Chambas nuevas – {date.today():%d/%m}</b>\n"
        f"{len(ofertas)} nuevas de {revisadas} revisadas"
    )
    bloques = [cabecera]

    for cat in ("tech", "no_tech"):
        grupo = [o for o in ofertas if o.categoria == cat]
        if not grupo:
            continue
        bloques.append(f"\n{TITULOS[cat]} ({len(grupo)})")
        for o in grupo[:max_por_categoria]:
            detalles = " · ".join(
                filter(None, [o.ubicacion[:40], o.modalidad, o.sueldo, o.fuente])
            )
            lineas = [f"\n• <b>{e(o.titulo)}</b>", f"  🏢 {e(o.empresa)}"]
            if detalles:
                lineas.append(f"  📍 {e(detalles)}")
            if o.positivos:
                lineas.append("  ✅ " + e(", ".join(o.positivos)))
            if o.alertas:
                lineas.append("  ⚠️ " + e(", ".join(o.alertas)))
            lineas.append(f"  🔗 {e(o.url)}")
            bloques.append("\n".join(lineas))
        if len(grupo) > max_por_categoria:
            bloques.append(f"\n… y {len(grupo) - max_por_categoria} más.")

    # Partir en mensajes que no pasen el límite de Telegram
    mensajes, actual = [], ""
    for b in bloques:
        if len(actual) + len(b) + 1 > LIMITE:
            mensajes.append(actual)
            actual = ""
        actual += b + "\n"
    if actual.strip():
        mensajes.append(actual)
    return mensajes


def enviar(mensajes: list[str], token: str | None, chat_id: str | None) -> bool:
    if not token or not chat_id:
        print("\n(Sin TELEGRAM_TOKEN / TELEGRAM_CHAT_ID: muestro el mensaje aquí)\n")
        for m in mensajes:
            print(m)
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    for m in mensajes:
        r = httpx.post(
            url,
            data={
                "chat_id": chat_id,
                "text": m,
                "parse_mode": "HTML",
                "disable_web_page_preview": "true",
            },
            timeout=30,
        )
        if r.status_code != 200:
            print(f"Error de Telegram ({r.status_code}): {r.text[:200]}")
            return False
    return True
