# 🤖 Bot de chamba

Automatización en Python que **revisa varias bolsas de trabajo todos los días**, descarta las ofertas que no encajan con mis reglas y me manda por **Telegram** solo lo nuevo, con alertas y puntos a favor de cada aviso.

Lo construí para dejar de revisar portales a mano: cada mañana corre solo con el Programador de tareas de Windows.

```
⏰ cada día → 1. Recolecta (LinkedIn, Computrabajo, GetOnBoard, convocatoriasdetrabajo.com)
            → 2. Quita duplicados y las que ya vi (SQLite)
            → 3. Filtra por título (senior, otras tecnologías…)
            → 4. Entra a cada aviso, lee los requisitos y descarta (años de experiencia, tecnologías…)
            → 5. Marca ✅ cosas buenas y ⚠️ alertas
            → 6. Envía el resumen por Telegram
```

## Qué demuestra este proyecto

- **Web scraping responsable** con `httpx` + `BeautifulSoup`: reintentos, pausas entre peticiones y una sola pasada diaria.
- **Consumo de APIs públicas** (LinkedIn guest jobs, GetOnBoard).
- **Reglas configurables sin tocar código** (`config.example.toml` → `config.toml`): palabras a buscar, descartes por título y por requisitos, alertas.
- **Persistencia con SQLite** para no repetir ofertas ya vistas.
- **Notificaciones por Telegram Bot API**, con mensajes partidos según el límite de longitud.
- **Ejecución desatendida** en Windows (`ejecutar.bat` + Programador de tareas) con registro en un log.
- **Secretos fuera del código**: el token vive en `.env`, que nunca se sube al repositorio.

## Stack

Python 3.12 · httpx · BeautifulSoup4 · SQLite · tomllib · Telegram Bot API

## Estructura

| Archivo | Qué hace |
|---|---|
| `config.example.toml` | **Las reglas** de ejemplo: qué buscar y qué descartar. Se copia como `config.toml` y se edita ahí, no en el código |
| `main.py` | Orquesta todo el proceso (`--prueba` para ver el resultado sin enviar ni guardar) |
| `fuentes/linkedin.py` | Búsqueda pública de LinkedIn + lectura de requisitos |
| `fuentes/computrabajo.py` | Listado y detalle de avisos de Computrabajo |
| `fuentes/getonboard.py` | API pública de GetOnBoard (tech remoto LATAM) |
| `fuentes/convocatorias.py` | convocatoriasdetrabajo.com (sector público) |
| `fuentes/http.py` | Cliente HTTP común con reintentos y pausas |
| `filtros.py` | Reglas de descarte, alertas ⚠️ y cosas buenas ✅ |
| `modelo.py` | Modelo de datos de una oferta |
| `db.py` | SQLite: recuerda lo que ya se vio (`data/ofertas.db`) |
| `telegram.py` | Arma y envía el mensaje |

## Instalación (Windows)

```bash
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy config.example.toml config.toml
```

## Configurar Telegram (5 minutos)

1. En Telegram busca **@BotFather** → escribe `/newbot` → ponle un nombre y un usuario que termine en `bot`.
2. BotFather te da un **token** (algo como `123456:ABC-xyz…`). **No lo compartas con nadie.**
3. Copia `.env.example` como `.env` y pega el token en `TELEGRAM_TOKEN=`.
4. Abre tu bot nuevo en Telegram y mándale "hola".
5. Ejecuta `.venv\Scripts\python obtener_chat_id.py` y copia el `TELEGRAM_CHAT_ID` en `.env`.

## Uso

```bash
# Ver el resultado sin enviar ni guardar nada
.venv\Scripts\python main.py --prueba

# Búsqueda real: envía a Telegram y guarda lo visto
.venv\Scripts\python main.py
```

## Ejecutarlo todos los días

1. Abre **Programador de tareas** → *Crear tarea básica*.
2. Desencadenador: **Diariamente** (por ejemplo 7:00 a. m.).
3. Acción: *Iniciar un programa* → `ejecutar.bat` de esta carpeta.

El registro de cada corrida queda en `data\ultimo_log.txt`.

## Próximas mejoras

- Bumeran e Indeed (necesitan navegador real, con Playwright).
- IA que compara cada oferta con el CV y da un % de encaje; botones 👍/👎 en Telegram.
- Dashboard semanal del mercado: tecnologías más pedidas, sueldos, % remoto.

> Proyecto de uso personal. Revisa cada página una sola vez al día y con pausas entre peticiones, para no cargar los sitios.
