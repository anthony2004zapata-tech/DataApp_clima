"""Limpieza, validación, transformación y almacenamiento optimizado del dataset."""
import json

import numpy as np
import pandas as pd

from . import config as cfg

RENOMBRAR = {
    "time": "fecha",
    "temperature_2m_max": "tmax",
    "temperature_2m_min": "tmin",
    "precipitation_sum": "precip",
}


def cargar_raw():
    archivos = sorted(cfg.DIR_RAW.glob("*_raw.csv"))
    if not archivos:
        raise FileNotFoundError("No hay archivos crudos en data/raw/. Ejecute primero la ingesta.")
    return pd.concat([pd.read_csv(a) for a in archivos], ignore_index=True)


def limpiar(df):
    df = df.rename(columns=RENOMBRAR)
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
    for c in ("tmax", "tmin", "precip"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    n0 = len(df)
    df = df.dropna(subset=["fecha"]).drop_duplicates(subset=["ciudad", "fecha"], keep="last")
    df = df.sort_values(["ciudad", "fecha"]).reset_index(drop=True)
    return df, {"filas_crudas": int(n0), "duplicados_o_fechas_invalidas": int(n0 - len(df))}


def validar(df):
    """Aplica las reglas de calidad. Los valores inválidos se marcan como nulos y se cuentan."""
    r = {}
    # 1) Rangos plausibles
    for col, (lo, hi) in cfg.RANGOS.items():
        fuera = (df[col] < lo) | (df[col] > hi)
        r[f"{col}_fuera_de_rango"] = int(fuera.sum())
        df.loc[fuera, col] = np.nan
    # 2) Coherencia térmica
    incoh = df["tmin"] > df["tmax"]
    r["tmin_mayor_que_tmax"] = int(incoh.sum())
    df.loc[incoh, ["tmin", "tmax"]] = np.nan
    # 3) Calendario completo por ciudad
    faltantes = {}
    for ciudad, g in df.groupby("ciudad"):
        esperado = pd.date_range(g["fecha"].min(), g["fecha"].max(), freq="D")
        faltantes[ciudad] = int(len(esperado.difference(g["fecha"])))
    r["fechas_faltantes_por_ciudad"] = faltantes
    # 4) Nulos: se interpolan huecos cortos de temperatura (máx. 3 días); la lluvia no se inventa
    nulos_antes = df[["tmax", "tmin", "precip"]].isna().sum().to_dict()
    for c in ("tmax", "tmin"):
        df[c] = df.groupby("ciudad")[c].transform(lambda s: s.interpolate(limit=3))
    nulos_despues = df[["tmax", "tmin", "precip"]].isna().sum().to_dict()
    r["nulos_antes"] = {k: int(v) for k, v in nulos_antes.items()}
    r["nulos_despues"] = {k: int(v) for k, v in nulos_despues.items()}
    r["porcentaje_nulos_final"] = round(float(df[["tmax", "tmin", "precip"]].isna().mean().mean() * 100), 3)
    return df, r


def _etiquetar_eventos(df):
    ultimo = df["fecha"].max()
    df["evento"] = "Normal"
    for ev in cfg.EVENTOS:
        ini = pd.Timestamp(ev["inicio"])
        fin = pd.Timestamp(ev["fin"]) if ev["fin"] else ultimo
        df.loc[(df["fecha"] >= ini) & (df["fecha"] <= fin), "evento"] = ev["nombre"]
    return df


def transformar(df):
    df = _etiquetar_eventos(df)
    df["anio"] = df["fecha"].dt.year.astype("int16")
    df["mes"] = df["fecha"].dt.month.astype("int8")
    df["tmedia"] = (df["tmax"] + df["tmin"]) / 2
    df["amplitud"] = df["tmax"] - df["tmin"]
    df["dia_lluvia"] = df["precip"] >= cfg.UMBRAL_DIA_LLUVIA
    df["temporada_lluvias"] = df["mes"].isin([12, 1, 2, 3, 4])
    # Lluvia intensa: percentil 95 de los días con lluvia de cada ciudad
    p95 = (df[df["dia_lluvia"]].groupby("ciudad")["precip"].quantile(0.95))
    df["lluvia_intensa"] = df["precip"] >= df["ciudad"].map(p95)
    # Anomalías de temperatura frente a la climatología de los periodos normales
    base = df[df["evento"] == "Normal"]
    clim = base.groupby(["ciudad", "mes"])[["tmax", "tmin", "tmedia"]].mean().add_suffix("_clim")
    df = df.join(clim, on=["ciudad", "mes"])
    for c in ("tmax", "tmin", "tmedia"):
        df[f"{c}_anom"] = df[c] - df[f"{c}_clim"]
    df = df.drop(columns=["tmax_clim", "tmin_clim", "tmedia_clim"])
    return df


def optimizar(df):
    for c in ("tmax", "tmin", "precip", "tmedia", "amplitud", "tmax_anom", "tmin_anom", "tmedia_anom"):
        df[c] = df[c].astype("float32")
    for c in ("ciudad", "evento"):
        df[c] = df[c].astype("category")
    cols = ["fecha", "ciudad", "anio", "mes", "tmax", "tmin", "tmedia", "amplitud", "precip",
            "dia_lluvia", "lluvia_intensa", "temporada_lluvias", "evento",
            "tmax_anom", "tmin_anom", "tmedia_anom"]
    return df[cols]


def ejecutar():
    df, r_limpieza = limpiar(cargar_raw())
    df, r_valid = validar(df)
    df = optimizar(transformar(df))
    reporte = {
        **r_limpieza, **r_valid,
        "filas_finales": int(len(df)),
        "periodo": [str(df["fecha"].min().date()), str(df["fecha"].max().date())],
        "ciudades": sorted(df["ciudad"].astype(str).unique().tolist()),
    }
    cfg.DIR_PROC.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cfg.ARCHIVO_PARQUET, index=False)
    df.to_csv(cfg.ARCHIVO_CSV, index=False)
    cfg.ARCHIVO_REPORTE.write_text(json.dumps(reporte, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(reporte, indent=2, ensure_ascii=False))
    return df, reporte


if __name__ == "__main__":
    ejecutar()
