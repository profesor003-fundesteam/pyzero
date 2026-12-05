import streamlit as st
import pandas as pd

# --- ARRIBA EN app.py (junto a los imports) ---
from ia import crear_cliente, proponer_perfil


@st.cache_data(show_spinner=False, ttl=600)
def _verificar_clave_gemini(clave: str) -> bool:
    """Valida la clave haciendo un request real a través de Rol 4 (ia.py)."""
    cliente = crear_cliente(clave)
    if cliente is None:
        return False
    ficha_prueba = {
        "filas": 1,
        "columnas": [{"nombre": "valor", "tipo": "numerica", "nulos": 0, "unicos": 1}],
        "muestra": [{"valor": 1}],
    }
    resultado = proponer_perfil(cliente, ficha_prueba, "")
    return isinstance(resultado, dict) and resultado.get("origen") == "ia"

# Configuración global de la ventana; debe ejecutarse antes que cualquier otro comando de Streamlit
st.set_page_config(
    page_title="DataLizer. Limpia, explora y visualiza datos",
    page_icon="📊",
    layout="wide",
)


# Diccionario base con todas las claves compartidas entre las páginas
VALORES_INICIALES = {
    "df_original": None,
    "nombre_dataset": None,
    "contexto": "",
    "df_limpio": None,
    "acciones": [],
    "problemas": None,
    "filtros": {},
    "df_trabajo": None,
    "decision": None,
    "metricas": None,
    "figuras": [],
    "figuras_pedidas": [],
    "interpretacion": None,
}

# Inicializa el estado de sesión sin pisar valores ya cargados en recargas de página
for clave, valor_defecto in VALORES_INICIALES.items():
    if clave not in st.session_state:
        if isinstance(valor_defecto, (list, dict)):
            st.session_state[clave] = valor_defecto.copy()
        else:
            st.session_state[clave] = valor_defecto


# Definición de rutas multipágina (se ocultó el menú por defecto para usar el que está dentro de barra_lateral)
pg_inicio = st.Page("pages/1_Inicio.py", title="Inicio", icon=":material/home:", default=True)
pg_prep = st.Page("pages/2_Preparacion.py", title="Preparación", icon=":material/tune:")
pg_analisis = st.Page("pages/3_Analisis.py", title="Análisis", icon=":material/analytics:")

navegacion = st.navigation([pg_inicio, pg_prep, pg_analisis], position="hidden")


def barra_lateral() -> None:
    """
    Dibuja la barra lateral persistente con navegación, configuración de Gemini,
    progreso del flujo y botón de reinicio.
    """
    with st.sidebar:
        st.markdown(
            """
            <style>
            /* Bordes redondeados en la barra lateral */
            [data-testid="stSidebar"] {
                border-radius: 22px !important;
                margin: 0.65rem !important;
                height: calc(100vh - 1.3rem) !important;
                border: 1px solid #E2E8F0 !important;
                overflow-y: auto !important;
            }

            /* Modifica el tamaño y padding general para todos los enlaces del menú */
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
                padding: 0.65rem 0.95rem !important;
                border-radius: 10px !important;
                margin-bottom: 0.25rem !important;
                transition: background-color 0.2s ease !important;
            }

            /* Estado activo y Hover en color salmón (#e3b09a) */
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"],
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
                background-color: #e3b09a !important;
            }

            /* Texto e ícono en blanco cuando está activo o en hover */
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] p,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] span,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] svg,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover p,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover span,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover svg {
                color: #ffffff !important;
                fill: #ffffff !important;
                font-weight: 600 !important;
            }

            /* Caja negra para la configuración de IA */
            .st-key-caja_ia_sidebar {
                background-color: #111111;
                border-radius: 14px;
                padding: 1rem;
                margin-bottom: 0.75rem;
            }
            .st-key-caja_ia_sidebar label,
            .st-key-caja_ia_sidebar label p,
            .st-key-caja_ia_sidebar svg {
                color: #ffffff !important;
                fill: #ffffff !important;
            }
            .st-key-caja_ia_sidebar input,
            .st-key-caja_ia_sidebar [data-baseweb="select"] span,
            .st-key-caja_ia_sidebar [data-baseweb="select"] div {
                color: #111111 !important;
                -webkit-text-fill-color: #111111 !important;
            }

            /* Botón de reiniciar sesión en la barra lateral */
            [data-testid="stSidebar"] div[data-testid="stButton"] button {
                background-color: #f5f5f5 !important;
                color: #111111 !important;
                border: 1px solid #DCDFE4 !important;
                border-radius: 999px !important;
                min-height: 40px !important;
                height: 40px !important;
                font-size: 0.84rem !important;
                font-weight: 600 !important;
                transition: all 0.2s ease !important;
            }
            [data-testid="stSidebar"] div[data-testid="stButton"] button:hover {
                background-color: #111111 !important;
                color: #ffffff !important;
                border-color: #111111 !important;
            }

            /* Color a la barra divider */
            [data-testid="stSidebar"] hr {
                border-color: #e3b09a !important;
                margin: 0.75rem 0 !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        # Encabezado en la barra
        st.markdown(
            """
            <div style="background-color: #111111; border-radius: 14px; padding: 1.1rem 1rem; margin-bottom: 1rem;">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.35rem;">
                    <span style="font-size: 1.35rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em;">DataLizer</span>
                    <span style="background-color: #e3b09a; color: #111111; font-size: 0.68rem; font-weight: 700; padding: 0.15rem 0.5rem; border-radius: 999px;">PY:ZERO</span>
                </div>
                <p style="margin: 0; font-size: 0.82rem; color: #cbd5e1; line-height: 1.35;">
                    Limpia, explora y visualiza datos
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Enlaces personalizados de navegación con iconos
        st.page_link(pg_inicio, label="Inicio", icon=":material/home:")
        st.page_link(pg_prep, label="Preparación", icon=":material/tune:")
        st.page_link(pg_analisis, label="Análisis", icon=":material/analytics:")
        st.divider()

        # Bloque de credenciales de Gemini e idioma de salida para los módulos de IA
        with st.container(key="caja_ia_sidebar"):
            clave_ingresada = st.text_input(
                "Clave API de Gemini",
                value=st.session_state.get("clave_api", ""),
                type="password",
                help="Opcional. Sin clave funciona todo el modo manual.",
            )
            st.session_state["clave_api"] = clave_ingresada

            st.session_state["idioma_ia"] = st.selectbox(
                "Idioma de salida (IA e informe)",
                options=["es", "en"],
                format_func=lambda x: "Español" if x == "es" else "English",
                index=0 if st.session_state.get("idioma_ia", "es") == "es" else 1,
            )

            if clave_ingresada and clave_ingresada.strip():
                with st.spinner("Verificando clave con Gemini..."):
                    cliente_valido = _verificar_clave_gemini(clave_ingresada.strip())
            else:
                cliente_valido = False

            if cliente_valido:
                punto_color = "#22C55E"
                texto_estado = "Gemini conectado · IA lista"
                borde_estado = "rgba(34, 197, 94, 0.35)"
            elif clave_ingresada and clave_ingresada.strip():
                punto_color = "#EF4444"
                texto_estado = "Clave inválida · Revisar formato"
                borde_estado = "rgba(239, 68, 68, 0.35)"
            else:
                punto_color = "#94A3B8"
                texto_estado = "Sin clave · Modo manual activo"
                borde_estado = "rgba(148, 163, 184, 0.3)"

            st.markdown(
                f"""
                <div style="
                    display: flex;
                    align-items: center;
                    gap: 8px;
                    margin-top: 0.5rem;
                    padding: 6px 10px;
                    border-radius: 999px;
                    background-color: rgba(255, 255, 255, 0.08);
                    border: 1px solid {borde_estado};
                    font-size: 0.76rem;
                    color: #F8FAFC;
                    font-weight: 500;
                ">
                    <span style="width: 8px; height: 8px; border-radius: 50%; background-color: {punto_color}; display: inline-block;"></span>
                    <span>{texto_estado}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Estado de progreso del flujo a medida que se avanza por las pantallas
        df_actual = st.session_state.get("df_trabajo")
        dataset_activo = st.session_state.get("nombre_dataset")
        acciones = st.session_state.get("acciones", [])
        hay_analisis = bool(st.session_state.get("interpretacion") or st.session_state.get("figuras"))

        paso1_ok = df_actual is not None and bool(dataset_activo)
        paso2_ok = len(acciones) > 0
        paso3_ok = hay_analisis

        c_bar1 = "#111111" if paso1_ok else "#DCDFE4"
        c_bar2 = "#111111" if paso2_ok else "#DCDFE4"
        c_bar3 = "#111111" if paso3_ok else "#DCDFE4"

        if paso1_ok:
            subtitulo_ds = f"{dataset_activo} · {len(df_actual):,} filas"
        else:
            subtitulo_ds = "No hay dataset cargado"

        html_estado = (
            '<div style="background-color: #f5f5f5; border-radius: 14px; padding: 0.9rem 1rem; margin-bottom: 0.75rem;">'
            '<div style="font-size: 0.84rem; font-weight: 600; color: #111111; margin-bottom: 2px; '
            'white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">'
            f"{subtitulo_ds}</div>"
            '<div style="font-size: 0.75rem; color: #64748B; margin-bottom: 0.7rem;">'
            f"{len(acciones)} limpieza(s) · {'Análisis listo' if paso3_ok else 'Pendiente de analizar'}</div>"
            '<div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px;">'
            f'<div><div style="height: 4px; border-radius: 999px; background-color: {c_bar1}; margin-bottom: 4px;"></div>'
            '<div style="font-size: 0.7rem; color: #64748B; text-align: center;">Datos</div></div>'
            f'<div><div style="height: 4px; border-radius: 999px; background-color: {c_bar2}; margin-bottom: 4px;"></div>'
            '<div style="font-size: 0.7rem; color: #64748B; text-align: center;">Limpieza</div></div>'
            f'<div><div style="height: 4px; border-radius: 999px; background-color: {c_bar3}; margin-bottom: 4px;"></div>'
            '<div style="font-size: 0.7rem; color: #64748B; text-align: center;">Análisis</div></div>'
            "</div>"
            "</div>"
        )
        st.markdown(html_estado, unsafe_allow_html=True)

        # Limpia datos del análisis actual conservando la clave API y el idioma elegidos
        if st.button("Reiniciar análisis", key="btn_reiniciar_sesion", use_container_width=True):
            clave_guardada = st.session_state.get("clave_api", "")
            idioma_guardado = st.session_state.get("idioma_ia", "es")
            st.session_state.clear()
            st.session_state["clave_api"] = clave_guardada
            st.session_state["idioma_ia"] = idioma_guardado
            st.switch_page(pg_inicio)

        st.divider()

        st.caption(
            "**Aviso de privacidad:** En el nivel gratuito de Gemini, solo se "
            "envían la ficha técnica, 5 filas de muestra y métricas; nunca el "
            "dataset completo."
        )


# Llama a la barra lateral y ejecuta la vista correspondiente a la ruta activa
barra_lateral()
navegacion.run()

# Pie de página global compartido por todas las pantallas
st.markdown(
    """
    <div style="border-top: 1px solid #E2E8F0; padding-top: 1rem; margin-top: 1.5rem; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; font-size: 0.82rem; color: #64748B; gap: 0.5rem;">
        <span><strong>DataLizer</strong> · Equipo Py:Zero</span>
        <span>Formatos soportados: CSV · XLSX · Hasta 20 MB</span>
    </div>
    """,
    unsafe_allow_html=True,
)