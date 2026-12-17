# Data App: clima de la costa norte (Piura, Chiclayo y Tumbes)

Pipeline de datos en Python y Data App en Streamlit para explorar 30 años (1996-2026) de temperatura y lluvia diaria,
con los eventos de El Niño marcados. Fuente: [Open-Meteo](https://open-meteo.com/) (reanálisis ERA5, licencia CC BY 4.0).

## Estructura
```
app.py                  Data App (Streamlit)
src/config.py           Ciudades, fuente de datos, eventos de El Niño y reglas de validación
src/ingesta.py          Descarga desde Open-Meteo por ciudad y por bloques de años -> data/raw/
src/procesamiento.py    Limpieza, validación, transformación y guardado -> data/processed/
src/analisis.py         Funciones de agregación y comparación de eventos
.streamlit/config.toml  Tema visual
requirements.txt        Dependencias con versiones fijas
```

## Cómo ejecutarlo en local
```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m src.ingesta            # 1) descarga los datos crudos (requiere internet)
python -m src.procesamiento      # 2) limpia, valida y genera data/processed/
streamlit run app.py             # 3) abre la Data App
```
Si abre la app sin datos, muestra un botón que ejecuta los pasos 1 y 2 por usted.

## Despliegue en Streamlit Community Cloud
1. Genere los datos (pasos 1 y 2) y suba el repositorio a GitHub **incluyendo `data/processed/`**.
2. En https://share.streamlit.io elija el repositorio y el archivo principal `app.py`.
3. Streamlit instalará las dependencias de `requirements.txt` automáticamente.

## Personalización
- Fechas de los eventos de El Niño y texto de la alerta: `src/config.py` (`EVENTOS`, `NOTA_ALERTA`). Ajústelas con los comunicados del ENFEN.
- Si la API rechaza `models=era5`, ponga `MODELO = None` en `src/config.py`.
- Umbrales de validación: `RANGOS` en `src/config.py`.
