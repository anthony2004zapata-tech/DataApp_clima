"""Data App: clima de la costa norte del Perú (Piura, Chiclayo y Tumbes) y eventos de El Niño."""
import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import config as cfg
from src import analisis as an

st.set_page_config(page_title="Clima de la costa norte", page_icon="🌧️", layout="wide")

# ------------------------------------------------------------------ estilo
MAR, TEXTO, SUAVE = "#0B3C49", "#12313B", "#5B7680"
CALIDO, LLUVIA, BANDA = "#D9693A", "#2B7BB9", "#E8826B"
COLORES = {c: i["color"] for c, i in cfg.CIUDADES.items()}

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,500;8..60,700&family=DM+Sans:wght@400;500;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input {{ font-family: 'DM Sans', sans-serif; }}
h1, h2, h3, .serif {{ font-family: 'Source Serif 4', Georgia, serif !important; color: {TEXTO}; letter-spacing: -0.01em; }}
.block-container {{ padding-top: 3.6rem; padding-bottom: 3rem; max-width: 1280px; }}
#MainMenu, footer {{ visibility: hidden; }}

.hero {{ background: {MAR}; color: #F4F8F9; border-radius: 18px; padding: 34px 38px 30px 38px; margin-bottom: 18px; }}
.hero h1 {{ color: #F4F8F9 !important; font-size: 2.35rem; line-height: 1.12; margin: 0 0 10px 0; padding: 0; max-width: 780px; }}
.hero p {{ color: #BFD6DC; font-size: 1.02rem; margin: 0; max-width: 700px; line-height: 1.55; }}
.hero .fuente {{ color: #8FB2BB; font-size: .85rem; margin-top: 14px; }}

.alerta {{ border-left: 4px solid {BANDA}; background: #FBEDE8; color: #6B2E1E; padding: 10px 16px;
          border-radius: 0 10px 10px 0; font-size: .92rem; margin: 6px 0 18px 0; }}

.kpi {{ min-height: 128px; background: #FFFFFF; border: 1px solid #D5E3E7; border-radius: 14px; padding: 16px 18px; height: 100%; }}
.kpi-v {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 2rem; font-weight: 700; color: {MAR}; line-height: 1.1; }}
.kpi-l {{ font-weight: 700; color: {TEXTO}; font-size: .93rem; margin-top: 4px; }}
.kpi-d {{ color: {SUAVE}; font-size: .83rem; margin-top: 2px; }}

.hallazgo {{ background: #FFFFFF; border: 1px solid #D5E3E7; border-radius: 14px; padding: 14px 20px; margin: 16px 0 6px 0; }}
.hallazgo p {{ margin: 6px 0; color: {TEXTO}; font-size: .97rem; }}

.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid #CFE0E4; }}
.stTabs [data-baseweb="tab"] {{ height: 44px; padding: 0 16px; font-weight: 500; color: {SUAVE}; }}
.stTabs [aria-selected="true"] {{ color: {MAR}; font-weight: 700; }}
.stTabs [data-baseweb="tab-highlight"] {{ background-color: {BANDA}; height: 3px; }}

[data-testid="stSidebar"] {{ border-right: 1px solid #D5E3E7; }}
.marca {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 1.35rem; font-weight: 700; color: {MAR}; }}
.marca-sub {{ color: {SUAVE}; font-size: .85rem; margin-bottom: 8px; }}
.cap {{ color: {SUAVE}; font-size: .85rem; }}
</style>
""",
    unsafe_allow_html=True,
)


def num(x, d=0):
    """Formato en español: espacio para miles y coma decimal."""
    if pd.isna(x):
        return "—"
    s = f"{x:,.{d}f}"
    return s.replace(",", " ").replace(".", ",")


def con_signo(x, d=1):
    if pd.isna(x):
        return "—"
    x = 0.0 if abs(x) < 0.5 * 10 ** -d else x
    return f"{x:+.{d}f}".replace(".", ",") if x else f"{0:.{d}f}".replace(".", ",")


def fecha_es(ts):
    return f"{ts.day} {an.MESES[ts.month - 1]} {ts.year}"


def estilo(fig, h=420):
    fig.update_layout(
        height=h, margin=dict(l=8, r=8, t=28, b=8),
        font=dict(family="DM Sans, sans-serif", size=13, color=TEXTO),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=1.14, x=0, title=None),
        hovermode="x unified",
    )
    fig.update_xaxes(showgrid=False, linecolor="#B9CBD0")
    fig.update_yaxes(gridcolor="#DCE7EA", zeroline=False)
    return fig


def bandas(fig, desde, hasta, ultimo):
    """Sombrea los periodos de El Niño que caen dentro del rango visible."""
    for ev in cfg.EVENTOS:
        ini, fin = an.ventana_evento(ev, ultimo)
        if fin < desde or ini > hasta:
            continue
        a, b = max(ini, desde), min(fin, hasta)
        fig.add_vrect(x0=a, x1=b, fillcolor=BANDA, opacity=0.16, line_width=0, layer="below")
        fig.add_annotation(x=a + (b - a) / 2, y=1.0, yref="paper", text=ev["corto"], showarrow=False,
                           font=dict(size=11, color="#9C4A38"), yanchor="top")
    return fig


# ------------------------------------------------------------------ datos
@st.cache_data(show_spinner=False)
def cargar():
    df = pd.read_parquet(cfg.ARCHIVO_PARQUET)
    df["ciudad"] = df["ciudad"].astype(str)
    df["evento"] = df["evento"].astype(str)
    return df


@st.cache_data(show_spinner=False)
def preparar_base(_df, clave):
    m = an.mensual_con_baseline(_df)
    clim = an.climatologia_precip(m)
    res = an.resumen_eventos(_df, m, clim)
    return m, clim, res


if not cfg.ARCHIVO_PARQUET.exists():
    st.markdown('<div class="hero"><h1>Aún no hay datos para mostrar</h1>'
                "<p>La aplicación necesita el dataset procesado. Puede generarlo ahora: descarga las series diarias de "
                "Open-Meteo para Piura, Chiclayo y Tumbes y las limpia y valida. Tarda unos minutos.</p></div>",
                unsafe_allow_html=True)
    if st.button("Descargar y procesar datos", type="primary"):
        from src import ingesta, procesamiento
        with st.status("Descargando desde Open-Meteo…", expanded=True) as estado:
            barra = st.progress(0.0)
            ingesta.ejecutar(progreso=lambda p, m: barra.progress(p, text=m))
            estado.update(label="Limpiando, validando y transformando…")
            procesamiento.ejecutar()
            estado.update(label="Listo", state="complete")
        st.cache_data.clear()
        st.rerun()
    st.stop()

df = cargar()
ULTIMO = df["fecha"].max()
PRIMERO = df["fecha"].min()
mensual_all, clim_all, resumen_ev = preparar_base(df, str(ULTIMO))

# ------------------------------------------------------------------ barra lateral
with st.sidebar:
    st.markdown('<div class="marca">Clima Norte</div><div class="marca-sub">Piura, Chiclayo y Tumbes</div>',
                unsafe_allow_html=True)
    ciudades = st.multiselect("Ciudades", list(cfg.CIUDADES), default=list(cfg.CIUDADES))
    a_min, a_max = int(df["anio"].min()), int(df["anio"].max())
    anios = st.slider("Años", a_min, a_max, (a_min, a_max))
    marcar = st.toggle("Marcar eventos de El Niño", value=True)
    st.divider()
    st.caption("Los datos son estimaciones de reanálisis (ERA5) obtenidas con Open-Meteo y representan el promedio "
               "de una celda de unos 25 km, no una estación puntual. Úselos como apoyo exploratorio y consulte "
               "los avisos oficiales del SENAMHI y del ENFEN.")

if not ciudades:
    st.warning("Elija al menos una ciudad en la barra lateral para ver los datos.")
    st.stop()

dff = df[(df["ciudad"].isin(ciudades)) & (df["anio"].between(*anios))].copy()
if dff.empty:
    st.warning("No hay datos para el filtro elegido.")
    st.stop()
d_ini, d_fin = dff["fecha"].min(), dff["fecha"].max()

# ------------------------------------------------------------------ encabezado
st.markdown(
    f"""<div class="hero">
<h1>La lluvia y el calor de la costa norte, vistos en treinta años</h1>
<p>Temperatura y precipitación diarias de Piura, Chiclayo y Tumbes, con los eventos de El Niño marcados
para compararlos con los años normales.</p>
<div class="fuente">Datos del {fecha_es(PRIMERO)} al {fecha_es(ULTIMO)}. Fuente: Open-Meteo, reanálisis ERA5.</div>
</div>""",
    unsafe_allow_html=True,
)
st.markdown(f'<div class="alerta">{cfg.NOTA_ALERTA}</div>', unsafe_allow_html=True)

tab_res, tab_ser, tab_ciu, tab_est, tab_ev, tab_dat = st.tabs(
    ["Resumen", "Series de tiempo", "Comparar ciudades", "Estacionalidad", "Eventos de El Niño", "Datos y método"]
)

# ------------------------------------------------------------------ RESUMEN
with tab_res:
    anual = an.agregar(dff, "YS")
    anual["anio"] = anual["fecha"].dt.year
    completos = anual[anual["dias"] >= 360]
    lluvia_anual = completos.groupby("ciudad")["precip"].mean()
    dia_max = dff.loc[dff["precip"].idxmax()]
    dias_llu = completos.groupby("ciudad")["dias_lluvia"].mean().mean()

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f'<div class="kpi"><div class="kpi-v">{num(lluvia_anual.mean())} mm</div>'
                f'<div class="kpi-l">Lluvia en un año típico</div><div class="kpi-d">Promedio de los años completos</div></div>',
                unsafe_allow_html=True)
    c2.markdown(f'<div class="kpi"><div class="kpi-v">{num(dff["tmedia"].mean(), 1)} °C</div>'
                f'<div class="kpi-l">Temperatura media</div><div class="kpi-d">Máx. {num(dff["tmax"].mean(), 1)} °C, mín. {num(dff["tmin"].mean(), 1)} °C</div></div>',
                unsafe_allow_html=True)
    c3.markdown(f'<div class="kpi"><div class="kpi-v">{num(dia_max["precip"])} mm</div>'
                f'<div class="kpi-l">Día más lluvioso</div><div class="kpi-d">{dia_max["ciudad"]}, {fecha_es(dia_max["fecha"])}</div></div>',
                unsafe_allow_html=True)
    c4.markdown(f'<div class="kpi"><div class="kpi-v">{num(dias_llu)}</div>'
                f'<div class="kpi-l">Días con lluvia al año</div><div class="kpi-d">Días con 1 mm o más</div></div>',
                unsafe_allow_html=True)

    # Hallazgos automáticos
    top = completos.loc[completos["precip"].idxmax()] if not completos.empty else None
    pct_temp = dff.loc[dff["temporada_lluvias"], "precip"].sum() / dff["precip"].sum() * 100
    frases = []
    if top is not None:
        frases.append(f"El año más lluvioso fue <b>{int(top['anio'])}</b> en <b>{top['ciudad']}</b>, con <b>{num(top['precip'])} mm</b>.")
    if len(lluvia_anual) > 1:
        frases.append(f"<b>{lluvia_anual.idxmax()}</b> recibe más lluvia en un año típico ({num(lluvia_anual.max())} mm) "
                      f"y <b>{lluvia_anual.idxmin()}</b> menos ({num(lluvia_anual.min())} mm).")
    frases.append(f"El <b>{num(pct_temp)} %</b> de la lluvia cae entre diciembre y abril.")
    st.markdown('<div class="hallazgo">' + "".join(f"<p>{f}</p>" for f in frases) + "</div>", unsafe_allow_html=True)

    st.subheader("Lluvia mensual y eventos de El Niño")
    m = an.agregar(dff, "MS")
    fig = px.line(m, x="fecha", y="precip", color="ciudad", color_discrete_map=COLORES,
                  labels={"fecha": "", "precip": "Lluvia del mes (mm)", "ciudad": ""})
    fig.update_traces(line=dict(width=1.8))
    if marcar:
        bandas(fig, d_ini, d_fin, ULTIMO)
    st.plotly_chart(estilo(fig, 430), width="stretch")
    st.caption("Las franjas rojizas marcan los periodos de El Niño. Pase el cursor sobre la línea para ver cada mes.")

# ------------------------------------------------------------------ SERIES
with tab_ser:
    cA, cB = st.columns([2, 1])
    variables = {"Precipitación (mm)": "precip", "Temperatura máxima (°C)": "tmax",
                 "Temperatura mínima (°C)": "tmin", "Temperatura media (°C)": "tmedia"}
    etq = cA.selectbox("Variable", list(variables))
    agr = cB.radio("Agrupar por", ["Mes", "Año", "Día"], horizontal=True)
    var = variables[etq]
    freq = {"Mes": "MS", "Año": "YS", "Día": "D"}[agr]
    serie = dff[["fecha", "ciudad", var]].copy() if freq == "D" else an.agregar(dff, freq)[["fecha", "ciudad", var]]
    if freq == "YS" and var == "precip":
        fig = px.bar(serie, x="fecha", y=var, color="ciudad", barmode="group", color_discrete_map=COLORES,
                     labels={"fecha": "", var: etq, "ciudad": ""})
    else:
        fig = px.line(serie, x="fecha", y=var, color="ciudad", color_discrete_map=COLORES,
                      labels={"fecha": "", var: etq, "ciudad": ""})
        fig.update_traces(line=dict(width=1.4 if freq == "D" else 1.9))
    if marcar:
        bandas(fig, d_ini, d_fin, ULTIMO)
    st.plotly_chart(estilo(fig, 470), width="stretch")
    nota = "Los totales anuales y mensuales de lluvia suman los días disponibles; las temperaturas son promedios."
    if freq == "YS" and d_fin.year == ULTIMO.year:
        nota += f" El año {ULTIMO.year} está incompleto."
    st.caption(nota)

# ------------------------------------------------------------------ CIUDADES
with tab_ciu:
    resumen = []
    for c, g in dff.groupby("ciudad"):
        a = an.agregar(g, "YS")
        a = a[a["dias"] >= 360]
        mejor = a.loc[a["precip"].idxmax()] if not a.empty else None
        resumen.append({
            "Ciudad": c,
            "Lluvia anual (mm)": a["precip"].mean(),
            "Días con lluvia al año": a["dias_lluvia"].mean(),
            "Máx. diaria (mm)": g["precip"].max(),
            "Año más lluvioso": int(mejor["fecha"].year) if mejor is not None else None,
            "Temp. máx. media (°C)": g["tmax"].mean(),
            "Temp. mín. media (°C)": g["tmin"].mean(),
        })
    tabla = pd.DataFrame(resumen).sort_values("Lluvia anual (mm)", ascending=False)

    st.subheader("Ranking de ciudades")
    st.dataframe(
        tabla, hide_index=True, width="stretch",
        column_config={
            "Lluvia anual (mm)": st.column_config.ProgressColumn(
                "Lluvia anual (mm)", format="%.0f", min_value=0, max_value=float(tabla["Lluvia anual (mm)"].max() * 1.05 or 1)),
            "Días con lluvia al año": st.column_config.NumberColumn(format="%.0f"),
            "Máx. diaria (mm)": st.column_config.NumberColumn(format="%.0f"),
            "Año más lluvioso": st.column_config.NumberColumn(format="%d"),
            "Temp. máx. media (°C)": st.column_config.NumberColumn(format="%.1f"),
            "Temp. mín. media (°C)": st.column_config.NumberColumn(format="%.1f"),
        },
    )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Cómo se reparte la lluvia mensual")
        mm = an.agregar(dff, "MS")
        fig = px.box(mm, x="ciudad", y="precip", color="ciudad", color_discrete_map=COLORES,
                     labels={"ciudad": "", "precip": "Lluvia del mes (mm)"})
        fig.update_layout(showlegend=False)
        st.plotly_chart(estilo(fig, 380).update_layout(hovermode="closest"), width="stretch")
        st.caption("La caja cubre la mitad central de los meses; los puntos son meses excepcionalmente lluviosos.")
    with col2:
        st.subheader("Amplitud térmica diaria")
        fig = px.box(dff.dropna(subset=["amplitud"]), x="ciudad", y="amplitud", color="ciudad",
                     color_discrete_map=COLORES, labels={"ciudad": "", "amplitud": "Máx. menos mín. (°C)"})
        fig.update_layout(showlegend=False)
        st.plotly_chart(estilo(fig, 380).update_layout(hovermode="closest"), width="stretch")
        st.caption("Diferencia entre la temperatura máxima y la mínima de cada día.")

    st.subheader("Los diez días más lluviosos")
    top10 = dff.nlargest(10, "precip")[["fecha", "ciudad", "precip", "evento"]].copy()
    top10["fecha"] = top10["fecha"].dt.strftime("%d/%m/%Y")
    top10.columns = ["Fecha", "Ciudad", "Lluvia (mm)", "Periodo"]
    st.dataframe(top10, hide_index=True, width="stretch",
                 column_config={"Lluvia (mm)": st.column_config.NumberColumn(format="%.1f")})

# ------------------------------------------------------------------ ESTACIONALIDAD
with tab_est:
    st.subheader("Un año típico, mes a mes")
    clim = clim_all[clim_all["ciudad"].isin(ciudades)].copy()
    clim["Mes"] = clim["mes"].map(lambda i: an.MESES[i - 1])
    fig = px.line(clim, x="Mes", y="precip_normal", color="ciudad", color_discrete_map=COLORES, markers=True,
                  labels={"precip_normal": "Lluvia promedio (mm)", "ciudad": ""},
                  category_orders={"Mes": an.MESES})
    st.plotly_chart(estilo(fig, 360), width="stretch")
    st.caption("Promedio de los meses fuera de los periodos de El Niño.")

    st.subheader("Mapa de calor por mes y año")
    h1, h2 = st.columns([1, 1])
    ciudad_h = h1.selectbox("Ciudad", ciudades)
    medida = h2.radio("Medida", ["Lluvia (mm)", "Anomalía de temperatura (°C)"], horizontal=True)
    g = dff[dff["ciudad"] == ciudad_h]
    if medida.startswith("Lluvia"):
        mm = mensual_all[(mensual_all["ciudad"] == ciudad_h) & (mensual_all["anio"].between(*anios))].copy()
        mm.loc[~mm["completo"], "precip"] = float("nan")
        piv = mm.pivot(index="anio", columns="mes", values="precip")
        tope = float(piv.stack().quantile(0.97)) if piv.notna().any().any() else 1.0
        escala = [[0, "#F4F8F9"], [0.25, "#BBD9E8"], [0.6, "#2B7BB9"], [1, "#0B2F5B"]]
        zmin, zmax, titulo, fmt = 0, max(tope, 1.0), "mm", "%{z:.0f} mm"
    else:
        piv = g.groupby(["anio", "mes"])["tmedia_anom"].mean().unstack("mes")
        lim = float(max(abs(piv.stack().quantile(0.02)), abs(piv.stack().quantile(0.98)))) if piv.notna().any().any() else 1.0
        escala = "RdBu_r"
        zmin, zmax, titulo, fmt = -lim, lim, "°C", "%{z:+.1f} °C"
    piv = piv.reindex(columns=range(1, 13))
    fig = go.Figure(go.Heatmap(
        z=piv.values, x=an.MESES, y=piv.index.astype(str), colorscale=escala, zmin=zmin, zmax=zmax,
        colorbar=dict(title=titulo, thickness=12),
        hovertemplate="%{y}, %{x}: " + fmt + "<extra></extra>", xgap=1, ygap=1))
    fig.update_yaxes(autorange="reversed", type="category")
    fig.update_layout(height=max(380, 17 * len(piv) + 90), margin=dict(l=8, r=8, t=10, b=8),
                      font=dict(family="DM Sans, sans-serif", size=12, color=TEXTO),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, width="stretch")
    if medida.startswith("Lluvia"):
        st.caption(f"El color se satura desde {num(zmax)} mm para que los meses comunes se distingan; "
                   "el valor real aparece al pasar el cursor.")
    else:
        st.caption("Anomalía: diferencia entre la temperatura media del mes y el promedio de los periodos normales.")

# ------------------------------------------------------------------ EVENTOS
with tab_ev:
    st.markdown("Cada evento se compara con lo que llueve en esos mismos meses en los años normales. "
                "Esta sección usa todo el periodo disponible, sin el filtro de años.")
    nombres = {e["nombre"]: e for e in cfg.EVENTOS}
    e1, e2 = st.columns(2)
    sel_ev = e1.selectbox("Evento", list(nombres), index=0)
    sel_ci = e2.selectbox("Ciudad", ciudades, key="ciudad_evento")
    ev = nombres[sel_ev]
    ini, fin = an.ventana_evento(ev, ULTIMO)
    st.caption(ev["nota"] + (" Los meses incompletos no se comparan." if ev["fin"] is None else ""))

    fila = resumen_ev[(resumen_ev["evento"] == sel_ev) & (resumen_ev["ciudad"] == sel_ci)]
    if fila.empty:
        st.info("Este evento aún no tiene meses completos para comparar.")
    else:
        r = fila.iloc[0]
        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(f'<div class="kpi"><div class="kpi-v">{num(r["observada"])} mm</div><div class="kpi-l">Lluvia durante el evento</div>'
                    f'<div class="kpi-d">{int(r["meses"])} meses completos</div></div>', unsafe_allow_html=True)
        k2.markdown(f'<div class="kpi"><div class="kpi-v">{num(r["esperada"])} mm</div><div class="kpi-l">Lo esperado en años normales</div>'
                    f'<div class="kpi-d">Mismos meses del año</div></div>', unsafe_allow_html=True)
        k3.markdown(f'<div class="kpi"><div class="kpi-v">{num(r["veces"], 1)} veces</div><div class="kpi-l">Frente a lo normal</div>'
                    f'<div class="kpi-d">Observada dividida entre esperada</div></div>', unsafe_allow_html=True)
        k4.markdown(f'<div class="kpi"><div class="kpi-v">{num(r["max_diario"])} mm</div><div class="kpi-l">Día más lluvioso</div>'
                    f'<div class="kpi-d">Temperatura: {con_signo(r["anom_temp"])} °C frente a lo normal</div></div>', unsafe_allow_html=True)

        m = mensual_all[(mensual_all["ciudad"] == sel_ci) & (mensual_all["completo"]) &
                        (mensual_all["fecha"] >= ini.replace(day=1)) & (mensual_all["fecha"] <= fin)]
        m = m.merge(clim_all[clim_all["ciudad"] == sel_ci][["mes", "precip_normal"]], on="mes", how="left")
        m["etiqueta"] = m["fecha"].map(lambda t: f"{an.MESES[t.month - 1]} {t.year}")
        fig = go.Figure()
        fig.add_bar(x=m["etiqueta"], y=m["precip"], name="Durante el evento", marker_color=COLORES[sel_ci])
        fig.add_scatter(x=m["etiqueta"], y=m["precip_normal"], name="Promedio en años normales", mode="lines+markers",
                        line=dict(color=TEXTO, width=2, dash="dot"), marker=dict(size=6))
        fig.update_yaxes(title="Lluvia del mes (mm)")
        st.plotly_chart(estilo(fig, 400), width="stretch")

    st.subheader("Todos los eventos, lado a lado")
    comp = resumen_ev[resumen_ev["ciudad"].isin(ciudades)]
    if not comp.empty:
        fig = px.bar(comp, x="corto", y="veces", color="ciudad", barmode="group", color_discrete_map=COLORES,
                     labels={"corto": "", "veces": "Veces la lluvia normal", "ciudad": ""})
        fig.add_hline(y=1, line_dash="dot", line_color=SUAVE, annotation_text="Nivel normal", annotation_position="top left")
        st.plotly_chart(estilo(fig, 380).update_layout(hovermode="closest"), width="stretch")
        t = comp[["evento", "ciudad", "observada", "esperada", "veces", "max_diario", "anom_temp"]].copy()
        t.columns = ["Evento", "Ciudad", "Lluvia observada (mm)", "Lluvia esperada (mm)", "Veces lo normal",
                     "Máx. diaria (mm)", "Anomalía de temp. (°C)"]
        st.dataframe(t, hide_index=True, width="stretch", column_config={
            "Lluvia observada (mm)": st.column_config.NumberColumn(format="%.0f"),
            "Lluvia esperada (mm)": st.column_config.NumberColumn(format="%.0f"),
            "Veces lo normal": st.column_config.NumberColumn(format="%.1f"),
            "Máx. diaria (mm)": st.column_config.NumberColumn(format="%.0f"),
            "Anomalía de temp. (°C)": st.column_config.NumberColumn(format="%+.1f"),
        })

# ------------------------------------------------------------------ DATOS
with tab_dat:
    st.subheader("Datos filtrados")
    vista = dff.copy()
    vista["fecha"] = vista["fecha"].dt.date
    vista = vista[["fecha", "ciudad", "tmax", "tmin", "tmedia", "precip", "evento"]]
    vista.columns = ["Fecha", "Ciudad", "Temp. máx. (°C)", "Temp. mín. (°C)", "Temp. media (°C)", "Lluvia (mm)", "Periodo"]
    st.dataframe(vista, hide_index=True, width="stretch", height=320)
    st.download_button("Descargar CSV filtrado", dff.to_csv(index=False).encode("utf-8"),
                       file_name="clima_norte_filtrado.csv", mime="text/csv")

    st.subheader("Calidad de los datos")
    if cfg.ARCHIVO_REPORTE.exists():
        rep = json.loads(cfg.ARCHIVO_REPORTE.read_text(encoding="utf-8"))
        q1, q2, q3, q4 = st.columns(4)
        q1.metric("Registros finales", num(rep["filas_finales"]))
        q2.metric("Duplicados eliminados", num(rep["duplicados_o_fechas_invalidas"]))
        q3.metric("Fechas faltantes", num(sum(rep["fechas_faltantes_por_ciudad"].values())))
        q4.metric("Nulos finales", f'{num(rep["porcentaje_nulos_final"], 2)} %')
        with st.expander("Ver el reporte de validación completo"):
            st.json(rep)

    with st.expander("Método y limitaciones", expanded=False):
        st.markdown(
            """
**Fuente.** Open-Meteo, API histórica basada en el reanálisis ERA5 (Copernicus/ECMWF). Los datos se distribuyen con licencia CC BY 4.0.

**Proceso.** Se descargan las series diarias por ciudad y por bloques de años; se eliminan duplicados, se validan rangos y
coherencia (la mínima no puede superar a la máxima, la lluvia no puede ser negativa) y se interpolan solo huecos de temperatura de hasta tres días.
La lluvia faltante no se rellena.

**Indicadores.** *Día con lluvia*: 1 mm o más. *Temporada de lluvias*: diciembre a abril. *Anomalía*: diferencia frente al promedio
de los periodos fuera de El Niño. *Veces lo normal*: lluvia del evento dividida entre la lluvia esperada en esos mismos meses.

**Limitaciones.** Un reanálisis no es una estación meteorológica: suaviza los extremos locales y puede diferir de los registros del SENAMHI.
Las fechas de los eventos de El Niño son referenciales y pueden ajustarse en `src/config.py` con los comunicados del ENFEN.
            """
        )
