"""Configuración central del proyecto: ciudades, fuente de datos y eventos de El Niño."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_RAW = RAIZ / "data" / "raw"
DIR_PROC = RAIZ / "data" / "processed"
ARCHIVO_PARQUET = DIR_PROC / "clima_diario.parquet"
ARCHIVO_CSV = DIR_PROC / "clima_diario.csv"
ARCHIVO_REPORTE = DIR_PROC / "reporte_calidad.json"

# --- Fuente de datos (Open-Meteo, API histórica basada en reanálisis ERA5) ---
URL_API = "https://archive-api.open-meteo.com/v1/archive"
VARIABLES_DIARIAS = ["temperature_2m_max", "temperature_2m_min", "precipitation_sum"]
MODELO = "era5"          # ponga None para dejar que la API elija el modelo
ZONA_HORARIA = "America/Lima"
FECHA_INICIO = "1996-01-01"
RETRASO_DIAS = 6         # la API entrega datos con unos 5 días de rezago
BLOQUE_ANIOS = 5         # se pide por bloques para no exceder los límites de uso

# --- Ciudades de estudio ---
CIUDADES = {
    "Piura":    {"lat": -5.1945, "lon": -80.6328, "depto": "Piura",      "color": "#D9822B"},
    "Chiclayo": {"lat": -6.7714, "lon": -79.8409, "depto": "Lambayeque", "color": "#2B7BB9"},
    "Tumbes":   {"lat": -3.5669, "lon": -80.4515, "depto": "Tumbes",     "color": "#2A9D8F"},
}

# --- Eventos de El Niño (fechas referenciales; ajústelas con los comunicados del ENFEN) ---
# "fin": None significa que el evento sigue en curso (se usa el último dato disponible).
EVENTOS = [
    {"nombre": "El Niño 1997-1998", "corto": "1997-98", "inicio": "1997-04-01", "fin": "1998-07-31",
     "nota": "Evento de magnitud extraordinaria."},
    {"nombre": "Niño Costero 2017", "corto": "2017", "inicio": "2017-01-01", "fin": "2017-05-31",
     "nota": "Lluvias e inundaciones en la costa norte."},
    {"nombre": "Niño Costero 2023", "corto": "2023", "inicio": "2023-03-01", "fin": "2023-07-31",
     "nota": "Alerta de El Niño Costero declarada por el ENFEN."},
    {"nombre": "Niño Costero 2026", "corto": "2026", "inicio": "2026-02-01", "fin": None,
     "nota": "Evento en curso, con alerta vigente del ENFEN."},
]

NOTA_ALERTA = ("El ENFEN mantiene la Alerta de El Niño Costero y, en su comunicado del 30 de noviembre de 2026, "
               "ratificó una intensidad extraordinaria hasta febrero de 2027.")

# --- Reglas de validación (umbrales definidos por el equipo para la costa norte) ---
RANGOS = {"tmax": (10.0, 45.0), "tmin": (5.0, 35.0), "precip": (0.0, 500.0)}
UMBRAL_DIA_LLUVIA = 1.0  # mm
