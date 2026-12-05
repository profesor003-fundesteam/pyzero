import html
import inspect

import streamlit as st
import pandas as pd
from matplotlib.figure import Figure

from datos import crear_ficha, detectar_tipos, nombre_descarga
from analisis import PERFILES, calcular_perfil, estadisticas_descriptivas, graficos_perfil
from graficos import (
    generar_codigo,
    generar_codigo_especial,
    generar_informe,
    graficar,
    graficos_especiales,
    validar_especificacion,
)
from ia import crear_cliente, interpretar, proponer_perfil, traducir_pedido


@st.cache_data(show_spinner=False)
def _tipos_cacheados(df: pd.DataFrame) -> dict[str, str]:
    return detectar_tipos(df)


@st.cache_data(show_spinner=False)
def _ficha_cacheada(df: pd.DataFrame) -> dict:
    return crear_ficha(df)


def _graficar_con_modo(df: pd.DataFrame, espec: dict, modo: str) -> Figure:
    """Pasa `modo` a graficos.graficar si la función ya acepta ese parámetro."""
    if "modo" in inspect.signature(graficar).parameters:
        return graficar(df, espec, modo=modo)
    return graficar(df, espec)


def _graficos_especiales_con_modo(perfil: str, metricas: dict, modo: str) -> list[Figure]:
    """Pasa `modo` a graficos.graficos_especiales si la función ya acepta ese parámetro."""
    if "modo" in inspect.signature(graficos_especiales).parameters:
        return graficos_especiales(perfil, metricas, modo=modo)
    return graficos_especiales(perfil, metricas)


def _resumen_metricas_sin_ia(
    perfil: str,
    metricas: dict,
    df_trabajo: pd.DataFrame,
    cols_numericas: list[str],
    cols_categoricas: list[str],
) -> dict:
    """Genera una estructura compatible con la tarjeta ejecutiva cuando no hay clave de Gemini."""
    hallazgos = []

    if perfil == "comercial" and "total" in metricas:
        ticket = metricas.get("ticket_promedio")
        hallazgos.append(
            {
                "metrica": "Total acumulado y ticket promedio",
                "texto": (
                    f"El monto total asciende a {metricas['total']:,.2f} en {len(df_trabajo):,} registros"
                    + (f", con un ticket promedio de {ticket:,.2f}." if ticket is not None else ".")
                ),
            }
        )
        pareto = metricas.get("pareto")
        if isinstance(pareto, pd.DataFrame) and not pareto.empty:
            lider = pareto.iloc[0]["grupo"]
            pct_lider = pareto.iloc[0]["porcentaje_acumulado"]
            hallazgos.append(
                {
                    "metrica": "Concentración (Pareto)",
                    "texto": (
                        f"«{lider}» lidera las ventas con el {pct_lider:.1f} % del total; "
                        f"{metricas.get('categorias_80', 0)} categoría(s) concentran el 80 % de los ingresos."
                    ),
                }
            )
    elif perfil == "temporal" and "serie" in metricas:
        serie_t = metricas["serie"]
        cambio = metricas.get("cambio_porcentual")
        val_max = metricas.get("maximo", {}).get("valor")
        val_min = metricas.get("minimo", {}).get("valor")
        hallazgos.append(
            {
                "metrica": "Evolución temporal",
                "texto": (
                    f"Se analizaron {len(serie_t):,} períodos (frecuencia {metricas.get('periodo', 'D')})"
                    + (f" con una variación acumulada de {cambio:+.2f} %." if cambio is not None else ".")
                ),
            }
        )
        if val_max is not None and val_min is not None:
            hallazgos.append(
                {
                    "metrica": "Rango entre períodos",
                    "texto": f"El valor por período osciló entre un mínimo de {val_min:,.2f} y un máximo de {val_max:,.2f}.",
                }
            )
    else:
        hallazgos.append(
            {
                "metrica": "Estructura del dataset",
                "texto": f"El conjunto activo contiene {len(df_trabajo):,} registros distribuidos en {len(cols_numericas)} variables numéricas y {len(cols_categoricas)} categóricas.",
            }
        )
        if cols_numericas:
            col_ej = cols_numericas[0]
            serie = df_trabajo[col_ej].dropna()
            if not serie.empty:
                hallazgos.append(
                    {
                        "metrica": f"Referencia en «{col_ej}»",
                        "texto": f"Presenta una media de {serie.mean():,.2f} y una mediana de {serie.median():,.2f}.",
                    }
                )

    return {
        "resumen": (
            f"Síntesis automática generada en modo local (sin clave de Gemini) sobre {len(df_trabajo):,} registros "
            f"bajo el perfil {perfil.capitalize()}."
        ),
        "hallazgos": hallazgos,
        "advertencias": [
            "Esta síntesis se calculó mediante reglas determinísticas sobre las métricas activas.",
        ],
        "siguiente_paso": "Ingresa una clave API de Gemini en la barra lateral si deseas obtener narrativa contextual y sugerencias personalizadas de gráficos.",
    }


# ---- SECCIÓN 1: VALIDACIÓN DE SESIÓN Y LECTURA DEL DATASET DE TRABAJO ----

if "df_trabajo" not in st.session_state or st.session_state["df_trabajo"] is None:
    st.warning("Primero elige y prepara un dataset antes de pasar al análisis.")
    if st.button("Volver a Inicio", type="primary"):
        st.switch_page("pages/1_Inicio.py")
    st.stop()

df_trabajo = st.session_state["df_trabajo"]
nombre = st.session_state.get("nombre_dataset", "Dataset")
nombre_html = html.escape(str(nombre))
# El código generado lee el CSV que se descarga en Preparación → «Filtrar y descargar»,
# así reproduce los mismos datos limpios y filtrados que se ven en la app.
archivo_codigo = f"{nombre_descarga(nombre)}.csv"
AVISO_CODIGO = (
    f"El código lee **{archivo_codigo}**: descárgalo en Preparación → «Filtrar y descargar» "
    "y guárdalo junto al script."
)
contexto_usuario = st.session_state.get("contexto", "")
acciones_limpieza = st.session_state.get("acciones", [])
filtros_activos = st.session_state.get("filtros", {})
clave_api = st.session_state.get("clave_api", "")
idioma_ia = st.session_state.get("idioma_ia", "es")
tema_actual = st.session_state.get("tema_activo") or getattr(getattr(st.context, "theme", None), "type", None) or "light"

if df_trabajo.empty:
    st.error("El dataset filtrado quedó sin filas. Ajusta los filtros en Preparación.")
    if st.button("Volver a Preparación", type="primary"):
        st.switch_page("pages/2_Preparacion.py")
    st.stop()

tipos_trabajo = _tipos_cacheados(df_trabajo)
ficha_trabajo = st.session_state.get("ficha") or _ficha_cacheada(df_trabajo)


# Contenedor principal con bordes redondeados que envuelve toda la pantalla
with st.container(key="lienzo_analisis"):

    # ---- SECCIÓN 2: ENCABEZADO PRINCIPAL Y PÍLDORA DE ESTADO ----

    decision_actual = st.session_state.get("decision") or {
        "perfil": "generico",
        "roles": {},
        "origen": "generico",
    }
    perfil_tag = decision_actual.get("perfil", "generico").upper()

    st.markdown(
        f"""
        <div style="margin-top: 0.25rem; margin-bottom: 2rem;">
            <h1 style="margin: 0 0 0.5rem 0; font-size: 2.5rem; font-weight: 600; color: var(--dl-texto);">
                Análisis y visualización
            </h1>
            <p style="margin: 0 0 0.85rem 0; font-size: 1.15rem; color: var(--dl-texto-sec);">
                Configura el perfil de análisis, consulta métricas clave, genera gráficos con su código y exporta el informe.
            </p>
            <div style="
                display: inline-flex;
                align-items: center;
                flex-wrap: wrap;
                gap: 10px;
                background-color: var(--dl-superficie);
                border: 1px solid var(--dl-borde);
                border-radius: 999px;
                padding: 6px 16px;
                font-size: 0.9rem;
                color: var(--dl-texto-sec);
                box-shadow: 0 2px 6px rgba(0, 0, 0, 0.03);
            ">
                <span style="
                    background-color: var(--dl-hero);
                    color: var(--dl-hero-texto);
                    font-weight: 600;
                    padding: 2px 10px;
                    border-radius: 999px;
                    font-size: 0.78rem;
                ">DATASET ANALIZADO</span>
                <strong style="color: var(--dl-texto);">{nombre_html}</strong>
                <span>•</span>
                <span>{df_trabajo.shape[0]:,} filas × {df_trabajo.shape[1]} columnas</span>
                <span>•</span>
                <span style="
                    background-color: var(--dl-superficie-2);
                    color: var(--dl-texto);
                    border: 1px solid var(--dl-borde);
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


    # ---- SECCIÓN 3: ESTILOS CSS GENERALES DE LA PÁGINA ----

    st.markdown(
        """
        <style>
        .st-key-lienzo_analisis {
            background: linear-gradient(145deg, var(--dl-fondo) 0%, var(--dl-superficie) 100%) !important;
            border: 1px solid var(--dl-borde) !important;
            border-radius: 28px !important;
            padding: 2rem 2.25rem !important;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.05) !important;
        }

        [data-testid="stTabs"] [role="tablist"] {
            display: flex !important;
            width: 100% !important;
            background-color: var(--dl-superficie-2) !important;
            border-radius: 999px !important;
            padding: 6px 20px !important;
            gap: 24px !important;
            border: 1px solid var(--dl-borde) !important;
            margin-bottom: 1.5rem !important;
            align-items: center !important;
        }

        [data-testid="stTabs"] [data-baseweb="tab-border"] {
            display: none !important;
        }

        [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
            background-color: var(--dl-primario) !important;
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
            color: var(--dl-texto-sec) !important;
            font-weight: 500 !important;
            font-size: 0.92rem !important;
            margin: 0 !important;
            transition: color 0.2s ease !important;
        }

        [data-testid="stTabs"] button[role="tab"]:hover p,
        [data-testid="stTabs"] div[data-testid="stTab"]:hover p {
            color: var(--dl-primario) !important;
        }

        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] p,
        [data-testid="stTabs"] div[data-testid="stTab"][aria-selected="true"] p {
            color: var(--dl-texto) !important;
            font-weight: 700 !important;
        }

        .st-key-caja_perfil_compacto,
        .st-key-caja_kpis,
        .st-key-caja_estadisticas,
        .st-key-caja_interpretacion_ia,
        .st-key-caja_graficos_perfil,
        .st-key-caja_sugerencias_ia,
        .st-key-caja_selector_manual,
        .st-key-caja_chatbot_pedidos,
        .st-key-caja_cierre_html {
            background-color: var(--dl-superficie) !important;
            border: 1px solid var(--dl-borde) !important;
            border-radius: 24px !important;
            padding: 1.5rem 1.75rem !important;
            margin-bottom: 1.25rem !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03) !important;
        }

        div[data-testid="stMetric"] {
            background-color: var(--dl-superficie-2) !important;
            border: 1px solid var(--dl-borde) !important;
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
            color: var(--dl-texto-sec) !important;
            font-weight: 600 !important;
            font-size: 0.92rem !important;
            text-align: center !important;
            justify-content: center !important;
            width: 100% !important;
        }

        div[data-testid="stMetric"] [data-testid="stMetricValue"],
        div[data-testid="stMetric"] [data-testid="stMetricValue"] div {
            color: var(--dl-texto) !important;
            font-weight: 800 !important;
            font-size: 2.1rem !important;
            justify-content: center !important;
            text-align: center !important;
            width: 100% !important;
        }

        div[data-testid="stTable"] {
            border: none !important;
            border-radius: 16px !important;
            overflow-x: auto !important;
            background-color: var(--dl-superficie) !important;
        }

        div[data-testid="stTable"] table {
            width: 100% !important;
            border-collapse: separate !important;
            border-spacing: 0 !important;
            background-color: var(--dl-superficie) !important;
            margin: 0 !important;
        }

        div[data-testid="stTable"] thead th {
            background-color: var(--dl-superficie-2) !important;
            color: var(--dl-texto-sec) !important;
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
            background-color: var(--dl-superficie) !important;
            color: var(--dl-texto) !important;
            font-size: 0.88rem !important;
            padding: 13px 16px !important;
            border-bottom: 1px solid var(--dl-borde) !important;
            border-left: none !important;
            border-right: none !important;
            text-align: left !important;
        }

        div[data-testid="stTable"] tbody tr:last-child td,
        div[data-testid="stTable"] tbody tr:last-child th {
            border-bottom: none !important;
        }

        .st-key-ventana_chat {
            background-color: var(--dl-superficie-2) !important;
            border: 1px solid var(--dl-borde) !important;
            border-radius: 20px !important;
            padding: 1.25rem !important;
        }

        .st-key-barra_escribir_chat [data-testid="stForm"] {
            background-color: var(--dl-superficie) !important;
            border: 1px solid var(--dl-borde) !important;
            border-radius: 999px !important;
            padding: 6px 10px 6px 18px !important;
            margin-top: 0.75rem !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.02) !important;
        }

        .st-key-barra_escribir_chat input {
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            color: var(--dl-texto) !important;
            font-size: 0.92rem !important;
        }

        .st-key-caja_perfil_compacto div[data-testid="stButton"] button,
        .st-key-caja_interpretacion_ia div[data-testid="stButton"] button,
        .st-key-caja_sugerencias_ia div[data-testid="stButton"] button,
        .st-key-caja_selector_manual div[data-testid="stButton"] button,
        .st-key-caja_chatbot_pedidos div[data-testid="stFormSubmitButton"] button,
        .st-key-caja_cierre_html div[data-testid="stDownloadButton"] button,
        .st-key-caja_cierre_html a {
            background-color: var(--dl-primario) !important;
            color: var(--dl-sobre-primario) !important;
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

        .st-key-caja_perfil_compacto div[data-testid="stButton"] button p,
        .st-key-caja_interpretacion_ia div[data-testid="stButton"] button p,
        .st-key-caja_sugerencias_ia div[data-testid="stButton"] button p,
        .st-key-caja_selector_manual div[data-testid="stButton"] button p,
        .st-key-caja_chatbot_pedidos div[data-testid="stFormSubmitButton"] button p,
        .st-key-caja_cierre_html div[data-testid="stDownloadButton"] button p,
        .st-key-caja_cierre_html a p {
            color: var(--dl-sobre-primario) !important;
        }

        .st-key-caja_chatbot_pedidos div[data-testid="stButton"] button,
        .st-key-caja_cierre_html div[data-testid="stButton"] button {
            background-color: var(--dl-superficie-2) !important;
            color: var(--dl-texto) !important;
            border: 1px solid var(--dl-borde) !important;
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

        .st-key-caja_chatbot_pedidos div[data-testid="stButton"] button p,
        .st-key-caja_cierre_html div[data-testid="stButton"] button p {
            color: var(--dl-texto) !important;
        }

        .st-key-lienzo_analisis [role="group"][data-rac] {
            min-height: 52px !important;
            height: 52px !important;
            border-radius: 14px !important;
            border-color: var(--dl-borde) !important;
            background-color: var(--dl-superficie) !important;
            padding-left: 6px !important;
            padding-right: 6px !important;
            align-items: center !important;
        }

        .st-key-lienzo_analisis [role="group"][data-rac] input[role="combobox"] {
            min-height: 48px !important;
            height: 48px !important;
            font-size: 0.95rem !important;
            color: var(--dl-texto) !important;
        }

        .st-key-lienzo_analisis [role="group"][data-rac] button[aria-label="Open"] {
            height: 48px !important;
            background-color: transparent !important;
            color: var(--dl-texto-sec) !important;
        }

        div[class*="st-key-tarjeta_sug_"] {
            background-color: var(--dl-superficie-2) !important;
            border: 1px solid var(--dl-borde) !important;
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

        .st-key-lienzo_analisis details {
            background-color: var(--dl-superficie) !important;
            border: 1px solid var(--dl-borde) !important;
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
            background-color: var(--dl-superficie) !important;
            color: var(--dl-texto) !important;
            list-style: none !important;
        }

        .st-key-lienzo_analisis details > summary:hover {
            background-color: var(--dl-superficie-2) !important;
        }

        .st-key-lienzo_analisis details > summary span {
            display: flex !important;
            align-items: center !important;
            gap: 8px !important;
        }

        .st-key-lienzo_analisis details > summary p {
            color: var(--dl-texto) !important;
            font-weight: 600 !important;
            font-size: 0.94rem !important;
            margin: 0 !important;
        }

        .st-key-lienzo_analisis details [data-testid="stExpanderDetails"] {
            padding: 0.75rem 1rem 1rem 1rem !important;
            border-top: 1px solid var(--dl-borde) !important;
            background-color: var(--dl-superficie) !important;
        }

        .st-key-lienzo_analisis details [data-testid="stCode"] {
            border-radius: 12px !important;
            border: 1px solid var(--dl-borde) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


    # ---- SECCIÓN 4: NAVEGACIÓN INTERNA POR LAS 3 PESTAÑAS ----

    tab_resumen, tab_graficos, tab_cierre = st.tabs(
        [
            "Resumen y métricas",
            "Gráficos y asistente visual",
            "Conclusiones e Informe",
        ]
    )

    cols_todas = df_trabajo.columns.tolist()
    cols_numericas = [c for c, t in tipos_trabajo.items() if t == "numerica"]
    cols_categoricas = [c for c, t in tipos_trabajo.items() if t == "categorica"]


    # --- PESTAÑA 1: RESUMEN Y MÉTRICAS ---
    with tab_resumen:
        # Tarjeta 1: Configuración compacta del perfil y asignación de roles
        with st.container(key="caja_perfil_compacto"):
            col_p_tit, col_p_ia = st.columns([3.2, 1.2], vertical_alignment="center")
            with col_p_tit:
                st.markdown(
                    """
                    <div style="display: flex; align-items: center; gap: 0.5rem;">
                        <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Perfil de análisis y roles</h3>
                        <span style="
                            background-color: var(--dl-chip);
                            color: var(--dl-chip-texto);
                            border-radius: 999px;
                            padding: 0.1rem 0.65rem;
                            font-size: 0.75rem;
                            font-weight: 700;
                        ">DOMINIO</span>
                    </div>
                    <p style="margin: 0.2rem 0 0.75rem 0; font-size: 0.88rem; color: var(--dl-texto-sec);">
                        Selecciona el enfoque de tu archivo (general, temporal o comercial) y asigna las columnas clave, o deja que Gemini las detecte.
                    </p>
                    """,
                    unsafe_allow_html=True,
                )

            with col_p_ia:
                if st.button("Proponer con IA", key="btn_proponer_perfil", use_container_width=True):
                    with st.spinner("Consultando perfil con Gemini..."):
                        cliente_ia = crear_cliente(clave_api)
                        decision_ia = proponer_perfil(cliente_ia, ficha_trabajo, contexto_usuario)
                    st.session_state["decision"] = decision_ia
                    st.session_state["interpretacion"] = None
                    for clave_rol in [k for k in st.session_state if str(k).startswith("sel_rol_")]:
                        del st.session_state[clave_rol]
                    st.rerun()

            opciones_perfil = list(PERFILES.keys())
            perfil_previo = decision_actual.get("perfil", "generico")
            idx_perfil = opciones_perfil.index(perfil_previo) if perfil_previo in opciones_perfil else 0
            perfil_elegido = st.selectbox(
                "Perfil activo",
                options=opciones_perfil,
                index=idx_perfil,
                format_func=lambda x: {
                    "generico": "Genérico (Resumen general de cualquier tabla)",
                    "temporal": "Temporal (Evolución por fechas o períodos)",
                    "comercial": "Comercial (Ventas, productos top y días clave)",
                }.get(x, x.capitalize()),
            )

            roles_definidos = PERFILES[perfil_elegido]["roles"]
            roles_confirmados = {}

            if roles_definidos:
                cols_roles = st.columns(len(roles_definidos))
                roles_previos = decision_actual.get("roles", {})
                for idx, (nombre_rol, meta_rol) in enumerate(roles_definidos.items()):
                    with cols_roles[idx]:
                        etiqueta_req = "Obligatorio" if meta_rol["obligatorio"] else "Opcional"
                        tipo_esperado = meta_rol["tipo"]
                        candidatas = [c for c, t in tipos_trabajo.items() if t == tipo_esperado]
                        if not candidatas and meta_rol["obligatorio"]:
                            st.markdown(f"**{nombre_rol}** ({etiqueta_req})")
                            st.caption(f"No hay columnas de tipo «{tipo_esperado}». Este perfil no aplica a este dataset.")
                            continue
                        opciones_col = candidatas if meta_rol["obligatorio"] else ["(Ninguna)"] + candidatas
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

            origen_actual = (
                "usuario"
                if (perfil_elegido != perfil_previo or roles_confirmados != decision_actual.get("roles", {}))
                else decision_actual.get("origen", "usuario")
            )
            st.session_state["decision"] = {
                "perfil": perfil_elegido,
                "roles": roles_confirmados,
                "origen": origen_actual,
                "confianza": decision_actual.get("confianza", 1.0),
                "justificacion": decision_actual.get("justificacion", ""),
            }
            if perfil_elegido != perfil_previo:
                st.rerun()

            # Si cambian el perfil, los roles o los datos, la interpretación anterior ya no aplica.
            firma_actual = repr((
                perfil_elegido,
                sorted(roles_confirmados.items()),
                df_trabajo.shape,
                filtros_activos,
                len(acciones_limpieza),
            ))
            if (
                st.session_state.get("interpretacion") is not None
                and st.session_state.get("firma_interpretacion") != firma_actual
            ):
                st.session_state["interpretacion"] = None
                st.session_state["error_interp_ia"] = None
                st.info("Cambiaste el perfil, los roles o los datos: vuelve a pulsar «Explicar métricas» en Conclusiones.")

            if decision_actual.get("justificacion"):
                st.caption(f"**Motivo:** {decision_actual['justificacion']}")

            with st.expander("¿No sabes cuál perfil elegir? Ver guía rápida para tu negocio"):
                st.markdown(
                    """
                    El **perfil** le indica a DataLizer qué preguntas clave debe responder sobre tu archivo:

- **Comercial (Ideal para ventas, facturación y clientes):**  
                      Úsalo si tienes una columna de **dinero o ventas**, una **fecha** y una **categoría** (productos, sucursales, vendedores).  
                      *¿Qué incluye?* Total vendido, ticket promedio, qué pocos productos generan el **80 % de tus ingresos** (Pareto) y qué días de la semana vendes más.

- **Temporal (Ideal para evolución mes a mes o día a día):**  
                      Úsalo si quieres ver cómo sube o baja un indicador en el tiempo (gastos, visitas, producción, inventario) usando una **fecha** y un **valor numérico**.  
                      *¿Qué incluye?* Crecimiento o caída porcentual, el mejor y peor período, y la tendencia suavizada (sin picos aislados).

- **Genérico (Ideal para cualquier tabla o encuesta):**  
                      Úsalo si tu archivo no tiene fechas o no es de ventas (por ejemplo: encuestas de satisfacción, inventario estático, listados de personal o calificaciones).  
                      *¿Qué incluye?* Promedios, mínimos, máximos, distribución de valores y relación entre columnas numéricas.
                    """
                )

        # Tarjeta 2: Panorama general (KPIs reales calculados por Rol 2)
        with st.container(key="caja_kpis"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.85rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Panorama general</h3>
                    <span style="
                        background-color: var(--dl-chip);
                        color: var(--dl-chip-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">MÉTRICAS CLAVE</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            error_perfil = None
            try:
                metricas = calcular_perfil(df_trabajo, perfil_elegido, roles_confirmados)
            except ValueError as err:
                error_perfil = str(err)
                metricas = calcular_perfil(df_trabajo, "generico", {})

            st.session_state["metricas"] = metricas

            if error_perfil:
                st.warning(f"Configuración de roles incompleta ({error_perfil}). Mostrando métricas genéricas.")

            if perfil_elegido == "comercial" and "total" in metricas:
                ticket = metricas.get("ticket_promedio")
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Total acumulado", f"{metricas['total']:,.2f}")
                c2.metric("Ticket promedio", f"{ticket:,.2f}" if ticket is not None else "N/D")
                c3.metric("Categorías (80 % Pareto)", f"{metricas.get('categorias_80', 0):,}")
                c4.metric("Registros analizados", f"{len(df_trabajo):,}")
            elif perfil_elegido == "temporal" and "serie" in metricas:
                serie_t = metricas["serie"]
                cambio = metricas.get("cambio_porcentual")
                val_max = metricas.get("maximo", {}).get("valor")
                val_min = metricas.get("minimo", {}).get("valor")
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Períodos analizados", f"{len(serie_t):,}")
                c2.metric("Cambio porcentual", f"{cambio:+.2f} %" if cambio is not None else "N/D")
                c3.metric("Máximo por período", f"{val_max:,.2f}" if val_max is not None else "N/D")
                c4.metric("Mínimo por período", f"{val_min:,.2f}" if val_min is not None else "N/D")
            else:
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Registros", f"{len(df_trabajo):,}")
                c2.metric("Vars. numéricas", len(cols_numericas))
                c3.metric("Vars. categóricas", len(cols_categoricas))
                c4.metric("Perfil activo", perfil_elegido.capitalize())

            # Tablas complementarias propias del perfil si existen en las métricas
            if perfil_elegido == "comercial" and isinstance(metricas.get("pareto"), pd.DataFrame) and not metricas["pareto"].empty:
                with st.expander("Ver desglose de Pareto por categoría"):
                    st.table(metricas["pareto"].head(15).round(2))
            elif perfil_elegido == "temporal" and isinstance(metricas.get("serie"), pd.DataFrame) and not metricas["serie"].empty:
                with st.expander("Ver serie agregada y media móvil"):
                    st.table(metricas["serie"].tail(15).round(2))

        # Tarjeta 3: Estadística descriptiva (usa `estadisticas_descriptivas` oficial de Rol 2)
        with st.container(key="caja_estadisticas"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Estadísticas descriptivas</h3>
                    <span style="
                        background-color: var(--dl-chip);
                        color: var(--dl-chip-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 600;
                    ">DISTRIBUCIÓN</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            resumen_num = estadisticas_descriptivas(df_trabajo).round(2)
            if not resumen_num.empty:
                st.table(resumen_num)
            else:
                st.info("No hay columnas numéricas disponibles para calcular estadísticas descriptivas.")


    # --- PESTAÑA 2: GRÁFICOS Y ASISTENTE VISUAL ---
    with tab_graficos:
        # Tarjeta 1: Gráficos fijos y especiales del perfil activo
        with st.container(key="caja_graficos_perfil"):
            st.markdown(
                f"""
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.35rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Gráficos del perfil ({perfil_elegido.capitalize()})</h3>
                    <span style="
                        background-color: var(--dl-chip);
                        color: var(--dl-chip-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">AUTOMÁTICO</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.caption("Visualizaciones generadas automáticamente según el perfil activo, con su código reproducible en Python.")

            figuras_perfil: list[tuple[str, Figure] | Figure] = []

            if error_perfil:
                st.info("Asigna las columnas obligatorias en «Resumen y métricas» para ver los gráficos especializados del perfil.")
            else:
                especs_perfil = graficos_perfil(df_trabajo, perfil_elegido, roles_confirmados)
                if especs_perfil:
                    for inicio in range(0, len(especs_perfil), 2):
                        fila_especs = especs_perfil[inicio : inicio + 2]
                        cols_g = st.columns(len(fila_especs), gap="large")
                        for idx_col, espec_p in enumerate(fila_especs):
                            with cols_g[idx_col]:
                                errores_p = validar_especificacion(espec_p, tipos_trabajo)
                                if errores_p:
                                    st.warning(errores_p[0])
                                    continue
                                try:
                                    fig_p = _graficar_con_modo(df_trabajo, espec_p, tema_actual)
                                    st.pyplot(fig_p)
                                    titulo_p = espec_p.get("titulo") or f"Gráfico {inicio + idx_col + 1}"
                                    figuras_perfil.append((titulo_p, fig_p))
                                    with st.expander("Ver código fuente"):
                                        st.caption(AVISO_CODIGO)
                                        st.code(generar_codigo(espec_p, archivo_codigo), language="python")
                                except ValueError as err:
                                    st.warning(str(err))

                # Visualizaciones especiales calculadas sobre las métricas del perfil (Rol 3)
                figs_esp = _graficos_especiales_con_modo(perfil_elegido, metricas, tema_actual)
                if figs_esp:
                    st.markdown("<div style='margin-top: 0.75rem;'></div>", unsafe_allow_html=True)
                    cols_esp = st.columns(len(figs_esp), gap="large")
                    codigo_esp = generar_codigo_especial(perfil_elegido, roles_confirmados, archivo_codigo)
                    for idx_esp, fig_e in enumerate(figs_esp):
                        with cols_esp[idx_esp]:
                            st.pyplot(fig_e)
                            figuras_perfil.append((f"Visualización especializada ({perfil_elegido})", fig_e))
                            if codigo_esp:
                                with st.expander("Ver código fuente"):
                                    st.caption(AVISO_CODIGO)
                                    st.code(codigo_esp, language="python")

            st.session_state["figuras"] = figuras_perfil
            figuras_pedidas: list[tuple[str, Figure]] = []

        # Tarjeta 2: Sugerencias de la IA + Selector manual + Código reproducible
        with st.container(key="caja_selector_manual"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.25rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Constructor manual y sugerencias</h3>
                    <span style="
                        background-color: var(--dl-chip);
                        color: var(--dl-chip-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">A MEDIDA</span>
                </div>
                <p style="margin: 0 0 1.15rem 0; font-size: 0.88rem; color: var(--dl-texto-sec);">
                    Ejecuta las recomendaciones de la IA o configura un gráfico personalizado seleccionando tipo, ejes y agregación.
                </p>
                """,
                unsafe_allow_html=True,
            )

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
                                        background-color: var(--dl-superficie);
                                        color: var(--dl-texto);
                                        border: 1px solid var(--dl-borde);
                                        border-radius: 999px;
                                        padding: 3px 11px;
                                        font-size: 0.72rem;
                                        font-weight: 700;
                                        letter-spacing: 0.03em;
                                    ">SUGERENCIA IA · {tipo_badge}</span>
                                    <h4 style="margin: 0.65rem 0 0.4rem 0; font-size: 1.1rem; font-weight: 800; color: var(--dl-texto); line-height: 1.25;">
                                        {html.escape(str(espec_s.get('titulo', '')))}
                                    </h4>
                                    <p style="margin: 0; font-size: 0.85rem; color: var(--dl-texto-sec); font-weight: 500; line-height: 1.45;">
                                        {html.escape(str(sug.get('motivo', '')))}
                                    </p>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                            c_izq, c_centro, c_der = st.columns([1, 2.2, 1])
                            with c_centro:
                                if st.button("Generar gráfico", key=f"btn_sug_{idx}", use_container_width=True):
                                    st.session_state["espec_explorada"] = espec_s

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

            with st.expander("¿Qué gráfico me conviene? Guía rápida de lectura"):
                st.markdown(
                    """
- **Barras:** Para **comparar grupos** entre sí (ej. *ventas por producto*, *gastos por sucursal* o *clientes por ciudad*).
- **Línea:** Para ver **cómo cambia algo en el tiempo** (ej. *ingresos por mes* o *pedidos por día de la semana*).
- **Histograma:** Para ver **en qué rango se concentra la mayoría** de tus datos (ej. *si la mayoría de tus clientes compra entre $10 y $30*).
- **Dispersión:** Para descubrir si **dos números tienen relación** entre sí (ej. *si a mayor descuento se venden más unidades*).
- **Diagrama de caja (Boxplot):** Para detectar **valores fuera de lo normal** o comparar qué tan estables son tus ventas entre distintas categorías.
                    """
                )

            espec_activa = st.session_state.get("espec_explorada")
            if espec_activa and espec_activa.get("x") not in df_trabajo.columns:
                st.session_state["espec_explorada"] = None
                espec_activa = None

            if espec_activa:
                st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)
                errores_espec = validar_especificacion(espec_activa, tipos_trabajo)
                if errores_espec:
                    st.error(f"Configuración incompatible: {errores_espec[0]}")
                else:
                    try:
                        fig_custom = _graficar_con_modo(df_trabajo, espec_activa, tema_actual)
                        st.pyplot(fig_custom)
                        titulo_custom = espec_activa.get("titulo") or "Gráfico personalizado"
                        figuras_pedidas.append((titulo_custom, fig_custom))

                        with st.expander("Ver código fuente", expanded=True):
                            st.caption(AVISO_CODIGO)
                            st.code(generar_codigo(espec_activa, archivo_codigo), language="python")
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
                            background-color: var(--dl-acento);
                            border-radius: 50%;
                            display: inline-block;
                        "></span>
                        <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Asistente de gráficos con IA</h3>
                        <span style="
                            background-color: var(--dl-chip);
                            color: var(--dl-chip-texto);
                            border-radius: 999px;
                            padding: 0.1rem 0.65rem;
                            font-size: 0.75rem;
                            font-weight: 700;
                        ">GEMINI</span>
                    </div>
                    <p style="margin: 0 0 0.75rem 0; font-size: 0.88rem; color: var(--dl-texto-sec);">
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
                    f"Dataset activo: <strong>{nombre_html}</strong> ({df_trabajo.shape[0]:,} filas × {df_trabajo.shape[1]} columnas). "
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
                                    background-color: var(--dl-primario);
                                    color: var(--dl-sobre-primario);
                                    font-weight: 700;
                                    font-size: 0.78rem;
                                    display: flex;
                                    align-items: center;
                                    justify-content: center;
                                ">IA</div>
                                <div style="
                                    background-color: var(--dl-superficie);
                                    border: 1px solid var(--dl-borde);
                                    border-radius: 4px 18px 18px 18px;
                                    padding: 0.8rem 1.05rem;
                                    max-width: 82%;
                                    color: var(--dl-texto);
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
                                    background-color: var(--dl-chip);
                                    color: var(--dl-chip-texto);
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
                st.session_state["chat_analisis"].append({"role": "user", "content": html.escape(texto_limpio)})

                cliente_ia = crear_cliente(clave_api)
                if cliente_ia is None:
                    respuesta_ia = (
                        "Configura tu clave de Gemini en la barra lateral para traducir pedidos en lenguaje natural. "
                        "Mientras tanto, puedes construir cualquier gráfico desde el <strong>Constructor manual</strong> de arriba."
                    )
                else:
                    with st.spinner("Traduciendo pedido..."):
                        traduccion = traducir_pedido(cliente_ia, texto_limpio, ficha_trabajo)

                    if traduccion is None:
                        respuesta_ia = (
                            "No se pudo interpretar el pedido en este momento. Intenta reformularlo indicando "
                            "las columnas y el tipo de gráfico (barras, línea, histograma, dispersión o boxplot)."
                        )
                    elif traduccion.get("especificacion"):
                        espec_chat = traduccion["especificacion"]
                        errores_validacion = validar_especificacion(espec_chat, tipos_trabajo)
                        if errores_validacion:
                            st.session_state["espec_chat"] = None
                            respuesta_ia = f"La propuesta no es compatible con los tipos de columna: {html.escape(errores_validacion[0])}"
                        else:
                            st.session_state["espec_chat"] = espec_chat
                            respuesta_ia = f"Gráfico generado: <strong>{html.escape(str(espec_chat.get('titulo') or texto_limpio))}</strong>. Se muestra debajo con su código reproducible."
                    else:
                        st.session_state["espec_chat"] = None
                        respuesta_ia = html.escape(traduccion.get("aclaracion") or "") or "Necesito un poco más de detalle sobre qué columnas deseas graficar."

                st.session_state["chat_analisis"].append({"role": "assistant", "content": respuesta_ia})
                st.rerun()

            espec_desde_chat = st.session_state.get("espec_chat")
            if espec_desde_chat:
                st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)
                errores_chat = validar_especificacion(espec_desde_chat, tipos_trabajo)
                if errores_chat:
                    st.error(errores_chat[0])
                else:
                    try:
                        fig_chat = _graficar_con_modo(df_trabajo, espec_desde_chat, tema_actual)
                        st.pyplot(fig_chat)
                        titulo_chat = espec_desde_chat.get("titulo") or "Gráfico solicitado"
                        figuras_pedidas.append((titulo_chat, fig_chat))
                        with st.expander("Ver código fuente", expanded=True):
                            st.caption(AVISO_CODIGO)
                            st.code(generar_codigo(espec_desde_chat, archivo_codigo), language="python")
                    except ValueError as err:
                        st.error(f"No se pudo dibujar el gráfico: {err}")


    st.session_state["figuras_pedidas"] = figuras_pedidas

    # --- PESTAÑA 3: CONCLUSIONES E INFORME ---
    with tab_cierre:
        with st.container(key="caja_interpretacion_ia"):
            col_i_tit, col_i_btn = st.columns([3.2, 1.2], vertical_alignment="center")
            with col_i_tit:
                st.markdown(
                    """
                    <div style="display: flex; align-items: center; gap: 0.5rem;">
                        <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Interpretación ejecutiva</h3>
                        <span style="
                            background-color: var(--dl-chip);
                            color: var(--dl-chip-texto);
                            border-radius: 999px;
                            padding: 0.1rem 0.65rem;
                            font-size: 0.75rem;
                            font-weight: 700;
                        ">GEMINI</span>
                    </div>
                    <p style="margin: 0.2rem 0 0 0; font-size: 0.88rem; color: var(--dl-texto-sec);">
                        Síntesis narrativa de las métricas, hallazgos principales y recomendaciones listas para el informe final.
                    </p>
                    """,
                    unsafe_allow_html=True,
                )

            with col_i_btn:
                if st.button("Explicar métricas", key="btn_explicar_metricas", use_container_width=True):
                    st.session_state["firma_interpretacion"] = firma_actual
                    clave = st.session_state.get("clave_api", "").strip()
                    if not clave:
                        st.session_state["interpretacion"] = _resumen_metricas_sin_ia(
                            perfil_elegido,
                            metricas,
                            df_trabajo,
                            cols_numericas,
                            cols_categoricas,
                        )
                        st.session_state["error_interp_ia"] = None
                    else:
                        with st.spinner("Analizando métricas con Gemini..."):
                            try:
                                cliente_ia = crear_cliente(clave)
                                resultado_ia = interpretar(
                                    cliente_ia,
                                    st.session_state["decision"],
                                    metricas,
                                    acciones_limpieza,
                                    idioma_ia,
                                )
                                if isinstance(resultado_ia, dict) and resultado_ia.get("resumen"):
                                    st.session_state["interpretacion"] = resultado_ia
                                    st.session_state["error_interp_ia"] = None
                                else:
                                    st.session_state["error_interp_ia"] = (
                                        "Gemini no devolvió una respuesta válida. Verifica tu clave API o el modelo configurado en ia.py."
                                    )
                            except Exception as err:
                                st.session_state["error_interp_ia"] = f"Error al consultar Gemini: {err}"
                    st.rerun()

            if st.session_state.get("error_interp_ia"):
                st.error(st.session_state["error_interp_ia"])

            interp = st.session_state.get("interpretacion")

            if isinstance(interp, dict):
                hallazgos = interp.get("hallazgos", [])
                advertencias = interp.get("advertencias", [])
                siguiente = interp.get("siguiente_paso", "")

                items_hallazgos = "".join(
                    f'<li style="margin-bottom: 0.45rem; color: var(--dl-texto-sec); line-height: 1.55;">'
                    f'<strong style="color: var(--dl-texto);">{html.escape(str(h.get("metrica", "Métrica")))}:</strong> {html.escape(str(h.get("texto", "")))}'
                    f"</li>"
                    for h in hallazgos
                )
                seccion_hallazgos = (
                    '<p style="margin: 1.15rem 0 0.45rem 0; font-size: 0.98rem; font-weight: 700; color: var(--dl-texto);">'
                    "1. Hallazgos principales"
                    "</p>"
                    f'<ul style="margin: 0; padding-left: 1.25rem; font-size: 0.93rem;">{items_hallazgos}</ul>'
                    if items_hallazgos
                    else ""
                )

                items_adv = "".join(
                    f'<li style="margin-bottom: 0.4rem; color: var(--dl-texto-sec); line-height: 1.55;">{html.escape(str(adv))}</li>'
                    for adv in advertencias
                )
                if siguiente:
                    items_adv += (
                        f'<li style="margin-bottom: 0.2rem; color: var(--dl-texto); line-height: 1.55;">'
                        f"<strong>Siguiente paso:</strong> {html.escape(str(siguiente))}</li>"
                    )

                seccion_consideraciones = (
                    '<p style="margin: 1.15rem 0 0.45rem 0; font-size: 0.98rem; font-weight: 700; color: var(--dl-texto);">'
                    "2. Consideraciones y recomendación"
                    "</p>"
                    f'<ul style="margin: 0; padding-left: 1.25rem; font-size: 0.93rem;">{items_adv}</ul>'
                    if items_adv
                    else ""
                )

                html_chat_notion = (
                    '<div style="background-color: var(--dl-superficie-2); border: 1px solid var(--dl-borde); border-radius: 20px; '
                    'padding: 1.35rem 1.6rem; margin-top: 1.15rem;">'
                    '<div style="display: flex; justify-content: space-between; align-items: center; '
                    'padding-bottom: 0.85rem; margin-bottom: 1.1rem; border-bottom: 1px solid var(--dl-borde);">'
                    '<span style="font-size: 0.84rem; font-weight: 600; color: var(--dl-texto);">Análisis ejecutivo ▾</span>'
                    f'<span style="font-size: 0.78rem; color: var(--dl-texto-sec);">{nombre_html}</span>'
                    "</div>"
                    '<div style="display: flex; justify-content: flex-end; margin-bottom: 1rem;">'
                    '<div style="background-color: var(--dl-chip); color: var(--dl-chip-texto); border-radius: 18px; '
                    'padding: 0.6rem 1.05rem; font-size: 0.9rem; font-weight: 500;">'
                    f"Explica los resultados principales de {nombre_html}"
                    "</div>"
                    "</div>"
                    '<div style="display: flex; flex-direction: column; gap: 5px; margin-bottom: 1rem; '
                    'font-size: 0.82rem; color: var(--dl-texto-sec);">'
                    f"<div>✦ Analizado sobre <strong>{len(df_trabajo):,} registros</strong> · Perfil <strong>{perfil_elegido}</strong> &rsaquo;</div>"
                    f"<div>⌕ {len(cols_numericas)} variables numéricas y {len(cols_categoricas)} categóricas evaluadas &rsaquo;</div>"
                    "</div>"
                    f'<p style="margin: 0; font-size: 0.95rem; color: var(--dl-texto); line-height: 1.65;">{html.escape(str(interp.get("resumen", "")))}</p>'
                    f"{seccion_hallazgos}"
                    f"{seccion_consideraciones}"
                    '<div style="margin-top: 1.25rem; padding: 0.65rem 0.95rem; background-color: var(--dl-superficie); '
                    'border: 1px solid var(--dl-borde); border-radius: 14px; display: flex; justify-content: space-between; '
                    'align-items: center; font-size: 0.8rem; color: var(--dl-texto-sec);">'
                    f'<span>@ Contexto activo: <strong style="color: var(--dl-texto);">{nombre_html}</strong> ({df_trabajo.shape[0]:,} × {df_trabajo.shape[1]})</span>'
                    '<span>Listo para exportar en HTML</span>'
                    "</div>"
                    "</div>"
                )
            else:
                html_chat_notion = (
                    '<div style="background-color: var(--dl-superficie-2); border: 1px solid var(--dl-borde); border-radius: 20px; '
                    'padding: 1.35rem 1.6rem; margin-top: 1.15rem;">'
                    '<div style="display: flex; justify-content: space-between; align-items: center; '
                    'padding-bottom: 0.85rem; margin-bottom: 1rem; border-bottom: 1px solid var(--dl-borde);">'
                    '<span style="font-size: 0.84rem; font-weight: 600; color: var(--dl-texto);">Análisis ejecutivo ▾</span>'
                    f'<span style="font-size: 0.78rem; color: var(--dl-texto-sec);">{nombre_html}</span>'
                    "</div>"
                    '<p style="margin: 0; font-size: 0.92rem; color: var(--dl-texto-sec); line-height: 1.6;">'
                    f'Presiona <strong style="color: var(--dl-texto);">Explicar métricas</strong> para generar la interpretación completa de '
                    f'<strong style="color: var(--dl-texto);">{nombre_html}</strong> ({len(df_trabajo):,} registros) con hallazgos numerados y recomendaciones.'
                    "</p>"
                    "</div>"
                )

            st.markdown(html_chat_notion, unsafe_allow_html=True)

            if isinstance(interp, dict) and interp.get("sugerencias"):
                cant_sug = len(interp["sugerencias"])
                st.info(
                    f"Gemini también generó **{cant_sug} sugerencia(s) de gráficos** para este análisis. "
                    "Ve a la pestaña **Gráficos y asistente visual** para visualizarlas con un clic."
                )

        # Tarjeta 2: Cierre de flujo y descarga del Informe HTML autocontenido
        with st.container(key="caja_cierre_html"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.25rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Exportar informe</h3>
                    <span style="
                        background-color: var(--dl-chip);
                        color: var(--dl-chip-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">HTML</span>
                </div>
                <p style="margin: 0 0 1rem 0; font-size: 0.88rem; color: var(--dl-texto-sec);">
                    Descarga un archivo HTML autocontenido con las métricas, gráficos e interpretación ejecutiva de la sesión.
                </p>
                """,
                unsafe_allow_html=True,
            )

            todas_figuras = st.session_state.get("figuras", []) + st.session_state.get("figuras_pedidas", [])
            interp_actual = (
                st.session_state.get("interpretacion")
                if isinstance(st.session_state.get("interpretacion"), dict)
                else None
            )

            html_reporte = generar_informe(
                nombre=nombre,
                ficha=ficha_trabajo,
                decision=st.session_state["decision"],
                metricas=metricas,
                acciones=acciones_limpieza,
                figuras=todas_figuras,
                interpretacion=interp_actual,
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