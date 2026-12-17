"""Funciones de análisis reutilizables por la Data App."""
import pandas as pd

from . import config as cfg

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def agregar(df, freq):
    """Agrega por ciudad. freq: 'MS' (mensual) o 'YS' (anual). La lluvia se suma; las temperaturas se promedian."""
    g = df.groupby(["ciudad", pd.Grouper(key="fecha", freq=freq)], observed=True)
    out = g.agg(
        tmax=("tmax", "mean"), tmin=("tmin", "mean"), tmedia=("tmedia", "mean"),
        precip=("precip", lambda s: s.sum(min_count=1)),
        dias=("precip", "size"), dias_lluvia=("dia_lluvia", "sum"),
    ).reset_index()
    out["ciudad"] = out["ciudad"].astype(str)
    return out


def ventana_evento(ev, ultimo):
    ini = pd.Timestamp(ev["inicio"])
    fin = pd.Timestamp(ev["fin"]) if ev["fin"] else pd.Timestamp(ultimo)
    return ini, fin


def mensual_con_baseline(df):
    """Tabla mensual completa y marca de meses que pertenecen a algún evento."""
    m = agregar(df, "MS")
    m["mes"] = m["fecha"].dt.month
    m["anio"] = m["fecha"].dt.year
    m["completo"] = m["dias"] == m["fecha"].dt.days_in_month
    ultimo = df["fecha"].max()
    en_evento = pd.Series(False, index=m.index)
    for ev in cfg.EVENTOS:
        ini, fin = ventana_evento(ev, ultimo)
        en_evento |= (m["fecha"] >= ini.replace(day=1)) & (m["fecha"] <= fin)
    m["en_evento"] = en_evento
    return m


def climatologia_precip(mensual):
    base = mensual[(~mensual["en_evento"]) & (mensual["completo"])]
    return base.groupby(["ciudad", "mes"])["precip"].mean().rename("precip_normal").reset_index()


def resumen_eventos(df, mensual, clim):
    """Compara cada evento con lo esperado en años normales, por ciudad."""
    ultimo = df["fecha"].max()
    filas = []
    for ev in cfg.EVENTOS:
        ini, fin = ventana_evento(ev, ultimo)
        for ciudad in sorted(df["ciudad"].astype(str).unique()):
            m = mensual[(mensual["ciudad"] == ciudad) & (mensual["completo"]) &
                        (mensual["fecha"] >= ini.replace(day=1)) & (mensual["fecha"] <= fin)]
            if m.empty:
                continue
            m = m.merge(clim[clim["ciudad"] == ciudad][["mes", "precip_normal"]], on="mes", how="left")
            obs, esp = m["precip"].sum(), m["precip_normal"].sum()
            d = df[(df["ciudad"] == ciudad) & (df["fecha"] >= ini) & (df["fecha"] <= fin)]
            filas.append({
                "evento": ev["nombre"], "corto": ev["corto"], "ciudad": ciudad,
                "meses": len(m), "observada": obs, "esperada": esp,
                "veces": obs / esp if esp else float("nan"),
                "max_diario": d["precip"].max(),
                "anom_temp": d["tmedia_anom"].mean(),
            })
    return pd.DataFrame(filas)
