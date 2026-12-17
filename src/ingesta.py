"""Ingesta: descarga las series diarias de Open-Meteo por ciudad y por bloques de años."""
import time
from datetime import date, datetime, timedelta

import pandas as pd
import requests

from . import config as cfg


def _consultar(nombre, info, inicio, fin, intentos=4):
    params = {
        "latitude": info["lat"], "longitude": info["lon"],
        "start_date": inicio, "end_date": fin,
        "daily": ",".join(cfg.VARIABLES_DIARIAS),
        "timezone": cfg.ZONA_HORARIA,
    }
    if cfg.MODELO:
        params["models"] = cfg.MODELO
    ultimo_error = None
    for i in range(intentos):
        try:
            r = requests.get(cfg.URL_API, params=params, timeout=60)
            if r.status_code == 429:           # límite de uso: esperar y reintentar
                time.sleep(5 * 2 ** i)
                continue
            r.raise_for_status()
            return pd.DataFrame(r.json()["daily"])
        except (requests.RequestException, KeyError) as e:
            ultimo_error = e
            time.sleep(2 ** i)
    raise RuntimeError(f"No se pudo descargar {nombre} ({inicio} a {fin}): {ultimo_error}")


def _bloques(inicio, fin, anios):
    ini = date.fromisoformat(inicio)
    fin = date.fromisoformat(fin)
    while ini <= fin:
        sig = date(min(ini.year + anios - 1, fin.year), 12, 31)
        yield ini.isoformat(), min(sig, fin).isoformat()
        ini = sig + timedelta(days=1)


def ejecutar(progreso=None):
    """Descarga todas las ciudades y guarda un CSV crudo por ciudad en data/raw/."""
    cfg.DIR_RAW.mkdir(parents=True, exist_ok=True)
    fin = (date.today() - timedelta(days=cfg.RETRASO_DIAS)).isoformat()
    bloques = list(_bloques(cfg.FECHA_INICIO, fin, cfg.BLOQUE_ANIOS))
    total = len(cfg.CIUDADES) * len(bloques)
    hecho = 0
    archivos = []
    for nombre, info in cfg.CIUDADES.items():
        partes = []
        for ini, fn in bloques:
            partes.append(_consultar(nombre, info, ini, fn))
            hecho += 1
            msg = f"{nombre}: {ini} a {fn}"
            print(f"[{hecho}/{total}] {msg}")
            if progreso:
                progreso(hecho / total, msg)
            time.sleep(0.5)
        df = pd.concat(partes, ignore_index=True)
        df["ciudad"] = nombre
        df["fecha_extraccion"] = datetime.now().isoformat(timespec="seconds")
        ruta = cfg.DIR_RAW / f"{nombre.lower()}_raw.csv"
        df.to_csv(ruta, index=False)
        archivos.append(ruta)
    return archivos


if __name__ == "__main__":
    ejecutar()
