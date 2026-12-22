"""
Bot de chamba – fase 2 (LinkedIn, GetOnBoard, convocatorias y Computrabajo)
Busca ofertas nuevas, las filtra con tus reglas y te avisa por Telegram.

Uso:
    py main.py               # búsqueda normal (envía a Telegram si hay token)
    py main.py --prueba      # no envía ni guarda nada: solo muestra el resultado
"""

from __future__ import annotations

import argparse
import os
import sys
import tomllib
from pathlib import Path

from db import BaseDatos
from filtros import Filtros, anotar
from fuentes import computrabajo, convocatorias, getonboard, linkedin
from fuentes.http import Cliente
from modelo import Oferta
from telegram import enviar, formatear

RAIZ = Path(__file__).parent


def cargar_env(ruta: Path) -> None:
    """Lee un archivo .env simple (CLAVE=valor) sin dependencias extra."""
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def recolectar(cliente: Cliente, cfg: dict) -> list[Oferta]:
    horas = cfg["general"]["horas"]
    todas: list[Oferta] = []
    fuentes = [
        ("LinkedIn", lambda: [o for b in cfg.get("linkedin", []) for o in linkedin.buscar(cliente, b, horas)]),
        ("GetOnBoard", lambda: getonboard.buscar(cliente, cfg["getonboard"], horas)),
        ("Convocatorias", lambda: convocatorias.buscar(cliente, cfg["convocatorias"])),
        ("Computrabajo", lambda: computrabajo.buscar(cliente, cfg["computrabajo"], cfg["general"].get("ciudad", ""))),
    ]
    for nombre, funcion in fuentes:
        try:
            encontradas = funcion()
            print(f"  {nombre}: {len(encontradas)} ofertas")
            todas.extend(encontradas)
        except Exception as error:  # una fuente caída no detiene a las demás
            print(f"  {nombre}: ERROR – {error}")
    # Sin "categorias" en la configuración se aceptan todas
    categorias = cfg["general"].get("categorias")
    return [o for o in todas if not categorias or o.categoria in categorias]


def quitar_duplicados(ofertas: list[Oferta]) -> list[Oferta]:
    vistas, unicas = set(), []
    for o in ofertas:
        if o.clave in vistas or o.huella in vistas:
            continue
        vistas.update({o.clave, o.huella})
        unicas.append(o)
    return unicas


def main() -> int:
    parser = argparse.ArgumentParser(description="Bot que busca chamba por ti")
    parser.add_argument("--prueba", action="store_true", help="no envía ni guarda nada")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    cargar_env(RAIZ / ".env")
    ruta_cfg = RAIZ / "config.toml"
    if not ruta_cfg.exists():  # sin configuración propia se usa la de ejemplo
        ruta_cfg = RAIZ / "config.example.toml"
    cfg = tomllib.loads(ruta_cfg.read_text(encoding="utf-8"))
    general = cfg["general"]
    filtros = Filtros(cfg["filtros"])
    db = BaseDatos(RAIZ / "data" / "ofertas.db")
    cliente = Cliente(pausa=general["pausa"])

    try:
        print("1) Recolectando…")
        ofertas = quitar_duplicados(recolectar(cliente, cfg))
        revisadas = len(ofertas)

        print("2) Filtrando por título y quitando las ya vistas…")
        candidatas = []
        for o in ofertas:
            if db.ya_vista(o):
                continue
            if not filtros.pasa_titulo(o):
                if not args.prueba:
                    db.guardar(o, "descartada", "titulo")
                continue
            candidatas.append(o)
        print(f"   {len(candidatas)} candidatas nuevas")

        print("3) Leyendo requisitos (LinkedIn y Computrabajo)…")
        lectores = {"linkedin": linkedin.completar_detalle, "computrabajo": computrabajo.completar_detalle}
        pendientes = [o for o in candidatas if o.fuente in lectores and not o.descripcion]
        for o in pendientes[: general["max_detalles"]]:
            lectores[o.fuente](cliente, o)

        finales = []
        for o in candidatas:
            if not filtros.pasa_requisitos(o):
                if not args.prueba:
                    db.guardar(o, "descartada", "requisitos")
                continue
            anotar(o)
            finales.append(o)

        # Primero las que tienen más cosas buenas y menos alertas
        finales.sort(key=lambda o: (len(o.alertas) - len(o.positivos), o.fuente))
        print(f"4) {len(finales)} ofertas para enviar")

        if not finales:
            print("   Nada nuevo hoy.")
            return 0

        mensajes = formatear(finales, revisadas, general["max_por_categoria"])
        token = None if args.prueba else os.environ.get("TELEGRAM_TOKEN")
        chat_id = os.environ.get("TELEGRAM_CHAT_ID")
        enviado = enviar(mensajes, token, chat_id)

        if not args.prueba:
            for o in finales:
                db.guardar(o, "enviada" if enviado else "mostrada")
        return 0
    finally:
        if not args.prueba:
            db.confirmar()
        db.cerrar()
        cliente.cerrar()


if __name__ == "__main__":
    raise SystemExit(main())
