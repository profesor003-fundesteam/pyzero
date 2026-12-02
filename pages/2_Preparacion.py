import streamlit as st
import pandas as pd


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


# Contenedor principal con bordes redondeados que envuelve toda la pantalla
with st.container(key="lienzo_preparacion"):

    # ---- SECCIÓN 2: ENCABEZADO PRINCIPAL Y PÍLDORA DE ESTADO ----

    st.markdown(
        f"""
        <div style="margin-top: 0.25rem; margin-bottom: 2rem;">
            <h1 style="margin: 0 0 0.5rem 0; font-size: 2.5rem; font-weight: 600; color: #111111;">
                Preparación de datos
            </h1>
            <p style="margin: 0 0 0.85rem 0; font-size: 1.15rem; color: #64748B;">
                Inspecciona, limpia y filtra tu dataset antes de pasar al análisis.
            </p>
            <div style="
                display: inline-flex;
                align-items: center;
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
                ">DATASET ACTIVO</span>
                <strong style="color: #111111;">{nombre}</strong>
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
            background: linear-gradient(145deg, #f5f5f5 0%, #ffffff 100%) !important;
            border: 1px solid #DCDFE4 !important;
            border-radius: 28px !important;
            padding: 2rem 2.25rem !important;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.05) !important;
        }

        /* Barra de navegación en cápsula gris para las 4 pestañas */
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

        /* Tarjetas blancas redondeadas que agrupan cada bloque de contenido */
        .st-key-caja_vista_previa,
        .st-key-caja_ficha_tecnica,
        .st-key-caja_diagnostico,
        .st-key-caja_nulos_detalle,
        .st-key-caja_filtros,
        .st-key-caja_resultado_descarga {
            background-color: #ffffff !important;
            border: none !important;
            border-radius: 24px !important;
            padding: 1.5rem 1.75rem !important;
            margin-bottom: 1.25rem !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03) !important;
        }

        /* Diseño global de todas las tablas st.table (encabezado gris redondeado y filas limpias) */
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

        div[data-testid="stTable"] tbody tr:hover td,
        div[data-testid="stTable"] tbody tr:hover th {
            background-color: #FAFAFA !important;
        }

        /* Control deslizante (slider) con deslizador rectangular */
        div[data-testid="stSlider"] [data-orientation="horizontal"] > div:first-child {
            height: 6px !important;
            border-radius: 999px !important;
            background-color: #f5f5f5 !important;
        }

        div[data-testid="stSlider"] [data-orientation="horizontal"] > div:nth-child(2) {
            background-color: #f5f5f5 !important;
            border: 4px solid #ffffff !important;
            width: 14px !important;
            height: 24px !important;
            border-radius: 6px !important;
            top: 50% !important;
        }

        div[data-testid="stSlider"] [data-testid="stSliderThumbValue"] p {
            color: #111111 !important;
            font-weight: 700 !important;
            font-size: 0.88rem !important;
        }

        /* Tarjetas de métricas centradas con número grande en Salud de los datos */
        div[data-testid="stMetric"] {
            background-color: #f5f5f5 !important;
            margin: 0 12px !important;
            border-radius: 16px !important;
            padding: 2.5rem 1.3rem !important;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.08) !important;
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
            color: #64748B !important;
            font-weight: 600 !important;
            font-size: 1rem !important;
            text-align: center !important;
            width: 100% !important;
        }

        div[data-testid="stMetric"] [data-testid="stMetricValue"] {
            color: #111111 !important;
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

        /* Tarjetas de reglas rápidas, botones píldora negros y tarjeta oscura de historial */
        .st-key-regla_1,
        .st-key-regla_2,
        .st-key-regla_3,
        .st-key-regla_4 {
            background-color: #ffffff !important;
            border-radius: 18px !important;
            padding: 1rem 1.35rem !important;
            margin-bottom: 0.75rem !important;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03) !important;
        }

        .st-key-regla_1 button,
        .st-key-regla_2 button,
        .st-key-regla_3 button,
        .st-key-regla_4 button,
        .st-key-caja_resultado_descarga button,
        .st-key-caja_resultado_descarga a {
            background-color: #111111 !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 999px !important;
            min-height: 52px !important;
            font-weight: 600 !important;
            text-decoration: none !important;
        }

        .st-key-regla_1 button:hover,
        .st-key-regla_2 button:hover,
        .st-key-regla_3 button:hover,
        .st-key-regla_4 button:hover,
        .st-key-caja_resultado_descarga button:hover,
        .st-key-caja_resultado_descarga a:hover {
            background-color: #333333 !important;
            color: #ffffff !important;
        }

        .st-key-caja_historial_dark {
            background-color: #111111 !important;
            border-radius: 24px !important;
            padding: 1.75rem !important;
            color: #ffffff !important;
        }

        .st-key-caja_historial_dark button {
            background-color: #e3b09a !important;
            color: #111111 !important;
            border: none !important;
            border-radius: 999px !important;
            min-height: 52px !important;
            font-weight: 700 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


    # ---- SECCIÓN 4: NAVEGACIÓN INTERNA POR PESTAÑAS ( son 4 pestañas)----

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
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Vista previa del dataset</h3>
                    <span style="
                        background-color: #864e5a96;
                        color: #ffffff;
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
            st.table(df_limpio.head(n_filas))

        with st.container(key="caja_ficha_tecnica"):
            st.markdown(
                f"""
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Ficha técnica de columnas</h3>
                    <span style="
                        background-color: #864e5a96;
                        color: #ffffff;
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">{df_limpio.shape[1]} COLUMNAS</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # --- DEBO INTEGRAR ---
            # Rol 1 (Módulo de datos / perfilado): Me debe entregar la función `generar_ficha_tecnica(df_limpio)`
            # (o `perfilar_columnas(df_limpio)`) para que coincida con la ficha que luego se envía a Gemini.
            # Por ahora se arma directamente con pandas:
            ficha = pd.DataFrame(
                {
                    "Columna": df_limpio.columns,
                    "Tipo de dato": df_limpio.dtypes.astype(str).values,
                    "No nulos": df_limpio.notnull().sum().values,
                    "Nulos": df_limpio.isnull().sum().values,
                    "Valores únicos": df_limpio.nunique().values,
                }
            )
            # Se usa "Columna" como índice para evitar la columna numérica automática (0, 1, 2...)
            st.table(ficha.set_index("Columna"))


    # --- PESTAÑA 2: SALUD DE LOS DATOS (DIAGNÓSTICO DE CALIDAD DICE CUANTOS NULOS, DUPLICADOS) ---
    with tab_salud:
        with st.container(key="caja_diagnostico"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Diagnóstico general</h3>
                    <span style="
                        background-color: #864e5a96;
                        color: #ffffff;
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                    ">RESUMEN</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # --- DEBO INTEGRAR ---
            # Rol 1 / Rol 2 (Diagnóstico de calidad): Me deben entregar la función `diagnosticar_datos(df_limpio)`
            # que devuelva nulos, duplicados, columnas constantes y posibles valores atípicos.
            # Por ahora se calculan los 3 indicadores básicos con pandas:
            total_nulos = int(df_limpio.isnull().sum().sum())
            filas_duplicadas = int(df_limpio.duplicated().sum())
            cols_constantes = [col for col in df_limpio.columns if df_limpio[col].nunique(dropna=True) <= 1]

            st.session_state["problemas"] = {
                "nulos": total_nulos,
                "duplicados": filas_duplicadas,
                "constantes": cols_constantes,
            }

            m1, m2, m3 = st.columns(3)
            m1.metric("Celdas nulas", f"{total_nulos:,}")
            m2.metric("Filas duplicadas", f"{filas_duplicadas:,}")
            m3.metric("Columnas constantes", len(cols_constantes))

        with st.container(key="caja_nulos_detalle"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Detalle de valores nulos por columna</h3>
                    <span style="
                        background-color: #111111;
                        color: #ffffff;
                        border-radius: 999px;
                        padding: 0.1rem 0.65rem;
                        font-size: 0.75rem;
                        font-weight: 600;
                    ">COLUMNAS</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            nulos_por_col = df_limpio.isnull().sum()
            nulos_por_col = nulos_por_col[nulos_por_col > 0]

            if nulos_por_col.empty:
                st.success("¡Excelente! No se encontraron valores nulos en ninguna columna.")
            else:
                tabla_nulos = pd.DataFrame(
                    {
                        "Columna": nulos_por_col.index,
                        "Cantidad de nulos": nulos_por_col.values,
                        "% del total": (nulos_por_col.values / len(df_limpio) * 100).round(2),
                    }
                )
                st.table(tabla_nulos.set_index("Columna"))

            if cols_constantes:
                st.warning(f"Columnas con un solo valor único (constantes): **{', '.join(cols_constantes)}**")


    # --- PESTAÑA 3: LIMPIEZA (PERMITE LIMPIEAR MEDIANTE BOTONES Y GUARDA HISTORIAL DE CAMBIOS QUE SE PUEDEN LIMPIAR) ---
    with tab_limpieza:
        col_izq, col_der = st.columns([1.45, 1], gap="large")

        with col_izq:
            st.markdown(
                """
                <div style="margin-bottom: 0.85rem;">
                    <h3 style="margin: 0; font-size: 1.3rem; font-weight: 700; color: #111111;">Acciones rápidas</h3>
                    <p style="margin: 0.2rem 0 0 0; font-size: 0.88rem; color: #64748B;">
                        Selecciona una regla para limpiar tu dataset de trabajo al instante.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Regla 1: Eliminación de registros duplicados
            with st.container(key="regla_1"):
                c_txt, c_btn = st.columns([3.2, 1], vertical_alignment="center")
                with c_txt:
                    st.markdown(
                        """
                        <p style="margin: 0; font-weight: 700; font-size: 1rem; color: #111111;">Eliminar filas duplicadas</p>
                        <p style="margin: 0.15rem 0 0 0; font-size: 0.82rem; color: #52525B;">Quita registros repetidos manteniendo la primera aparición.</p>
                        """,
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    if st.button("Aplicar", key="btn_limp_1", use_container_width=True):
                        # --- DEBO INTEGRAR ---
                        # Rol 2 (Limpieza de datos): Me debe entregar `eliminar_duplicados(df_limpio)`
                        # (o `aplicar_limpieza(df_limpio, "duplicados")`).
                        # Por ahora se ejecuta directo con pandas:
                        antes = len(df_limpio)
                        df_nuevo = df_limpio.drop_duplicates().reset_index(drop=True)
                        eliminadas = antes - len(df_nuevo)

                        st.session_state["df_limpio"] = df_nuevo
                        st.session_state["df_trabajo"] = df_nuevo.copy()
                        st.session_state["acciones"].append(f"Duplicados eliminados ({eliminadas} filas)")
                        st.rerun()

            # Regla 2: Rellena valores nulos en columnas numéricas con la mediana
            with st.container(key="regla_2"):
                c_txt, c_btn = st.columns([3.2, 1], vertical_alignment="center")
                with c_txt:
                    st.markdown(
                        """
                        <p style="margin: 0; font-weight: 700; font-size: 1rem; color: #111111;">Rellenar nulos numéricos</p>
                        <p style="margin: 0.15rem 0 0 0; font-size: 0.82rem; color: #52525B;">Completa espacios vacíos en números usando la mediana.</p>
                        """,
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    if st.button("Aplicar", key="btn_limp_2", use_container_width=True):
                        # --- DEBO INTEGRAR ---
                        # Rol 2 (Limpieza de datos): Me debe entregar `imputar_nulos_numericos(df_limpio)`
                        # (o `aplicar_limpieza(df_limpio, "nulos_numericos")`).
                        # Por ahora se rellena con la mediana:
                        df_nuevo = df_limpio.copy()
                        cols_num = df_nuevo.select_dtypes(include="number").columns
                        for c in cols_num:
                            if df_nuevo[c].isnull().any():
                                df_nuevo[c] = df_nuevo[c].fillna(df_nuevo[c].median())

                        st.session_state["df_limpio"] = df_nuevo
                        st.session_state["df_trabajo"] = df_nuevo.copy()
                        st.session_state["acciones"].append("Nulos numéricos rellenados con la mediana")
                        st.rerun()

            # Regla 3: Reemplazo de valores vacíos en columnas de texto
            with st.container(key="regla_3"):
                c_txt, c_btn = st.columns([3.2, 1], vertical_alignment="center")
                with c_txt:
                    st.markdown(
                        """
                        <p style="margin: 0; font-weight: 700; font-size: 1rem; color: #111111;">Rellenar texto vacío</p>
                        <p style="margin: 0.15rem 0 0 0; font-size: 0.82rem; color: #52525B;">Reemplaza categorías o textos nulos por 'Sin dato'.</p>
                        """,
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    if st.button("Aplicar", key="btn_limp_3", use_container_width=True):
                        # --- DEBO INTEGRAR ---
                        # Rol 2 (Limpieza de datos): Me debe entregar `imputar_nulos_texto(df_limpio)`
                        # (o `aplicar_limpieza(df_limpio, "nulos_texto")`).
                        # Por ahora se reemplaza por "Sin dato":
                        df_nuevo = df_limpio.copy()
                        cols_txt = df_nuevo.select_dtypes(exclude="number").columns
                        for c in cols_txt:
                            if df_nuevo[c].isnull().any():
                                df_nuevo[c] = df_nuevo[c].fillna("Sin dato")

                        st.session_state["df_limpio"] = df_nuevo
                        st.session_state["df_trabajo"] = df_nuevo.copy()
                        st.session_state["acciones"].append("Textos vacíos rellenados con 'Sin dato'")
                        st.rerun()

            # Regla 4: borra cualquier fila que aún contenga valores faltantes
            with st.container(key="regla_4"):
                c_txt, c_btn = st.columns([3.2, 1], vertical_alignment="center")
                with c_txt:
                    st.markdown(
                        """
                        <p style="margin: 0; font-weight: 700; font-size: 1rem; color: #111111;">Eliminar filas con nulos</p>
                        <p style="margin: 0.15rem 0 0 0; font-size: 0.82rem; color: #52525B;">Descarta cualquier fila que aún tenga valores faltantes.</p>
                        """,
                        unsafe_allow_html=True,
                    )
                with c_btn:
                    if st.button("Aplicar", key="btn_limp_4", use_container_width=True):
                        # --- DEBO INTEGRAR ---
                        # Rol 2 (Limpieza de datos): Me debe entregar `eliminar_filas_nulas(df_limpio)`
                        # (o `aplicar_limpieza(df_limpio, "eliminar_nulos")`).
                        # Por ahora se usa dropna() directo:
                        antes = len(df_limpio)
                        df_nuevo = df_limpio.dropna().reset_index(drop=True)
                        eliminadas = antes - len(df_nuevo)

                        st.session_state["df_limpio"] = df_nuevo
                        st.session_state["df_trabajo"] = df_nuevo.copy()
                        st.session_state["acciones"].append(f"Filas con nulos eliminadas ({eliminadas} filas)")
                        st.rerun()

        # Columna derecha: es el Historial de transformaciones aplicadas y botón de restauración
        with col_der:
            with st.container(key="caja_historial_dark"):
                acciones = st.session_state.get("acciones", [])

                st.markdown(
                    f"""
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">
                        <h3 style="margin: 0; font-size: 1.3rem; font-weight: 700; color: #ffffff;">
                            Historial <span style="background-color: #ffffff; color: #111111; border-radius: 8px; padding: 1px 8px; font-size: 1.05rem;">activo</span>
                        </h3>
                        <span style="
                            background-color: #a8848cff;
                            color: #ffffff;
                            border-radius: 999px;
                            padding: 0.15rem 0.65rem;
                            font-size: 0.75rem;
                            font-weight: 700;
                        ">{len(acciones)} PASOS</span>
                    </div>
                    <p style="margin: 0 0 1rem 0; font-size: 0.84rem; color: #A1A1AA;">
                        Registro de cambios aplicados sobre el dataset original.
                    </p>
                    """,
                    unsafe_allow_html=True,
                )

                if not acciones:
                    st.markdown(
                        """
                        <div style="
                            background-color: #1f1f22;
                            border: 1px dashed #3f3f46;
                            border-radius: 14px;
                            padding: 1rem;
                            color: #A1A1AA;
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
                        st.markdown(
                            f"""
                            <div style="
                                background-color: #ffffff;
                                border-radius: 14px;
                                padding: 0.75rem 1rem;
                                margin-bottom: 0.55rem;
                                color: #111111;
                                font-size: 0.88rem;
                                font-weight: 600;
                                display: flex;
                                align-items: center;
                                gap: 0.6rem;
                            ">
                                <span style="
                                    background-color: #111111;
                                    color: #ffffff;
                                    border-radius: 8px;
                                    padding: 2px 8px;
                                    font-size: 0.75rem;
                                ">{i}</span>
                                <span>{paso}</span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                st.markdown("<div style='margin-top: 0.75rem;'></div>", unsafe_allow_html=True)

                if st.button("Restaurar original", key="btn_restaurar_limp", use_container_width=True):
                    df_orig = st.session_state["df_original"]
                    st.session_state["df_limpio"] = df_orig.copy()
                    st.session_state["df_trabajo"] = df_orig.copy()
                    st.session_state["acciones"] = []
                    st.rerun()


    # --- PESTAÑA 4: FILTRAR Y DESCARGAR ---
    with tab_filtrar:
        with st.container(key="caja_filtros"):
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.35rem;">
                    <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Filtrar dataset de trabajo</h3>
                    <span style="
                        background-color: #864e5a96;
                        color: #ffffff;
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

            columnas_disponibles = ["(Sin filtro)"] + list(df_limpio.columns)
            col_elegida = st.selectbox("Selecciona una columna para filtrar", options=columnas_disponibles)

            df_filtrado = df_limpio.copy()

            # --- DEBO INTEGRAR ---
            # Rol 2 (Filtrado de datos): Si arman `filtrar_dataset(df_limpio, filtros)`, conectar aquí.
            # Ojo: Actualmente solo filtra por una columna a la vez (numérica por rango o texto por lista):
            if col_elegida != "(Sin filtro)":
                if pd.api.types.is_numeric_dtype(df_limpio[col_elegida]):
                    val_min = float(df_limpio[col_elegida].min())
                    val_max = float(df_limpio[col_elegida].max())
                    if val_min < val_max:
                        rango = st.slider(
                            f"Rango de valores para {col_elegida}",
                            min_value=val_min,
                            max_value=val_max,
                            value=(val_min, val_max),
                        )
                        df_filtrado = df_limpio[
                            (df_limpio[col_elegida] >= rango[0]) & (df_limpio[col_elegida] <= rango[1])
                        ]
                        st.session_state["filtros"] = {col_elegida: rango}
                else:
                    opciones = df_limpio[col_elegida].dropna().unique().tolist()
                    seleccion = st.multiselect(
                        f"Valores a conservar en {col_elegida}",
                        options=opciones,
                        default=opciones,
                    )
                    df_filtrado = df_limpio[df_limpio[col_elegida].isin(seleccion)]
                    st.session_state["filtros"] = {col_elegida: seleccion}
            else:
                st.session_state["filtros"] = {}

            # Se guarda en df_trabajo porque esa es la tabla que consume pages/3_Analisis.py
            st.session_state["df_trabajo"] = df_filtrado

        with st.container(key="caja_resultado_descarga"):
            col_resumen, col_descarga = st.columns([2, 1], vertical_alignment="center")

            with col_resumen:
                st.markdown(
                    f"""
                    <div style="display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap;">
                        <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Resultado listo para exportar</h3>
                        <span style="
                            background-color: #111111;
                            color: #ffffff;
                            border-radius: 999px;
                            padding: 0.15rem 0.75rem;
                            font-size: 0.78rem;
                            font-weight: 600;
                        ">{len(df_filtrado):,} DE {len(df_limpio):,} FILAS</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with col_descarga:
                csv_bytes = df_filtrado.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="Descargar CSV limpio",
                    data=csv_bytes,
                    file_name=f"limpio_{nombre}.csv",
                    mime="text/csv",
                    type="primary",
                    use_container_width=True,
                )

            st.markdown("<div style='margin-top: 0.75rem;'></div>", unsafe_allow_html=True)
            st.table(df_filtrado.head(20))

            st.divider()

            if st.button("Continuar a Análisis →", type="primary", use_container_width=True):
                st.switch_page("pages/3_Analisis.py")
