import html

import streamlit as st
import pandas as pd
from datos import (
    aplicar_filtros,
    a_csv,
    a_excel,
    crear_ficha,
    diagnosticar,
    limpiar,
    nombre_descarga,
    opciones_filtro,
)

# --- ARRIBA DEL ARCHIVO (junto a los imports) ---
@st.cache_data(show_spinner=False)
def _ficha_cacheada(df: pd.DataFrame) -> dict:
    return crear_ficha(df)


@st.cache_data(show_spinner=False)
def _diagnostico_cacheado(df: pd.DataFrame) -> pd.DataFrame:
    return diagnosticar(df)


# ---- SECCIÓN 1: VALIDACIÓN DE LA SESIÓN Y LECTURA DEL DATASET ----

# No carga la vista si el usuario entró directo sin cargar un dataset en Inicio, y los envia a inicio a escoger dataset
if "df_original" not in st.session_state or st.session_state["df_original"] is None:
    st.warning("Primero elige un dataset en la página de Inicio")
    if st.button("Volver a Inicio", type="primary"):
        st.switch_page("pages/1_Inicio.py")
    st.stop()

# Se trabaja siempre sobre df_limpio para conservar df_original intacto por si hay que restaurar
df_limpio = st.session_state["df_limpio"]
nombre = st.session_state.get("nombre_dataset", "Dataset")
nombre_html = html.escape(str(nombre))
base_descarga = nombre_descarga(nombre)


# Contenedor principal con bordes redondeados que envuelve toda la pantalla
with st.container(key="lienzo_preparacion"):

    # ---- SECCIÓN 2: ENCABEZADO PRINCIPAL Y PÍLDORA DE ESTADO ----

    st.markdown(
        f"""
        <div style="margin-top: 0.25rem; margin-bottom: 2rem;">
            <h1 style="margin: 0 0 0.5rem 0; font-size: 2.5rem; font-weight: 600; color: var(--dl-texto);">
                Preparación de datos
            </h1>
            <p style="margin: 0 0 0.85rem 0; font-size: 1.15rem; color: var(--dl-texto-sec);">
                Inspecciona, limpia y filtra tu dataset antes de pasar al análisis.
            </p>
            <div style="
                display: inline-flex;
                align-items: center;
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
                ">DATASET ACTIVO</span>
                <strong style="color: var(--dl-texto);">{nombre_html}</strong>
                <span>•</span>
                <span>{df_limpio.shape[0]:,} filas × {df_limpio.shape[1]} columnas</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


    # ---- SECCIÓN 3: ESTILOS CSS GENERALES DE LA PÁGINA ----

    st.markdown(
        """
        <style>
        /* Contenedor principal que envuelve toda la vista de Preparación */
        .st-key-lienzo_preparacion {
            background: linear-gradient(145deg, var(--dl-fondo) 0%, var(--dl-superficie) 100%) !important;
            border: 1px solid var(--dl-borde) !important;
            border-radius: 28px !important;
            padding: 2rem 2.25rem !important;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.05) !important;
        }

        /* Barra de navegación en cápsula para las 4 pestañas */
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

        /* Oculta la línea inferior completa de Streamlit y colorea solo el indicador activo */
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

        /* Tarjetas redondeadas que agrupan cada bloque de contenido */
        .st-key-caja_vista_previa,
        .st-key-caja_ficha_tecnica,
        .st-key-caja_diagnostico,
        .st-key-caja_nulos_detalle,
        .st-key-caja_filtros,
        .st-key-caja_resultado_descarga {
            background-color: var(--dl-superficie) !important;
            border: 1px solid var(--dl-borde) !important;
            border-radius: 24px !important;
            padding: 1.5rem 1.75rem !important;
            margin-bottom: 1.25rem !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03) !important;
        }

        /* Diseño global de todas las tablas st.table */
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

        div[data-testid="stTable"] tbody tr:hover td,
        div[data-testid="stTable"] tbody tr:hover th {
            background-color: var(--dl-superficie-2) !important;
        }

        /* Control deslizante (slider) con deslizador rectangular */
        div[data-testid="stSlider"] [data-orientation="horizontal"] > div:first-child {
            height: 6px !important;
            border-radius: 999px !important;
            background-color: var(--dl-superficie-2) !important;
        }

        div[data-testid="stSlider"] [data-orientation="horizontal"] > div:nth-child(2) {
            background-color: var(--dl-primario) !important;
            border: 4px solid var(--dl-superficie) !important;
            width: 14px !important;
            height: 24px !important;
            border-radius: 6px !important;
            top: 50% !important;
        }

        div[data-testid="stSlider"] [data-testid="stSliderThumbValue"] p {
            color: var(--dl-texto) !important;
            font-weight: 700 !important;
            font-size: 0.88rem !important;
        }

        /* Tarjetas de métricas centradas con número grande en Salud de los datos */
        div[data-testid="stMetric"] {
            background-color: var(--dl-superficie-2) !important;
            border: 1px solid var(--dl-borde) !important;
            margin: 0 12px !important;
            border-radius: 16px !important;
            padding: 2.5rem 1.3rem !important;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.06) !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            text-align: center !important;
        }

        div[data-testid="stMetric"] label {
            width: 100% !important;
            justify-content: center !important;
        }

        div[data-testid="stMetric"] label p {
            color: var(--dl-texto-sec) !important;
            font-weight: 600 !important;
            font-size: 1rem !important;
            text-align: center !important;
            width: 100% !important;
        }

        div[data-testid="stMetric"] [data-testid="stMetricValue"] {
            color: var(--dl-texto) !important;
            font-weight: 800 !important;
            font-size: 3rem !important;
            justify-content: center !important;
            text-align: center !important;
            width: 100% !important;
        }

        div[data-testid="stMetric"] [data-testid="stMetricValue"] div {
            justify-content: center !important;
            text-align: center !important;
            width: 100% !important;
        }

        /* Tarjetas de reglas rápidas, botones píldora primarios y tarjeta hero de historial */
        .st-key-regla_1,
        .st-key-regla_2,
        .st-key-regla_3 {
            background-color: var(--dl-superficie) !important;
            border: 1px solid var(--dl-borde) !important;
            border-radius: 18px !important;
            padding: 1rem 1.35rem !important;
            margin-bottom: 0.75rem !important;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03) !important;
        }

        .st-key-regla_1 button,
        .st-key-regla_2 button,
        .st-key-regla_3 button,
        .st-key-caja_resultado_descarga button,
        .st-key-caja_resultado_descarga a {
            background-color: var(--dl-primario) !important;
            color: var(--dl-sobre-primario) !important;
            border: none !important;
            border-radius: 999px !important;
            min-height: 52px !important;
            font-weight: 600 !important;
            text-decoration: none !important;
        }

        .st-key-regla_1 button p,
        .st-key-regla_2 button p,
        .st-key-regla_3 button p,
        .st-key-caja_resultado_descarga button p,
        .st-key-caja_resultado_descarga a p {
            color: var(--dl-sobre-primario) !important;
        }

        .st-key-regla_1 button:hover,
        .st-key-regla_2 button:hover,
        .st-key-regla_3 button:hover,
        .st-key-caja_resultado_descarga button:hover,
        .st-key-caja_resultado_descarga a:hover {
            opacity: 0.9;
            color: var(--dl-sobre-primario) !important;
        }

        .st-key-caja_historial_dark {
            background-color: var(--dl-hero) !important;
            border: 1px solid var(--dl-borde) !important;
            border-radius: 24px !important;
            padding: 1.75rem !important;
            color: var(--dl-hero-texto) !important;
        }

        .st-key-caja_historial_dark button {
            background-color: var(--dl-primario) !important;
            color: var(--dl-sobre-primario) !important;
            border: none !important;
            border-radius: 999px !important;
            min-height: 52px !important;
            font-weight: 700 !important;
        }

        .st-key-caja_historial_dark button p {
            color: var(--dl-sobre-primario) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


    # ---- SECCIÓN 4: NAVEGACIÓN INTERNA POR PESTAÑAS (4 pestañas) ----

    tab_datos, tab_salud, tab_limpieza, tab_filtrar = st.tabs(
        [
            "Datos",
            "Salud de los datos",
            "Limpieza",
            "Filtrar y descargar",
        ]
    )


    # --- PESTAÑA 1: DATOS (VISTA PREVIA Y FICHA TÉCNICA DEL DATASET) ---
    with tab_datos:
        with st.container(key="caja_vista_previa"):
            st.markdown(
                f"""
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Vista previa del dataset</h3>
                    <span style="
                        background-color: var(--dl-chip);
                        color: var(--dl-chip-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 600;
                    ">{df_limpio.shape[0]:,} FILAS</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            n_filas = st.slider("Filas a mostrar", min_value=5, max_value=50, value=10, step=5)
            with st.container(height=360, border=False):
                st.table(df_limpio.head(n_filas))

        with st.container(key="caja_ficha_tecnica"):
            st.markdown(
                f"""
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Ficha técnica de columnas</h3>
                    <span style="
                        background-color: var(--dl-chip);
                        color: var(--dl-chip-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">{df_limpio.shape[1]} COLUMNAS</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Usa datos.crear_ficha(df_limpio) (Rol 1) y guarda la ficha actualizada en sesión
            ficha_info = _ficha_cacheada(df_limpio)
            st.session_state["ficha"] = ficha_info

            columnas = list(df_limpio.columns)
            filas_totales = ficha_info["filas"]
            ficha_tabla = pd.DataFrame(
                {
                    "Columna": columnas,
                    "Tipo": [ficha_info["tipos"].get(c, "categorica") for c in columnas],
                    "No nulos": [filas_totales - ficha_info["nulos"].get(c, 0) for c in columnas],
                    "Nulos": [ficha_info["nulos"].get(c, 0) for c in columnas],
                    "Valores únicos": [ficha_info["unicos"].get(c, 0) for c in columnas],
                }
            )
            st.table(ficha_tabla.set_index("Columna"))


    # --- PESTAÑA 2: SALUD DE LOS DATOS ---
    with tab_salud:
        with st.container(key="caja_diagnostico"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Diagnóstico general</h3>
                    <span style="
                        background-color: var(--dl-chip);
                        color: var(--dl-chip-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">RESUMEN</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Usa datos.diagnosticar(df_limpio) (Rol 1)
            df_problemas = _diagnostico_cacheado(df_limpio)
            st.session_state["problemas"] = df_problemas

            total_vacios = int((df_problemas["problema"] == "vacío").sum()) if not df_problemas.empty else 0
            filas_duplicadas = int((df_problemas["problema"] == "duplicado").sum()) if not df_problemas.empty else 0
            total_atipicos = (
                int(df_problemas["problema"].isin(["atípico (IQR)", "posible valor imposible (negativo)"]).sum())
                if not df_problemas.empty
                else 0
            )

            m1, m2, m3 = st.columns(3)
            m1.metric("Celdas vacías", f"{total_vacios:,}")
            m2.metric("Filas duplicadas", f"{filas_duplicadas:,}")
            m3.metric("Atípicos / negativos", f"{total_atipicos:,}")

        with st.container(key="caja_nulos_detalle"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Detalle de incidencias detectadas</h3>
                    <span style="
                        background-color: var(--dl-hero);
                        color: var(--dl-hero-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 600;
                    ">DIAGNÓSTICO</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if df_problemas.empty:
                st.success("¡Excelente! No se encontraron valores vacíos, duplicados ni atípicos.")
            else:
                resumen_incidencias = (
                    df_problemas.groupby(["columna", "problema"], as_index=False)
                    .size()
                    .rename(columns={"columna": "Columna", "problema": "Problema", "size": "Registros"})
                    .sort_values("Registros", ascending=False)
                )
                st.table(resumen_incidencias.set_index("Columna"))

                st.markdown(
                    """
                    <h4 style="margin: 1.25rem 0 0.5rem 0; font-size: 1.05rem; font-weight: 700; color: var(--dl-texto);">
                        Detalle fila por fila (primeras 50 incidencias)
                    </h4>
                    """,
                    unsafe_allow_html=True,
                )
                detalle_mostrar = df_problemas.head(50).rename(
                    columns={
                        "fila": "Fila",
                        "columna": "Columna",
                        "problema": "Problema",
                        "valor": "Valor detectado",
                    }
                )
                with st.container(height=360, border=False):
                    st.table(detalle_mostrar.set_index("Fila"))


    # --- PESTAÑA 3: LIMPIEZA ---
    with tab_limpieza:
        col_izq, col_der = st.columns([1.45, 1], gap="large")

        with col_izq:
            st.markdown(
                """
                <div style="margin-bottom: 0.85rem;">
                    <h3 style="margin: 0; font-size: 1.3rem; font-weight: 700; color: var(--dl-texto);">Reglas de limpieza</h3>
                    <p style="margin: 0.2rem 0 0 0; font-size: 0.88rem; color: var(--dl-texto-sec);">
                        Aplica solo las reglas que tu dataset necesita; únicamente los cambios reales se registran en el historial.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Muestra el aviso si la última regla presionada no encontró nada que corregir
            if st.session_state.get("aviso_limpieza"):
                st.info(st.session_state.pop("aviso_limpieza"))

            # Regla 1: Estandarizar texto, formatos y duplicados (usa datos.limpiar)
            with st.container(key="regla_1"):
                c_txt, c_btn = st.columns([3.2, 1], vertical_alignment="center")
                with c_txt:
                    st.markdown(
                        """
                        <p style="margin: 0; font-weight: 700; font-size: 1rem; color: var(--dl-texto);">Limpieza estándar automática</p>
                        <p style="margin: 0.15rem 0 0 0; font-size: 0.82rem; color: var(--dl-texto-sec);">Elimina filas/columnas vacías, recorta espacios, unifica mayúsculas, convierte números/fechas y quita duplicados.</p>
                        """,
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    if st.button("Aplicar", key="btn_limp_1", use_container_width=True):
                        df_nuevo, nuevas_acciones = limpiar(
                            df_limpio, rellenar_mediana=False, eliminar_vacios=False
                        )
                        if nuevas_acciones:
                            st.session_state["df_limpio"] = df_nuevo
                            st.session_state["df_trabajo"] = df_nuevo.copy()
                            st.session_state["ficha"] = _ficha_cacheada(df_nuevo)
                            st.session_state["acciones"].extend(nuevas_acciones)
                        else:
                            st.session_state["aviso_limpieza"] = (
                                "No se realizaron cambios: el dataset ya tiene formatos estandarizados y no tiene filas duplicadas."
                            )
                        st.rerun()

            # Regla 2: Rellenar nulos numéricos con la mediana
            with st.container(key="regla_2"):
                c_txt, c_btn = st.columns([3.2, 1], vertical_alignment="center")
                with c_txt:
                    st.markdown(
                        """
                        <p style="margin: 0; font-weight: 700; font-size: 1rem; color: var(--dl-texto);">Rellenar nulos numéricos</p>
                        <p style="margin: 0.15rem 0 0 0; font-size: 0.82rem; color: var(--dl-texto-sec);">Completa celdas vacías en columnas numéricas usando la mediana.</p>
                        """,
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    if st.button("Aplicar", key="btn_limp_2", use_container_width=True):
                        df_nuevo = df_limpio.copy()
                        acciones_mediana = []
                        for col in df_nuevo.columns:
                            serie = df_nuevo[col]
                            if pd.api.types.is_bool_dtype(serie) or not pd.api.types.is_numeric_dtype(serie):
                                continue
                            vacios = int(serie.isna().sum())
                            if vacios and serie.notna().any():
                                mediana = serie.median()
                                df_nuevo[col] = serie.fillna(mediana)
                                acciones_mediana.append(
                                    {
                                        "accion": "Rellenar con la mediana",
                                        "columna": col,
                                        "filas": vacios,
                                        "detalle": f"Se rellenaron {vacios} vacíos de «{col}» con la mediana ({mediana:.2f}).",
                                    }
                                )
                        if acciones_mediana:
                            st.session_state["df_limpio"] = df_nuevo
                            st.session_state["df_trabajo"] = df_nuevo.copy()
                            st.session_state["ficha"] = _ficha_cacheada(df_nuevo)
                            st.session_state["acciones"].extend(acciones_mediana)
                        else:
                            st.session_state["aviso_limpieza"] = (
                                "No se realizaron cambios: no hay celdas vacías en columnas numéricas."
                            )
                        st.rerun()

            # Regla 3: Eliminar filas con valores vacíos
            with st.container(key="regla_3"):
                c_txt, c_btn = st.columns([3.2, 1], vertical_alignment="center")
                with c_txt:
                    st.markdown(
                        """
                        <p style="margin: 0; font-weight: 700; font-size: 1rem; color: var(--dl-texto);">Eliminar filas con vacíos</p>
                        <p style="margin: 0.15rem 0 0 0; font-size: 0.82rem; color: var(--dl-texto-sec);">Descarta únicamente las filas que aún tienen algún dato faltante.</p>
                        """,
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    if st.button("Aplicar", key="btn_limp_3", use_container_width=True):
                        antes = len(df_limpio)
                        df_nuevo = df_limpio.dropna(how="any")  # conserva el índice original (decisión 01/12)
                        eliminadas = antes - len(df_nuevo)
                        if eliminadas > 0:
                            st.session_state["df_limpio"] = df_nuevo
                            st.session_state["df_trabajo"] = df_nuevo.copy()
                            st.session_state["ficha"] = _ficha_cacheada(df_nuevo)
                            st.session_state["acciones"].append(
                                {
                                    "accion": "Eliminar filas con vacíos",
                                    "columna": "(todas)",
                                    "filas": eliminadas,
                                    "detalle": f"Se eliminaron {eliminadas} filas con al menos un vacío.",
                                }
                            )
                        else:
                            st.session_state["aviso_limpieza"] = (
                                "No se realizaron cambios: no quedan filas con valores vacíos."
                            )
                        st.rerun()

        # Columna derecha: Historial de transformaciones aplicadas y botón de restauración
        with col_der:
            with st.container(key="caja_historial_dark"):
                acciones = st.session_state.get("acciones", [])

                st.markdown(
                    f"""
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">
                        <h3 style="margin: 0; font-size: 1.3rem; font-weight: 700; color: var(--dl-hero-texto);">
                            Historial <span style="background-color: var(--dl-superficie); color: var(--dl-texto); border-radius: 8px; padding: 1px 8px; font-size: 1.05rem;">activo</span>
                        </h3>
                        <span style="
                            background-color: var(--dl-chip);
                            color: var(--dl-chip-texto);
                            border-radius: 999px;
                            padding: 0.15rem 0.65rem;
                            font-size: 0.75rem;
                            font-weight: 700;
                        ">{len(acciones)} PASOS</span>
                    </div>
                    <p style="margin: 0 0 1rem 0; font-size: 0.84rem; color: var(--dl-hero-texto-sec);">
                        Registro auditado de cambios aplicados sobre el dataset original.
                    </p>
                    """,
                    unsafe_allow_html=True,
                )

                if not acciones:
                    st.markdown(
                        """
                        <div style="
                            background-color: rgba(255, 255, 255, 0.05);
                            border: 1px dashed var(--dl-borde-2);
                            border-radius: 14px;
                            padding: 1rem;
                            color: var(--dl-hero-texto-sec);
                            font-size: 0.86rem;
                            text-align: center;
                            margin-bottom: 1rem;
                        ">
                            Aún no has aplicado reglas de limpieza.
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    for i, paso in enumerate(acciones, start=1):
                        texto_paso = paso["detalle"] if isinstance(paso, dict) else str(paso)
                        st.markdown(
                            f"""
                            <div style="
                                background-color: var(--dl-superficie);
                                border-radius: 14px;
                                padding: 0.75rem 1rem;
                                margin-bottom: 0.55rem;
                                color: var(--dl-texto);
                                font-size: 0.86rem;
                                font-weight: 600;
                                display: flex;
                                align-items: flex-start;
                                gap: 0.6rem;
                            ">
                                <span style="
                                    background-color: var(--dl-primario);
                                    color: var(--dl-sobre-primario);
                                    border-radius: 8px;
                                    padding: 2px 8px;
                                    font-size: 0.75rem;
                                    flex-shrink: 0;
                                ">{i}</span>
                                <span>{texto_paso}</span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                st.markdown("<div style='margin-top: 0.75rem;'></div>", unsafe_allow_html=True)

                if st.button("Restaurar original", key="btn_restaurar_limp", use_container_width=True):
                    df_orig = st.session_state["df_original"]
                    st.session_state["df_limpio"] = df_orig.copy()
                    st.session_state["df_trabajo"] = df_orig.copy()
                    st.session_state["ficha"] = _ficha_cacheada(df_orig)
                    st.session_state["acciones"] = []
                    st.rerun()


    # --- PESTAÑA 4: FILTRAR Y DESCARGAR ---
    with tab_filtrar:
        with st.container(key="caja_filtros"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.35rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Filtrar dataset de trabajo</h3>
                    <span style="
                        background-color: var(--dl-chip);
                        color: var(--dl-chip-texto);
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">OPCIONAL</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.caption("Los filtros que apliques aquí se usarán también en la pantalla de Análisis.")

            ficha_actual = st.session_state.get("ficha") or _ficha_cacheada(df_limpio)
            opciones_disp = opciones_filtro(df_limpio, ficha_actual["tipos"])

            columnas_filtrables = (
                list(opciones_disp["rangos"].keys())
                + list(opciones_disp["categorias"].keys())
                + list(opciones_disp["fechas"].keys())
            )
            columnas_disponibles = ["(Sin filtro)"] + columnas_filtrables

            filtros_guardados = st.session_state.get("filtros") or {}
            columna_guardada = st.session_state.get("filtro_columna")
            if columna_guardada not in columnas_disponibles:
                columna_guardada = "(Sin filtro)"
            if "w_filtro_columna" not in st.session_state or st.session_state["w_filtro_columna"] not in columnas_disponibles:
                st.session_state["w_filtro_columna"] = columna_guardada
            col_elegida = st.selectbox(
                "Selecciona una columna para filtrar",
                options=columnas_disponibles,
                key="w_filtro_columna",
            )
            st.session_state["filtro_columna"] = col_elegida

            df_filtrado = df_limpio.copy()
            filtros_activos = {"fechas": {}, "categorias": {}, "rangos": {}}

            if col_elegida != "(Sin filtro)":
                try:
                    if col_elegida in opciones_disp["rangos"]:
                        val_min, val_max = opciones_disp["rangos"][col_elegida]
                        if val_min < val_max:
                            clave_w = f"w_rango_{col_elegida}"
                            previo = st.session_state.get(clave_w) or filtros_guardados.get("rangos", {}).get(col_elegida)
                            if previo:
                                previo = (max(val_min, float(previo[0])), min(val_max, float(previo[1])))
                                if previo[0] > previo[1]:
                                    previo = None
                            st.session_state[clave_w] = previo or (val_min, val_max)
                            rango = st.slider(
                                f"Rango de valores para {col_elegida}",
                                min_value=val_min,
                                max_value=val_max,
                                key=clave_w,
                            )
                            if tuple(rango) != (val_min, val_max):
                                filtros_activos["rangos"][col_elegida] = rango
                        else:
                            st.info(f"La columna «{col_elegida}» tiene un único valor ({val_min}).")

                    elif col_elegida in opciones_disp["categorias"]:
                        opciones_cat = opciones_disp["categorias"][col_elegida]
                        clave_w = f"w_categorias_{col_elegida}"
                        previo = st.session_state.get(clave_w)
                        if previo is None:
                            previo = filtros_guardados.get("categorias", {}).get(col_elegida, [])
                        st.session_state[clave_w] = [v for v in previo if v in opciones_cat]
                        seleccion = st.multiselect(
                            f"Buscar y seleccionar valores en «{col_elegida}» (déjalo vacío para ver todos)",
                            options=opciones_cat,
                            placeholder="Escribe para buscar en la lista inteligente...",
                            key=clave_w,
                        )
                        if seleccion:
                            filtros_activos["categorias"][col_elegida] = seleccion

                    elif col_elegida in opciones_disp["fechas"]:
                        f_min, f_max = opciones_disp["fechas"][col_elegida]
                        if f_min < f_max:
                            clave_w = f"w_fechas_{col_elegida}"
                            previo = st.session_state.get(clave_w) or filtros_guardados.get("fechas", {}).get(col_elegida)
                            if isinstance(previo, (tuple, list)) and len(previo) == 1:
                                pass
                            else:
                                if isinstance(previo, (tuple, list)) and len(previo) == 2:
                                    previo = (max(f_min, previo[0]), min(f_max, previo[1]))
                                    if previo[0] > previo[1]:
                                        previo = None
                                else:
                                    previo = None
                                st.session_state[clave_w] = previo or (f_min, f_max)
                            rango_fechas = st.date_input(
                                f"Rango de fechas para {col_elegida}",
                                min_value=f_min,
                                max_value=f_max,
                                key=clave_w,
                            )
                            if (
                                isinstance(rango_fechas, (tuple, list))
                                and len(rango_fechas) == 2
                                and tuple(rango_fechas) != (f_min, f_max)
                            ):
                                filtros_activos["fechas"][col_elegida] = tuple(rango_fechas)
                        else:
                            st.info(f"La columna «{col_elegida}» solo tiene registros del {f_min}.")

                    if any(filtros_activos.values()):
                        df_filtrado = aplicar_filtros(df_limpio, filtros_activos)
                except ValueError as error:
                    st.error(str(error))

            st.session_state["filtros"] = filtros_activos
            st.session_state["df_trabajo"] = df_filtrado
            st.session_state["ficha"] = (
                _ficha_cacheada(df_filtrado) if any(filtros_activos.values()) else ficha_actual
            )

        with st.container(key="caja_resultado_descarga"):
            col_resumen, col_csv, col_xlsx = st.columns([1.8, 1, 1], vertical_alignment="center")

            with col_resumen:
                st.markdown(
                    f"""
                    <div style="display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap;">
                        <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Resultado listo para exportar</h3>
                        <span style="
                            background-color: var(--dl-hero);
                            color: var(--dl-hero-texto);
                            border-radius: 999px;
                            padding: 0.15rem 0.75rem;
                            font-size: 0.78rem;
                            font-weight: 600;
                        ">{len(df_filtrado):,} DE {len(df_limpio):,} FILAS</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with col_csv:
                st.download_button(
                    label="Descargar CSV",
                    data=a_csv(df_filtrado),
                    file_name=f"{base_descarga}.csv",
                    mime="text/csv",
                    type="primary",
                    use_container_width=True,
                )

            with col_xlsx:
                st.download_button(
                    label="Descargar Excel",
                    data=a_excel(df_filtrado),
                    file_name=f"{base_descarga}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )

            st.markdown("<div style='margin-top: 0.75rem;'></div>", unsafe_allow_html=True)
            with st.container(height=360, border=False):
                st.table(df_filtrado.head(20))

            st.divider()

            if st.button("Continuar a Análisis →", type="primary", use_container_width=True):
                st.switch_page("pages/3_Analisis.py")