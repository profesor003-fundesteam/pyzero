import base64
import io
import streamlit as st
import pandas as pd
from matplotlib.figure import Figure

# --- DEBO INTEGRAR ---
# debo borrar estas importaciones cuando cada rol suba sus módulos oficiales a main y dejar:
# Rol 1 (datos.py): crear_ficha, detectar_tipos
# Rol 2 (analisis.py): PERFILES, calcular_perfil, graficos_perfil
# Rol 3 (graficos.py): validar_especificacion, graficar, graficos_especiales, generar_codigo, generar_informe
# Rol 4 (ia.py): crear_cliente, proponer_perfil, interpretar, traducir_pedido


# ---- SECCIÓN 1: VALIDACIÓN DE SESIÓN Y LECTURA DEL DATASET DE TRABAJO ----

# Evita ejecutar la vista si el usuario entró directo por URL sin cargar ni preparar un dataset igual que en preparación
if "df_trabajo" not in st.session_state or st.session_state["df_trabajo"] is None:
    st.warning("Primero elige y prepara un dataset antes de pasar al análisis.")
    if st.button("Volver a Inicio", type="primary"):
        st.switch_page("pages/1_Inicio.py")
    st.stop()

# Lectura del DataFrame limpio/filtrado y metadatos acumulados en sesión
df_trabajo = st.session_state["df_trabajo"]
nombre = st.session_state.get("nombre_dataset", "Dataset")
contexto_usuario = st.session_state.get("contexto", "")
acciones_limpieza = st.session_state.get("acciones", [])
filtros_activos = st.session_state.get("filtros", {})
clave_api = st.session_state.get("clave_api", "")
idioma_ia = st.session_state.get("idioma_ia", "es")

# Evita errores al calcular estadísticas o gráficos si un filtro dejó la tabla con 0 filas
if df_trabajo.empty:
    st.error("El dataset filtrado quedó sin filas. Ajusta los filtros en Preparación.")
    if st.button("Volver a Preparación", type="primary"):
        st.switch_page("pages/2_Preparacion.py")
    st.stop()


# ---- SECCIÓN 2: RESPALDOS LOCALES DE NÚCLEO (PARA EJECUCIÓN AUTÓNOMA) ----
# --- DEBO INTEGRAR ---
# Todo este bloque de respaldos locales (_estilizar_ejes, _dibujar_especificacion_local,
# _generar_codigo_local y _generar_html_local) se elimina o reemplaza en cuanto Rol 2, Rol 3
# y Rol 4 entreguen analisis.py, graficos.py e ia.py.

PERFILES_DEF = {
    "generico": {
        "roles": {},
        "enfoque_ia": "Distribución general, frecuencias y correlaciones entre variables",
    },
    "temporal": {
        "roles": {
            "fecha": {"tipo": "fecha", "obligatorio": True},
            "valor": {"tipo": "numerica", "obligatorio": True},
            "volumen": {"tipo": "numerica", "obligatorio": False},
        },
        "enfoque_ia": "Evolución temporal, media móvil, volatilidad y pendiente de tendencia",
    },
    "comercial": {
        "roles": {
            "monto": {"tipo": "numerica", "obligatorio": True},
            "categoria": {"tipo": "categorica", "obligatorio": True},
            "fecha": {"tipo": "fecha", "obligatorio": False},
            "cantidad": {"tipo": "numerica", "obligatorio": False},
            "segmento": {"tipo": "categorica", "obligatorio": False},
        },
        "enfoque_ia": "Concentración de ventas, análisis de Pareto y patrones semanales",
    },
}


def _estilizar_ejes(ax, titulo: str, xlabel: str = "", ylabel: str = "") -> None:
    """
    Aplica la estética minimalista de DataLizer (sin bordes superior/derecho y rejilla suave) sobre un Axes.
    Ojo: Respaldo local mientras Rol 3 entrega el estilizado oficial en `graficos.py`.
    """
    ax.set_title(titulo, fontsize=11.5, fontweight="bold", color="#111111", pad=12, loc="left")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9.5, color="#64748B", labelpad=8)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9.5, color="#64748B", labelpad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors="#475569", labelsize=8.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35, color="#CBD5E1")


def _dibujar_especificacion_local(df: pd.DataFrame, espec: dict) -> Figure:
    """
    Construye una Figure de Matplotlib sin usar `pyplot` a partir de un diccionario de especificación.
    Ojo: Respaldo local; aún no aplica transformaciones temporales (`dia_semana`, `mes`, `anio`) ni validaciones estrictas de Rol 3.
    """
    fig = Figure(figsize=(8, 4.2))
    ax = fig.subplots()
    tipo = espec["tipo"]
    col_x = espec["x"]
    col_y = espec.get("y")
    titulo = espec.get("titulo", f"{tipo.capitalize()} de {col_x}")

    if tipo == "histograma":
        ax.hist(df[col_x].dropna(), bins=20, color="#111111", edgecolor="#ffffff", alpha=0.9)
        _estilizar_ejes(ax, titulo, xlabel=col_x, ylabel="Frecuencia")

    elif tipo == "dispersion" and col_y:
        muestra = df[[col_x, col_y]].dropna().head(2000)
        ax.scatter(muestra[col_x], muestra[col_y], color="#864e5a", alpha=0.75, edgecolors="#ffffff")
        _estilizar_ejes(ax, titulo, xlabel=col_x, ylabel=col_y)

    elif tipo == "boxplot" and col_y:
        top_cats = df[col_x].dropna().value_counts().head(15).index.tolist()
        grupos = [df[df[col_x] == cat][col_y].dropna().values for cat in top_cats]
        ax.boxplot(grupos, tick_labels=[str(c) for c in top_cats])
        ax.tick_params(axis="x", rotation=25)
        _estilizar_ejes(ax, titulo, xlabel=col_x, ylabel=col_y)

    elif tipo == "linea" and col_y:
        serie = df[[col_x, col_y]].dropna().head(60)
        ax.plot(serie[col_x].astype(str), serie[col_y].values, color="#111111", marker="o", markersize=3.5)
        ax.tick_params(axis="x", rotation=30)
        _estilizar_ejes(ax, titulo, xlabel=col_x, ylabel=col_y)

    else:
        if col_y and col_y in df.columns and pd.api.types.is_numeric_dtype(df[col_y]):
            agg = espec.get("agregacion", "suma")
            if agg == "promedio":
                tabla = df.groupby(col_x)[col_y].mean().sort_values(ascending=False).head(15)
            elif agg == "mediana":
                tabla = df.groupby(col_x)[col_y].median().sort_values(ascending=False).head(15)
            else:
                tabla = df.groupby(col_x)[col_y].sum().sort_values(ascending=False).head(15)
        else:
            tabla = df[col_x].value_counts().head(15)

        ax.bar(tabla.index.astype(str), tabla.values, color="#e3b09a", edgecolor="#111111", linewidth=0.8)
        ax.tick_params(axis="x", rotation=25)
        _estilizar_ejes(ax, titulo, xlabel=col_x, ylabel=col_y or "Conteo")

    fig.tight_layout()
    return fig


def _generar_codigo_local(espec: dict, nombre_archivo: str) -> str:
    """
    Devuelve un snippet reproducible en pandas y Matplotlib equivalente al gráfico activo.
    Ojo: Asume `pd.read_csv(nombre_archivo)`; si el usuario subió un `.xlsx`, tendrá que ajustar esa línea.
    """
    tipo = espec["tipo"]
    col_x = espec["x"]
    col_y = espec.get("y")
    titulo = espec.get("titulo", "Gráfico DataLizer")

    if tipo == "histograma":
        return f"""import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("{nombre_archivo}")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hist(df["{col_x}"].dropna(), bins=20, color="#111111", edgecolor="#ffffff")
ax.set_title("{titulo}")
ax.set_xlabel("{col_x}")
ax.set_ylabel("Frecuencia")
plt.tight_layout()
plt.show()"""

    if tipo == "dispersion" and col_y:
        return f"""import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("{nombre_archivo}")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.scatter(df["{col_x}"], df["{col_y}"], color="#864e5a", alpha=0.75)
ax.set_title("{titulo}")
ax.set_xlabel("{col_x}")
ax.set_ylabel("{col_y}")
plt.tight_layout()
plt.show()"""

    if tipo == "linea" and col_y:
        return f"""import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("{nombre_archivo}")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(df["{col_x}"], df["{col_y}"], color="#111111", marker="o")
ax.set_title("{titulo}")
ax.set_xlabel("{col_x}")
ax.set_ylabel("{col_y}")
plt.tight_layout()
plt.show()"""

    return f"""import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("{nombre_archivo}")
tabla = df.groupby("{col_x}")["{col_y}"].sum().sort_values(ascending=False).head(15) if "{col_y}" != "None" else df["{col_x}"].value_counts().head(15)

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.bar(tabla.index.astype(str), tabla.values, color="#e3b09a", edgecolor="#111111")
ax.set_title("{titulo}")
ax.set_xlabel("{col_x}")
ax.set_ylabel("{col_y or 'Conteo'}")
plt.xticks(rotation=25, ha="right")
plt.tight_layout()
plt.show()"""


def _generar_html_local(nombre_ds: str, df: pd.DataFrame, decision: dict, interpretacion: dict | None, figuras: list) -> str:
    """
    Arma un informe HTML autocontenido incrustando las figuras en base64 para que se abra sin archivos externos.
    Ojo: Respaldo local; al integrar Rol 3 se reemplaza por `graficos.generar_informe(...)` que incluye ficha y limpieza.
    """
    imagenes_html = ""
    for fig in figuras:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        imagenes_html += f'<div style="margin: 18px 0;"><img src="data:image/png;base64,{b64}" style="max-width:100%; border-radius:12px; border:1px solid #e2e8f0;"></div>'

    resumen_ia = interpretacion.get("resumen", "Análisis ejecutado en modo sin IA.") if isinstance(interpretacion, dict) else "Análisis ejecutado en modo sin IA."
    tabla_desc = df.describe().round(2).to_html(border=0)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>Informe DataLizer · {nombre_ds}</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; color: #111111; max-width: 920px; margin: 40px auto; padding: 0 24px; line-height: 1.55; }}
  .badge {{ background: #e3b09a; color: #111111; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 700; }}
  .card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 16px; padding: 20px; margin: 20px 0; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ background: #ececec; text-align: left; padding: 10px; }}
  td {{ border-bottom: 1px solid #e2e8f0; padding: 10px; }}
</style>
</head>
<body>
  <span class="badge">DATALIZER · PY:ZERO</span>
  <h1>Informe de Análisis: {nombre_ds}</h1>
  <p><strong>Filas analizadas:</strong> {df.shape[0]:,} &nbsp;|&nbsp; <strong>Columnas:</strong> {df.shape[1]} &nbsp;|&nbsp; <strong>Perfil activo:</strong> {decision.get("perfil", "generico").upper()}</p>
  <div class="card">
    <h2>Síntesis ejecutiva</h2>
    <p>{resumen_ia}</p>
  </div>
  <h2>Estadísticas descriptivas</h2>
  {tabla_desc}
  <h2>Visualizaciones generadas</h2>
  {imagenes_html if imagenes_html else "<p>No se adjuntaron figuras en esta sesión.</p>"}
</body>
</html>"""


# Contenedor principal con bordes redondeados que envuelve toda la pantalla
with st.container(key="lienzo_analisis"):

    # ---- SECCIÓN 3: ENCABEZADO PRINCIPAL Y PÍLDORA DE ESTADO ----

    decision_actual = st.session_state.get("decision") or {"perfil": "generico", "roles": {}, "origen": "generico"}
    perfil_tag = decision_actual.get("perfil", "generico").upper()

    st.markdown(
        f"""
        <div style="margin-top: 0.25rem; margin-bottom: 2rem;">
            <h1 style="margin: 0 0 0.5rem 0; font-size: 2.5rem; font-weight: 600; color: #111111;">
                Análisis y visualización
            </h1>
            <p style="margin: 0 0 0.85rem 0; font-size: 1.15rem; color: #64748B;">
                Configura el perfil de análisis, consulta métricas clave, genera gráficos con su código y exporta el informe.
            </p>
            <div style="
                display: inline-flex;
                align-items: center;
                flex-wrap: wrap;
                gap: 10px;
                background-color: #ffffff;
                border: 1px solid #E2E8F0;
                border-radius: 999px;
                padding: 6px 16px;
                font-size: 0.9rem;
                color: #64748B;
                box-shadow: 0 2px 6px rgba(0, 0, 0, 0.03);
            ">
                <span style="
                    background-color: #111111;
                    color: #ffffff;
                    font-weight: 600;
                    padding: 2px 10px;
                    border-radius: 999px;
                    font-size: 0.78rem;
                ">DATASET ANALIZADO</span>
                <strong style="color: #111111;">{nombre}</strong>
                <span>•</span>
                <span>{df_trabajo.shape[0]:,} filas × {df_trabajo.shape[1]} columnas</span>
                <span>•</span>
                <span style="
                    background-color: #f5f5f5;
                    color: #111111;
                    font-weight: 700;
                    padding: 2px 10px;
                    border-radius: 999px;
                    font-size: 0.76rem;
                ">PERFIL: {perfil_tag}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


    # ---- SECCIÓN 4: ESTILOS CSS GENERALES DE LA PÁGINA ----

    st.markdown(
        """
        <style>
        /* Contenedor principal que envuelve toda la vista de Análisis */
        .st-key-lienzo_analisis {
            background: linear-gradient(145deg, #f5f5f5 0%, #ffffff 100%) !important;
            border: 1px solid #DCDFE4 !important;
            border-radius: 28px !important;
            padding: 2rem 2.25rem !important;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.05) !important;
        }

        /* Barra de navegación en cápsula gris para las 3 pestañas */
        [data-testid="stTabs"] [role="tablist"] {
            display: flex !important;
            width: 100% !important;
            background-color: #ECECEC !important;
            border-radius: 999px !important;
            padding: 6px 20px !important;
            gap: 24px !important;
            border: none !important;
            margin-bottom: 1.5rem !important;
            align-items: center !important;
        }

        /* Oculta la línea inferior completa de Streamlit y colorea solo el indicador activo */
        [data-testid="stTabs"] [data-baseweb="tab-border"] {
            display: none !important;
        }

        [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
            background-color: #111111 !important;
            height: 2.5px !important;
            border-radius: 999px !important;
        }

        [data-testid="stTabs"] button[role="tab"],
        [data-testid="stTabs"] div[data-testid="stTab"] {
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            padding: 8px 4px !important;
            cursor: pointer !important;
        }

        [data-testid="stTabs"] button[role="tab"] p,
        [data-testid="stTabs"] div[data-testid="stTab"] p {
            color: #6B7280 !important;
            font-weight: 500 !important;
            font-size: 0.92rem !important;
            margin: 0 !important;
            transition: color 0.2s ease !important;
        }

        [data-testid="stTabs"] button[role="tab"]:hover p,
        [data-testid="stTabs"] div[data-testid="stTab"]:hover p {
            color: #111111 !important;
        }

        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] p,
        [data-testid="stTabs"] div[data-testid="stTab"][aria-selected="true"] p {
            color: #111111 !important;
            font-weight: 700 !important;
        }

        /* Tarjetas blancas redondeadas internas */
        .st-key-caja_perfil_compacto,
        .st-key-caja_kpis,
        .st-key-caja_estadisticas,
        .st-key-caja_interpretacion_ia,
        .st-key-caja_graficos_perfil,
        .st-key-caja_sugerencias_ia,
        .st-key-caja_selector_manual,
        .st-key-caja_chatbot_pedidos,
        .st-key-caja_cierre_html {
            background-color: #ffffff !important;
            border: none !important;
            border-radius: 24px !important;
            padding: 1.5rem 1.75rem !important;
            margin-bottom: 1.25rem !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03) !important;
        }

        /* Tarjetas de métricas centradas */
        div[data-testid="stMetric"] {
            background-color: #f5f5f5 !important;
            margin: 0 8px !important;
            border-radius: 16px !important;
            padding: 1.8rem 1rem !important;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.06) !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            text-align: center !important;
        }

        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] label p {
            color: #64748B !important;
            font-weight: 600 !important;
            font-size: 0.92rem !important;
            text-align: center !important;
            justify-content: center !important;
            width: 100% !important;
        }

        div[data-testid="stMetric"] [data-testid="stMetricValue"],
        div[data-testid="stMetric"] [data-testid="stMetricValue"] div {
            color: #111111 !important;
            font-weight: 800 !important;
            font-size: 2.1rem !important;
            justify-content: center !important;
            text-align: center !important;
            width: 100% !important;
        }

        /* Diseño global de tablas st.table */
        div[data-testid="stTable"] {
            border: none !important;
            border-radius: 16px !important;
            overflow-x: auto !important;
            background-color: #ffffff !important;
        }

        div[data-testid="stTable"] table {
            width: 100% !important;
            border-collapse: separate !important;
            border-spacing: 0 !important;
            background-color: #ffffff !important;
            margin: 0 !important;
        }

        div[data-testid="stTable"] thead th {
            background-color: #ECECEC !important;
            color: #4B5563 !important;
            font-weight: 600 !important;
            font-size: 0.82rem !important;
            padding: 13px 16px !important;
            border: none !important;
            text-align: left !important;
        }

        div[data-testid="stTable"] thead th:first-child {
            border-top-left-radius: 14px !important;
            border-bottom-left-radius: 14px !important;
        }

        div[data-testid="stTable"] thead th:last-child {
            border-top-right-radius: 14px !important;
            border-bottom-right-radius: 14px !important;
        }

        div[data-testid="stTable"] tbody td,
        div[data-testid="stTable"] tbody th {
            background-color: #ffffff !important;
            color: #374151 !important;
            font-size: 0.88rem !important;
            padding: 13px 16px !important;
            border-bottom: 1px solid #F1F5F9 !important;
            border-left: none !important;
            border-right: none !important;
            text-align: left !important;
        }

        div[data-testid="stTable"] tbody tr:last-child td,
        div[data-testid="stTable"] tbody tr:last-child th {
            border-bottom: none !important;
        }

        /* Ventana de Chatbot suave y limpia */
        .st-key-ventana_chat {
            background-color: #F8FAFC !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 20px !important;
            padding: 1.25rem !important;
        }

        .st-key-barra_escribir_chat [data-testid="stForm"] {
            background-color: #ffffff !important;
            border: 1px solid #DCDFE4 !important;
            border-radius: 999px !important;
            padding: 6px 10px 6px 18px !important;
            margin-top: 0.75rem !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.02) !important;
        }

        .st-key-barra_escribir_chat input {
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            color: #111111 !important;
            font-size: 0.92rem !important;
        }

        /* Botones de acción principales en negro píldora (52px de alto) */
        .st-key-caja_perfil_compacto div[data-testid="stButton"] button,
        .st-key-caja_interpretacion_ia div[data-testid="stButton"] button,
        .st-key-caja_sugerencias_ia div[data-testid="stButton"] button,
        .st-key-caja_selector_manual div[data-testid="stButton"] button,
        .st-key-caja_chatbot_pedidos div[data-testid="stFormSubmitButton"] button,
        .st-key-caja_cierre_html div[data-testid="stDownloadButton"] button,
        .st-key-caja_cierre_html a {
            background-color: #111111 !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 999px !important;
            min-height: 52px !important;
            height: 52px !important;
            padding: 0 22px !important;
            font-size: 0.94rem !important;
            font-weight: 600 !important;
            text-decoration: none !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
        }

        /* Botones secundarios suaves (Limpiar chat / Volver) también a 52px */
        .st-key-caja_chatbot_pedidos div[data-testid="stButton"] button,
        .st-key-caja_cierre_html div[data-testid="stButton"] button {
            background-color: #f5f5f5 !important;
            color: #111111 !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 999px !important;
            min-height: 52px !important;
            height: 52px !important;
            padding: 0 22px !important;
            font-size: 0.94rem !important;
            font-weight: 600 !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
        }

        /* Cajitas de st.selectbox (React Aria) a 52px de alto */
        .st-key-lienzo_analisis [role="group"][data-rac] {
            min-height: 52px !important;
            height: 52px !important;
            border-radius: 14px !important;
            border-color: #DCDFE4 !important;
            background-color: #ffffff !important;
            padding-left: 6px !important;
            padding-right: 6px !important;
            align-items: center !important;
        }

        .st-key-lienzo_analisis [role="group"][data-rac] input[role="combobox"] {
            min-height: 48px !important;
            height: 48px !important;
            font-size: 0.95rem !important;
            color: #111111 !important;
        }

        .st-key-lienzo_analisis [role="group"][data-rac] button[aria-label="Open"] {
            height: 48px !important;
            background-color: transparent !important;
            color: #64748B !important;
        }

        /* Tarjetas de sugerencias de IA idénticas a las métricas de Panorama general */
        div[class*="st-key-tarjeta_sug_"] {
            background-color: #f5f5f5 !important;
            border: none !important;
            border-radius: 16px !important;
            padding: 1.5rem 1.25rem !important;
            margin: 0 4px 1.25rem 4px !important;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.06) !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: space-between !important;
            text-align: center !important;
        }

        /* Cajitas desplegables (st.expander) con el mismo estilo de los selectores */
        .st-key-lienzo_analisis details {
            background-color: #ffffff !important;
            border: 1px solid #DCDFE4 !important;
            border-radius: 14px !important;
            overflow: hidden !important;
            box-shadow: none !important;
            margin-top: 0.5rem !important;
        }

        .st-key-lienzo_analisis details > summary {
            min-height: 52px !important;
            height: 52px !important;
            padding: 0 16px !important;
            display: flex !important;
            align-items: center !important;
            background-color: #ffffff !important;
            color: #111111 !important;
            list-style: none !important;
        }

        .st-key-lienzo_analisis details > summary:hover {
            background-color: #FAFAFA !important;
        }

        .st-key-lienzo_analisis details > summary span {
            display: flex !important;
            align-items: center !important;
            gap: 8px !important;
        }

        .st-key-lienzo_analisis details > summary p {
            color: #111111 !important;
            font-weight: 600 !important;
            font-size: 0.94rem !important;
            margin: 0 !important;
        }

        .st-key-lienzo_analisis details [data-testid="stExpanderDetails"] {
            padding: 0.75rem 1rem 1rem 1rem !important;
            border-top: 1px solid #F1F5F9 !important;
            background-color: #ffffff !important;
        }

        .st-key-lienzo_analisis details [data-testid="stCode"] {
            border-radius: 12px !important;
            border: 1px solid #E2E8F0 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


    # ---- SECCIÓN 5: NAVEGACIÓN INTERNA POR LAS 3 PESTAÑAS ----

    tab_resumen, tab_graficos, tab_cierre = st.tabs(
        [
            "Resumen y métricas",
            "Gráficos y asistente visual",
            "Conclusiones e Informe",
        ]
    )

    cols_todas = df_trabajo.columns.tolist()
    cols_numericas = df_trabajo.select_dtypes(include="number").columns.tolist()
    cols_categoricas = df_trabajo.select_dtypes(exclude="number").columns.tolist()


    # --- PESTAÑA 1: RESUMEN Y MÉTRICAS (PERFIL + KPIs + ESTADÍSTICA DESCRIPTIVA) ---
    with tab_resumen:
        # Tarjeta 1: Configuración compacta del perfil y asignación de roles
        with st.container(key="caja_perfil_compacto"):
            col_p_tit, col_p_ia = st.columns([3.2, 1.2], vertical_alignment="center")
            with col_p_tit:
                st.markdown(
                    """
                    <div style="display: flex; align-items: center; gap: 0.5rem;">
                        <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Perfil de análisis y roles</h3>
                        <span style="
                            background-color: #864e5a96;
                            color: #ffffff;
                            border-radius: 999px;
                            padding: 0.1rem 0.65rem;
                            font-size: 0.75rem;
                            font-weight: 700;
                        ">DOMINIO</span>
                    </div>
                    <p style="margin: 0.2rem 0 0.75rem 0; font-size: 0.88rem; color: #64748B;">
                        Selecciona el enfoque del dataset (general, temporal o comercial) y asigna las columnas clave, o deja que Gemini las detecte.
                    </p>
                    """,
                    unsafe_allow_html=True,
                )

            with col_p_ia:
                if st.button("Proponer con IA", key="btn_proponer_perfil", use_container_width=True):
                    # --- DEBO INTEGRAR ---
                    # Rol 1 (datos.py) me debe dar `crear_ficha(df_trabajo)` para armar la ficha técnica.
                    # Rol 4 (ia.py) me debe dar `crear_cliente(clave_api)` y `proponer_perfil(cliente, ficha, contexto_usuario)`.
                    # Por ahora usa esta heurística local por nombres de columnas:
                    tiene_fecha = any("date" in c.lower() or "fecha" in c.lower() for c in cols_todas)
                    tiene_monto = any(k in c.lower() for c in cols_numericas for k in ["total", "sales", "venta", "monto", "price"])

                    if tiene_monto and cols_categoricas:
                        perfil_sug = "comercial"
                        roles_sug = {"monto": cols_numericas[0], "categoria": cols_categoricas[0]}
                        justificacion = "Se identificaron columnas de monto numérico y categorías comerciales."
                    elif tiene_fecha and cols_numericas:
                        col_f = [c for c in cols_todas if "date" in c.lower() or "fecha" in c.lower()][0]
                        perfil_sug = "temporal"
                        roles_sug = {"fecha": col_f, "valor": cols_numericas[0]}
                        justificacion = "Se identificó una serie cronológica con mediciones numéricas."
                    else:
                        perfil_sug = "generico"
                        roles_sug = {}
                        justificacion = "Estructura tabular general analizada con el perfil genérico."

                    st.session_state["decision"] = {
                        "perfil": perfil_sug,
                        "roles": roles_sug,
                        "origen": "ia" if clave_api else "generico",
                        "confianza": 0.88 if clave_api else 0.60,
                        "justificacion": justificacion,
                    }
                    st.rerun()

            # --- DEBO INTEGRAR ---
            # Rol 2 (analisis.py) me debe dar el diccionario oficial `PERFILES` para reemplazar `PERFILES_DEF`.
            opciones_perfil = ["generico", "temporal", "comercial"]
            idx_perfil = opciones_perfil.index(decision_actual.get("perfil", "generico"))
            perfil_elegido = st.selectbox(
                "Perfil activo",
                options=opciones_perfil,
                index=idx_perfil,
                format_func=lambda x: {
                    "generico": "Genérico (Estadística general y correlaciones)",
                    "temporal": "Temporal (Series de tiempo y media móvil)",
                    "comercial": "Comercial (Ventas, Pareto y patrones semanales)",
                }[x],
            )

            roles_definidos = PERFILES_DEF[perfil_elegido]["roles"]
            roles_confirmados = {}

            if roles_definidos:
                cols_roles = st.columns(len(roles_definidos))
                roles_previos = decision_actual.get("roles", {})
                for idx, (nombre_rol, meta_rol) in enumerate(roles_definidos.items()):
                    with cols_roles[idx]:
                        etiqueta_req = "Obligatorio" if meta_rol["obligatorio"] else "Opcional"
                        opciones_col = cols_todas if meta_rol["obligatorio"] else ["(Ninguna)"] + cols_todas
                        valor_def = roles_previos.get(nombre_rol)
                        idx_col = opciones_col.index(valor_def) if valor_def in opciones_col else 0
                        elegida = st.selectbox(
                            f"{nombre_rol} ({etiqueta_req})",
                            options=opciones_col,
                            index=idx_col,
                            key=f"sel_rol_{perfil_elegido}_{nombre_rol}",
                        )
                        if elegida != "(Ninguna)":
                            roles_confirmados[nombre_rol] = elegida

            # Guarda la decisión actualizada para que el resto de tarjetas y pestañas reaccionen al instante
            st.session_state["decision"] = {
                "perfil": perfil_elegido,
                "roles": roles_confirmados,
                "origen": decision_actual.get("origen", "usuario"),
                "confianza": decision_actual.get("confianza", 1.0),
                "justificacion": decision_actual.get("justificacion", ""),
            }
            if decision_actual.get("justificacion"):
                st.caption(f"**Motivo:** {decision_actual['justificacion']}")

        # Tarjeta 2: Panorama general (KPIs)
        with st.container(key="caja_kpis"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.85rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Panorama general</h3>
                    <span style="
                        background-color: #864e5a96;
                        color: #ffffff;
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">MÉTRICAS CLAVE</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # --- DEBO INTEGRAR ---
            # Rol 2 (analisis.py) me debe dar `calcular_perfil(df_trabajo, perfil_elegido, roles_confirmados)`
            # para calcular KPIs reales del dominio (Pareto, volatilidad, tendencia, etc.).
            # Por ahora guarda conteos básicos en `metricas`:
            st.session_state["metricas"] = {
                "filas": int(len(df_trabajo)),
                "columnas": int(df_trabajo.shape[1]),
                "perfil": perfil_elegido,
            }

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Registros", f"{len(df_trabajo):,}")
            c2.metric("Vars. numéricas", len(cols_numericas))
            c3.metric("Vars. categóricas", len(cols_categoricas))
            c4.metric("Perfil activo", perfil_elegido.capitalize())

        # Tarjeta 3: Estadística descriptiva
        with st.container(key="caja_estadisticas"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Estadísticas descriptivas</h3>
                    <span style="
                        background-color: #864e5a96;
                        color: #ffffff;
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 600;
                    ">DISTRIBUCIÓN</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if cols_numericas:
                resumen_num = df_trabajo[cols_numericas].describe().T.round(2)
                st.table(resumen_num)
            else:
                st.info("No hay columnas numéricas disponibles para calcular estadísticas descriptivas.")


    # --- PESTAÑA 2: GRÁFICOS Y ASISTENTE VISUAL (PERFIL + CONSTRUCTOR + CHATBOT DE PEDIDOS) ---
    with tab_graficos:
        # Tarjeta 1: Gráficos fijos del perfil activo
        with st.container(key="caja_graficos_perfil"):
            st.markdown(
                f"""
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.35rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Gráficos fijos del perfil ({perfil_elegido.capitalize()})</h3>
                    <span style="
                        background-color: #864e5a96;
                        color: #ffffff;
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">AUTOMÁTICO</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.caption("Visualizaciones base generadas automáticamente según el perfil activo, cada una con su código reproducible en Python.")

            # --- DEBO INTEGRAR ---
            # Rol 2 (analisis.py) me debe dar `graficos_perfil(df_trabajo, perfil_elegido, roles_confirmados)`.
            # Rol 3 (graficos.py) me debe dar `graficar(...)`, `graficos_especiales(...)` y `generar_codigo(...)`.
            # Por ahora se dibujan 2 gráficos genéricos con el respaldo local:
            figuras_perfil = []
            col_g1, col_g2 = st.columns(2, gap="large")

            with col_g1:
                if cols_numericas:
                    espec_1 = {
                        "tipo": "histograma",
                        "x": cols_numericas[0],
                        "transformacion": "ninguna",
                        "y": None,
                        "agregacion": "ninguna",
                        "titulo": f"Distribución de {cols_numericas[0]}",
                    }
                    fig1 = _dibujar_especificacion_local(df_trabajo, espec_1)
                    st.pyplot(fig1)
                    figuras_perfil.append(fig1)
                    with st.expander("Ver código fuente"):
                        st.code(_generar_codigo_local(espec_1, nombre), language="python")

            with col_g2:
                if cols_categoricas and cols_numericas:
                    espec_2 = {
                        "tipo": "barras",
                        "x": cols_categoricas[0],
                        "transformacion": "ninguna",
                        "y": cols_numericas[0],
                        "agregacion": "suma",
                        "titulo": f"{cols_numericas[0]} por {cols_categoricas[0]}",
                    }
                    fig2 = _dibujar_especificacion_local(df_trabajo, espec_2)
                    st.pyplot(fig2)
                    figuras_perfil.append(fig2)
                    with st.expander("Ver código fuente"):
                        st.code(_generar_codigo_local(espec_2, nombre), language="python")
                elif len(cols_numericas) >= 2:
                    espec_2 = {
                        "tipo": "dispersion",
                        "x": cols_numericas[0],
                        "transformacion": "ninguna",
                        "y": cols_numericas[1],
                        "agregacion": "ninguna",
                        "titulo": f"{cols_numericas[0]} vs {cols_numericas[1]}",
                    }
                    fig2 = _dibujar_especificacion_local(df_trabajo, espec_2)
                    st.pyplot(fig2)
                    figuras_perfil.append(fig2)
                    with st.expander("Ver código fuente"):
                        st.code(_generar_codigo_local(espec_2, nombre), language="python")

            st.session_state["figuras"] = figuras_perfil

        # Tarjeta 2: Sugerencias de la IA + Selector manual + Código reproducible
        with st.container(key="caja_selector_manual"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.25rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Constructor manual y sugerencias</h3>
                    <span style="
                        background-color: #864e5a96;
                        color: #ffffff;
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">A MEDIDA</span>
                </div>
                <p style="margin: 0 0 1.15rem 0; font-size: 0.88rem; color: #64748B;">
                    Ejecuta las recomendaciones de la IA o configura un gráfico personalizado seleccionando tipo, ejes y agregación.
                </p>
                """,
                unsafe_allow_html=True,
            )

            # 1. Tarjetas visuales con las sugerencias que devuelve `ia.interpretar`
            interp_actual = st.session_state.get("interpretacion")
            sugerencias_lista = interp_actual.get("sugerencias", []) if isinstance(interp_actual, dict) else []
            if sugerencias_lista:
                cols_sug = st.columns(len(sugerencias_lista), gap="medium")
                for idx, sug in enumerate(sugerencias_lista):
                    with cols_sug[idx]:
                        with st.container(key=f"tarjeta_sug_{idx}"):
                            espec_s = sug["especificacion"]
                            tipo_badge = espec_s.get("tipo", "gráfico").upper()
                            st.markdown(
                                f"""
                                <div style="display: flex; flex-direction: column; align-items: center; text-align: center; margin-bottom: 0.9rem;">
                                    <span style="
                                        background-color: #ffffff;
                                        color: #111111;
                                        border-radius: 999px;
                                        padding: 3px 11px;
                                        font-size: 0.72rem;
                                        font-weight: 700;
                                        letter-spacing: 0.03em;
                                    ">SUGERENCIA IA · {tipo_badge}</span>
                                    <h4 style="margin: 0.65rem 0 0.4rem 0; font-size: 1.1rem; font-weight: 800; color: #111111; line-height: 1.25;">
                                        {espec_s['titulo']}
                                    </h4>
                                    <p style="margin: 0; font-size: 0.85rem; color: #64748B; font-weight: 500; line-height: 1.45;">
                                        {sug['motivo']}
                                    </p>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                            c_izq, c_centro, c_der = st.columns([1, 2.2, 1])
                            with c_centro:
                                if st.button("Generar gráfico", key=f"btn_sug_{idx}", use_container_width=True):
                                    st.session_state["espec_explorada"] = espec_s

            # 2. Controles del catálogo cerrado en 2 filas equilibradas
            fila1_c1, fila1_c2, fila1_c3 = st.columns(3, gap="medium")
            with fila1_c1:
                tipo_sel = st.selectbox(
                    "Tipo de gráfico",
                    ["barras", "linea", "histograma", "dispersion", "boxplot"],
                    format_func=lambda x: {
                        "barras": "Barras",
                        "linea": "Línea",
                        "histograma": "Histograma",
                        "dispersion": "Dispersión",
                        "boxplot": "Diagrama de caja (Boxplot)",
                    }[x],
                )
            with fila1_c2:
                x_sel = st.selectbox("Eje X (Categoría / Base)", cols_todas)
            with fila1_c3:
                trans_sel = st.selectbox(
                    "Agrupación temporal (X)",
                    ["ninguna", "dia_semana", "mes", "anio"],
                    format_func=lambda x: {
                        "ninguna": "Ninguna (valor original)",
                        "dia_semana": "Por día de la semana",
                        "mes": "Por mes",
                        "anio": "Por año",
                    }[x],
                )

            fila2_c1, fila2_c2, fila2_c3 = st.columns(3, gap="medium", vertical_alignment="bottom")
            with fila2_c1:
                y_sel = st.selectbox("Eje Y (Métrica numérica)", ["(Ninguna)"] + cols_numericas)
            with fila2_c2:
                agg_sel = st.selectbox(
                    "Operación (Agregación)",
                    ["suma", "promedio", "conteo", "mediana", "ninguna"],
                    format_func=lambda x: {
                        "suma": "Suma total",
                        "promedio": "Promedio",
                        "conteo": "Conteo de registros",
                        "mediana": "Mediana",
                        "ninguna": "Sin agregación",
                    }[x],
                )
            with fila2_c3:
                if st.button("Generar gráfico", key="btn_grafico_manual", use_container_width=True):
                    st.session_state["espec_explorada"] = {
                        "tipo": tipo_sel,
                        "x": x_sel,
                        "transformacion": trans_sel,
                        "y": None if y_sel == "(Ninguna)" else y_sel,
                        "agregacion": agg_sel,
                        "titulo": f"{tipo_sel.capitalize()} de {y_sel if y_sel != '(Ninguna)' else x_sel} por {x_sel}",
                    }

            # 3. Renderizado del gráfico activo y su bloque de código reproducible
            espec_activa = st.session_state.get("espec_explorada")
            if espec_activa:
                st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)
                try:
                    # --- DEBO INTEGRAR ---
                    # Rol 3 (graficos.py) me debe dar `validar_especificacion(espec_activa, ficha)`,
                    # `graficar(df_trabajo, espec_activa)` y `generar_codigo(espec_activa, nombre)`.
                    fig_custom = _dibujar_especificacion_local(df_trabajo, espec_activa)
                    st.pyplot(fig_custom)
                    st.session_state["figuras_pedidas"] = [fig_custom]

                    with st.expander("Ver código fuente", expanded=True):
                        st.code(_generar_codigo_local(espec_activa, nombre), language="python")
                except ValueError as err:
                    st.error(f"No se pudo generar el gráfico: {err}")

        # Tarjeta 3: Asistente de gráficos con IA (Chatbot en lenguaje natural)
        with st.container(key="caja_chatbot_pedidos"):
            col_titulo_ia, col_limpiar_chat = st.columns([3.2, 1], vertical_alignment="center")
            with col_titulo_ia:
                st.markdown(
                    """
                    <div style="display: flex; align-items: center; gap: 0.6rem; margin-bottom: 0.25rem;">
                        <span style="
                            width: 10px;
                            height: 10px;
                            background-color: #22C55E;
                            border-radius: 50%;
                            display: inline-block;
                        "></span>
                        <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Asistente de gráficos con IA</h3>
                        <span style="
                            background-color: #864e5a96;
                            color: #ffffff;
                            border-radius: 999px;
                            padding: 0.1rem 0.65rem;
                            font-size: 0.75rem;
                            font-weight: 700;
                        ">GEMINI</span>
                    </div>
                    <p style="margin: 0 0 0.75rem 0; font-size: 0.88rem; color: #64748B;">
                        Describe el gráfico que necesitas en lenguaje natural para generar la visualización y su código equivalente.
                    </p>
                    """,
                    unsafe_allow_html=True,
                )

            with col_limpiar_chat:
                if st.button("Limpiar chat", key="btn_reset_chat", use_container_width=True):
                    st.session_state["chat_analisis"] = []
                    st.session_state["figuras_pedidas"] = []
                    st.session_state["espec_chat"] = None
                    st.rerun()

            if "chat_analisis" not in st.session_state or not st.session_state["chat_analisis"]:
                saludo_inicial = (
                    f"Dataset activo: <strong>{nombre}</strong> ({df_trabajo.shape[0]:,} filas × {df_trabajo.shape[1]} columnas). "
                    f"Describe el gráfico que necesitas y se traducirá al catálogo de visualización."
                )
                st.session_state["chat_analisis"] = [{"role": "assistant", "content": saludo_inicial}]

            with st.container(key="ventana_chat", height=320):
                for mensaje in st.session_state["chat_analisis"]:
                    if mensaje["role"] == "assistant":
                        st.markdown(
                            f"""
                            <div style="display: flex; align-items: flex-start; gap: 10px; margin-bottom: 12px;">
                                <div style="
                                    min-width: 34px;
                                    height: 34px;
                                    border-radius: 50%;
                                    background-color: #111111;
                                    color: #ffffff;
                                    font-weight: 700;
                                    font-size: 0.78rem;
                                    display: flex;
                                    align-items: center;
                                    justify-content: center;
                                ">IA</div>
                                <div style="
                                    background-color: #ffffff;
                                    border: 1px solid #E2E8F0;
                                    border-radius: 4px 18px 18px 18px;
                                    padding: 0.8rem 1.05rem;
                                    max-width: 82%;
                                    color: #111111;
                                    font-size: 0.92rem;
                                    line-height: 1.45;
                                ">
                                    {mensaje["content"]}
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f"""
                            <div style="display: flex; justify-content: flex-end; margin-bottom: 12px;">
                                <div style="
                                    background-color: #ECECEC;
                                    color: #111111;
                                    border-radius: 18px 4px 18px 18px;
                                    padding: 0.8rem 1.05rem;
                                    max-width: 78%;
                                    font-size: 0.92rem;
                                    font-weight: 500;
                                    line-height: 1.45;
                                ">
                                    {mensaje["content"]}
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

            with st.container(key="barra_escribir_chat"):
                with st.form(key="form_chat_ia", clear_on_submit=True):
                    col_input, col_enviar = st.columns([4.5, 1], vertical_alignment="center")
                    with col_input:
                        pedido_usuario = st.text_input(
                            "Pedido",
                            placeholder="Ej. Muestra un gráfico de barras por categoría...",
                            label_visibility="collapsed",
                        )
                    with col_enviar:
                        enviado = st.form_submit_button("Enviar ➤", use_container_width=True)

            if enviado and pedido_usuario.strip():
                texto_limpio = pedido_usuario.strip()
                st.session_state["chat_analisis"].append({"role": "user", "content": texto_limpio})

                # --- DEBO INTEGRAR ---
                # Rol 1 (datos.py) me debe dar `crear_ficha(df_trabajo)`.
                # Rol 4 (ia.py) me debe dar `crear_cliente(clave_api)` y `traducir_pedido(cliente, texto_limpio, ficha)`.
                # Rol 3 (graficos.py) me debe dar `validar_especificacion(...)` para validar antes de graficar.
                if not clave_api:
                    respuesta_ia = (
                        "Configura tu clave de Gemini en la barra lateral para traducir pedidos en lenguaje natural. "
                        "Mientras tanto, puedes construir cualquier gráfico desde el <strong>Constructor manual</strong> de arriba."
                    )
                else:
                    col_x_demo = cols_categoricas[0] if cols_categoricas else cols_todas[0]
                    col_y_demo = cols_numericas[0] if cols_numericas else None
                    espec_chat = {
                        "tipo": "barras" if cols_categoricas else "histograma",
                        "x": col_x_demo,
                        "transformacion": "ninguna",
                        "y": col_y_demo,
                        "agregacion": "suma" if col_y_demo else "conteo",
                        "titulo": texto_limpio.capitalize(),
                    }
                    st.session_state["espec_chat"] = espec_chat
                    respuesta_ia = f"Gráfico generado para <strong>\"{texto_limpio}\"</strong>. Se muestra debajo con su código reproducible."

                st.session_state["chat_analisis"].append({"role": "assistant", "content": respuesta_ia})
                st.rerun()

            espec_desde_chat = st.session_state.get("espec_chat")
            if espec_desde_chat:
                st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)
                fig_chat = _dibujar_especificacion_local(df_trabajo, espec_desde_chat)
                st.pyplot(fig_chat)
                st.session_state["figuras_pedidas"] = [fig_chat]
                with st.expander("Ver código fuente", expanded=True):
                    st.code(_generar_codigo_local(espec_desde_chat, nombre), language="python")


    # --- PESTAÑA 3: CONCLUSIONES E INFORME (INTERPRETACIÓN EJECUTIVA + EXPORTACIÓN HTML) ---
    with tab_cierre:
        # Tarjeta 1: Interpretación ejecutiva estilo asistente Notion / Arc
        with st.container(key="caja_interpretacion_ia"):
            col_i_tit, col_i_btn = st.columns([3.2, 1.2], vertical_alignment="center")
            with col_i_tit:
                st.markdown(
                    """
                    <div style="display: flex; align-items: center; gap: 0.5rem;">
                        <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Interpretación ejecutiva</h3>
                        <span style="
                            background-color: #864e5a96;
                            color: #ffffff;
                            border-radius: 999px;
                            padding: 0.1rem 0.65rem;
                            font-size: 0.75rem;
                            font-weight: 700;
                        ">GEMINI</span>
                    </div>
                    <p style="margin: 0.2rem 0 0 0; font-size: 0.88rem; color: #64748B;">
                        Síntesis narrativa de las métricas, hallazgos principales y recomendaciones listas para el informe final.
                    </p>
                    """,
                    unsafe_allow_html=True,
                )

            with col_i_btn:
                if st.button("Explicar métricas", key="btn_interpretar_ia", use_container_width=True):
                    # --- DEBO INTEGRAR ---
                    # Rol 4 (ia.py) me debe dar `crear_cliente(clave_api)` e
                    # `interpretar(cliente, decision_actual, metricas, acciones_limpieza, idioma_ia)`
                    # (que también devuelve `sugerencias` para las tarjetas de la pestaña Gráficos).
                    sugerencias_demo = []
                    if cols_categoricas and cols_numericas:
                        sugerencias_demo.append(
                            {
                                "especificacion": {
                                    "tipo": "barras",
                                    "x": cols_categoricas[0],
                                    "transformacion": "ninguna",
                                    "y": cols_numericas[0],
                                    "agregacion": "suma",
                                    "titulo": f"Total de {cols_numericas[0]} por {cols_categoricas[0]}",
                                },
                                "motivo": "Identifica qué categoría concentra el mayor volumen acumulado.",
                            }
                        )
                    if cols_numericas:
                        sugerencias_demo.append(
                            {
                                "especificacion": {
                                    "tipo": "histograma",
                                    "x": cols_numericas[0],
                                    "transformacion": "ninguna",
                                    "y": None,
                                    "agregacion": "ninguna",
                                    "titulo": f"Distribución de {cols_numericas[0]}",
                                },
                                "motivo": "Visualiza la dispersión y concentración de valores en la variable principal.",
                            }
                        )

                    st.session_state["interpretacion"] = {
                        "resumen": f"El dataset {nombre} cuenta con {len(df_trabajo):,} registros válidos bajo el perfil {perfil_elegido}.",
                        "hallazgos": [
                            {"texto": f"El análisis se calculó sobre {len(df_trabajo):,} filas limpias y {df_trabajo.shape[1]} columnas.", "metrica": "filas"},
                        ],
                        "advertencias": ["Revisar los valores atípicos detectados en Salud de los datos."],
                        "supuestos": ["Los filtros aplicados en Preparación delimitan el universo analizado."],
                        "siguiente_paso": "Revisar los gráficos generados y descargar el informe HTML.",
                        "sugerencias": sugerencias_demo,
                    }
                    st.rerun()

            interp = st.session_state.get("interpretacion")

            # Renderizado tipo hoja continua / Notion AI (sin cajas pesadas alrededor)
            if isinstance(interp, dict):
                hallazgos = interp.get("hallazgos", [])
                advertencias = interp.get("advertencias", [])
                siguiente = interp.get("siguiente_paso", "")

                items_hallazgos = "".join(
                    f'<li style="margin-bottom: 0.45rem; color: #374151; line-height: 1.55;">'
                    f'<strong style="color: #111111;">{h.get("metrica", "Métrica")}:</strong> {h.get("texto", "")}'
                    f"</li>"
                    for h in hallazgos
                )
                seccion_hallazgos = (
                    '<p style="margin: 1.15rem 0 0.45rem 0; font-size: 0.98rem; font-weight: 700; color: #111111;">'
                    "1. Hallazgos principales"
                    "</p>"
                    f'<ul style="margin: 0; padding-left: 1.25rem; font-size: 0.93rem;">{items_hallazgos}</ul>'
                    if items_hallazgos
                    else ""
                )

                items_adv = "".join(
                    f'<li style="margin-bottom: 0.4rem; color: #374151; line-height: 1.55;">{adv}</li>'
                    for adv in advertencias
                )
                if siguiente:
                    items_adv += (
                        f'<li style="margin-bottom: 0.2rem; color: #111111; line-height: 1.55;">'
                        f"<strong>Siguiente paso:</strong> {siguiente}</li>"
                    )

                seccion_consideraciones = (
                    '<p style="margin: 1.15rem 0 0.45rem 0; font-size: 0.98rem; font-weight: 700; color: #111111;">'
                    "2. Consideraciones y recomendación"
                    "</p>"
                    f'<ul style="margin: 0; padding-left: 1.25rem; font-size: 0.93rem;">{items_adv}</ul>'
                    if items_adv
                    else ""
                )

                html_chat_notion = (
                    '<div style="background-color: #FAFAFA; border: 1px solid #E5E7EB; border-radius: 20px; '
                    'padding: 1.35rem 1.6rem; margin-top: 1.15rem;">'
                    '<div style="display: flex; justify-content: space-between; align-items: center; '
                    'padding-bottom: 0.85rem; margin-bottom: 1.1rem; border-bottom: 1px solid #ECECEC;">'
                    '<span style="font-size: 0.84rem; font-weight: 600; color: #111111;">Análisis ejecutivo ▾</span>'
                    f'<span style="font-size: 0.78rem; color: #64748B;">{nombre}</span>'
                    "</div>"
                    '<div style="display: flex; justify-content: flex-end; margin-bottom: 1rem;">'
                    '<div style="background-color: #ECECEC; color: #111111; border-radius: 18px; '
                    'padding: 0.6rem 1.05rem; font-size: 0.9rem; font-weight: 500;">'
                    f"Explica los resultados principales de {nombre}"
                    "</div>"
                    "</div>"
                    '<div style="display: flex; flex-direction: column; gap: 5px; margin-bottom: 1rem; '
                    'font-size: 0.82rem; color: #64748B;">'
                    f"<div>✦ Analizado sobre <strong>{len(df_trabajo):,} registros</strong> · Perfil <strong>{perfil_elegido}</strong> &rsaquo;</div>"
                    f"<div>⌕ {len(cols_numericas)} variables numéricas y {len(cols_categoricas)} categóricas evaluadas &rsaquo;</div>"
                    "</div>"
                    f'<p style="margin: 0; font-size: 0.95rem; color: #111111; line-height: 1.65;">{interp.get("resumen", "")}</p>'
                    f"{seccion_hallazgos}"
                    f"{seccion_consideraciones}"
                    '<div style="margin-top: 1.25rem; padding: 0.65rem 0.95rem; background-color: #ffffff; '
                    'border: 1px solid #E5E7EB; border-radius: 14px; display: flex; justify-content: space-between; '
                    'align-items: center; font-size: 0.8rem; color: #64748B;">'
                    f'<span>@ Contexto activo: <strong style="color: #111111;">{nombre}</strong> ({df_trabajo.shape[0]:,} × {df_trabajo.shape[1]})</span>'
                    '<span>Listo para exportar en HTML</span>'
                    "</div>"
                    "</div>"
                )
            else:
                html_chat_notion = (
                    '<div style="background-color: #FAFAFA; border: 1px solid #E5E7EB; border-radius: 20px; '
                    'padding: 1.35rem 1.6rem; margin-top: 1.15rem;">'
                    '<div style="display: flex; justify-content: space-between; align-items: center; '
                    'padding-bottom: 0.85rem; margin-bottom: 1rem; border-bottom: 1px solid #ECECEC;">'
                    '<span style="font-size: 0.84rem; font-weight: 600; color: #111111;">Análisis ejecutivo ▾</span>'
                    f'<span style="font-size: 0.78rem; color: #64748B;">{nombre}</span>'
                    "</div>"
                    '<p style="margin: 0; font-size: 0.92rem; color: #64748B; line-height: 1.6;">'
                    f'Presiona <strong style="color: #111111;">Explicar métricas</strong> para generar la interpretación completa de '
                    f'<strong style="color: #111111;">{nombre}</strong> ({len(df_trabajo):,} registros) con hallazgos numerados y recomendaciones.'
                    "</p>"
                    "</div>"
                )

            st.markdown(html_chat_notion, unsafe_allow_html=True)

        # Tarjeta 2: Cierre de flujo y descarga del Informe HTML autocontenido
        with st.container(key="caja_cierre_html"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.25rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Exportar informe</h3>
                    <span style="
                        background-color: #864e5a96;
                        color: #ffffff;
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">HTML</span>
                </div>
                <p style="margin: 0 0 1rem 0; font-size: 0.88rem; color: #64748B;">
                    Descarga un archivo HTML autocontenido con las métricas, gráficos e interpretación ejecutiva de la sesión.
                </p>
                """,
                unsafe_allow_html=True,
            )

            todas_figuras = st.session_state.get("figuras", []) + st.session_state.get("figuras_pedidas", [])

            # --- DEBO INTEGRAR ---
            # Rol 1 (datos.py) me debe dar `crear_ficha(df_trabajo)`.
            # Rol 3 (graficos.py) me debe dar `generar_informe(nombre, ficha, decision_actual, metricas, acciones_limpieza, todas_figuras, interp_actual)`.
            # Por ahora usa `_generar_html_local(...)`:
            html_reporte = _generar_html_local(
                nombre_ds=nombre,
                df=df_trabajo,
                decision=decision_actual,
                interpretacion=st.session_state.get("interpretacion") if isinstance(st.session_state.get("interpretacion"), dict) else None,
                figuras=todas_figuras,
            )

            col_volver, col_exportar = st.columns(2, gap="medium")
            with col_volver:
                if st.button("← Ajustar limpieza o filtros", key="btn_volver_prep", use_container_width=True):
                    st.switch_page("pages/2_Preparacion.py")

            with col_exportar:
                st.download_button(
                    label="Descargar informe HTML",
                    data=html_reporte.encode("utf-8"),
                    file_name="informe_datalizer.html",
                    mime="text/html",
                    use_container_width=True,
                )