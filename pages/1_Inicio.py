import streamlit as st
import pandas as pd
from datos import DEMOS, cargar_archivo, cargar_demo, crear_ficha


# Fondo degradado suave y cabecera transparente (solo la coloqué en esta pag)
st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(135deg, var(--dl-fondo) 70%, var(--dl-degradado) 100%);
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def usar_dataset(df: pd.DataFrame, nombre: str) -> None:
    """
    Guarda el dataset elegido en `session_state`, genera su ficha inicial y reinicia el progreso anterior.
    Ojo: No borra `clave_api`, `idioma_ia` ni `contexto` para que el usuario no pierda lo que ya escribió.
    """
    st.session_state["df_original"] = df
    st.session_state["nombre_dataset"] = nombre

    # Se crean dos copias independientes para no alterar los datos originales al limpiar o filtrar
    st.session_state["df_limpio"] = df.copy()
    st.session_state["df_trabajo"] = df.copy()

    # Ficha técnica inicial calculada por datos.crear_ficha (Rol 1)
    st.session_state["ficha"] = crear_ficha(df)

    # Limpia resultados de análisis previos para arrancar desde cero con el nuevo archivo
    st.session_state["acciones"] = []
    st.session_state["problemas"] = None
    st.session_state["filtros"] = {}
    st.session_state["filtro_columna"] = None
    st.session_state["metricas"] = None
    st.session_state["figuras"] = []
    st.session_state["figuras_pedidas"] = []
    st.session_state["interpretacion"] = None
    st.session_state["espec_explorada"] = None
    st.session_state["espec_chat"] = None
    st.session_state["chat_analisis"] = []
    st.session_state["firma_interpretacion"] = None
    st.session_state["decision"] = None


def tarjeta_dataset(
    titulo: str,
    descripcion: str,
    key: str,
    color: str = "var(--dl-superficie)",
    color_desc: str = "var(--dl-texto-sec)",
) -> bool:
    """
    Dibuja una tarjeta de la galería de ejemplos y devuelve True si se presiona su botón.
    Ojo: Cada tarjeta necesita una `key` única porque el CSS se inyecta apuntando a `.st-key-{key}`.
    """
    st.markdown(
        f"""
        <style>
        .st-key-{key} {{
            background-color: {color};
            border: 1px solid var(--dl-borde);
            border-radius: 18px;
            padding: 1.35rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    with st.container(key=key):
        st.markdown(
            f"""
            <div style="margin-bottom: 0.9rem;">
                <div style="height: 46px; display: flex; align-items: flex-start; margin-bottom: 0.55rem;">
                    <div style="font-size: 1.08rem; font-weight: 700; color: var(--dl-texto); line-height: 1.25;">
                        {titulo}
                    </div>
                </div>
                <div style="height: 54px; font-size: 0.88rem; color: {color_desc}; line-height: 1.4; overflow: hidden;">
                    {descripcion}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return st.button(
            "Usar este dataset",
            key=f"btn_{key}",
            type="primary",
            width="stretch",
        )


# ---- SECCIÓN 1: LOGO Y TÍTULO ----

tema_actual = st.session_state.get("tema_activo") or getattr(getattr(st.context, "theme", None), "type", None) or "light"
logo_inicio = (
    "assets/logo_datalizer_oscuro.svg"
    if tema_actual == "dark"
    else "assets/logo_datalizer_claro.svg"
)

# Se usan 3 columnas para colocar el logo centrado
_, col_centro, _ = st.columns([2, 1, 2])
with col_centro:
    st.image(logo_inicio, width="stretch")

st.markdown(
    """
    <div style="text-align: center; margin-top: 0.5rem; margin-bottom: 2.5rem;">
    <h1 style="margin: 0 0 0.5rem 0; font-size: 2.5rem; font-weight: 600; color: var(--dl-texto);">
    ¡Hello, Bienvenida/o a DataLizer!
    </h1>
    <p style="margin: 0; font-size: 1.15rem; color: var(--dl-texto-sec);">
    Explora un dataset de prueba o sube el tuyo para empezar a analizar ahora. ¿Comenzamos?
    </p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ---- SECCIÓN 2: GALERÍA DE DATASETS DE PRUEBA ----

# Estilos para que los botones de las 4 tarjetas mantengan la misma altura (52px) que en Preparación y Análisis
st.markdown(
    """
    <style>
    .st-key-contenedor_galeria {
        background-color: transparent;
        padding: 0;
        margin-top: 0.5rem;
    }

    .st-key-contenedor_galeria div[data-testid="stButton"] button {
        background-color: var(--dl-primario) !important;
        color: var(--dl-sobre-primario) !important;
        border: none !important;
        border-radius: 999px !important;
        min-height: 52px !important;
        height: 52px !important;
        font-size: 0.94rem !important;
        font-weight: 600 !important;
    }

    .st-key-contenedor_galeria div[data-testid="stButton"] button p {
        color: var(--dl-sobre-primario) !important;
    }

    .st-key-contenedor_galeria div[data-testid="stButton"] button:hover {
        opacity: 0.9;
        color: var(--dl-sobre-primario) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.container(key="contenedor_galeria"):
    columnas = st.columns(len(DEMOS))

    for indice, (nombre_demo, info) in enumerate(DEMOS.items()):
        with columnas[indice]:
            if tarjeta_dataset(
                titulo=nombre_demo,
                descripcion=info["descripcion"],
                key=f"demo_{indice}",
                color="var(--dl-superficie)",
            ):
                try:
                    df = cargar_demo(nombre_demo)
                    usar_dataset(df, nombre_demo)
                    st.switch_page("pages/2_Preparacion.py")
                except ValueError as error:
                    st.error(str(error))


# ---- SECCIÓN 3: SUBIDA DE ARCHIVO PROPIO ----

# Estilos de la tarjeta translúcida, zona de arrastre y caja de contexto a 52px de alto
st.markdown(
    """
    <style>
    .st-key-contenedor_subida {
        background-color: var(--dl-superficie);
        border: 1px solid var(--dl-borde);
        border-radius: 24px;
        padding: 1.75rem;
        margin-top: 1.5rem;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
    }

    .st-key-contenedor_subida [data-testid="stFileUploaderDropzone"] {
        background-color: var(--dl-superficie);
        border: 1.5px dashed var(--dl-borde-2);
        border-radius: 14px;
        padding: 1.15rem;
    }

    .st-key-contenedor_subida [data-testid="stFileUploaderDropzone"] button {
        border-radius: 999px !important;
        min-height: 44px !important;
        padding: 0 18px !important;
        font-weight: 600 !important;
    }

    .st-key-contenedor_subida [data-testid="stTextInput"] [data-baseweb="input"],
    .st-key-contenedor_subida [data-testid="stTextInput"] > div > div {
        min-height: 52px !important;
        height: 52px !important;
        border-radius: 14px !important;
        border-color: var(--dl-borde) !important;
        background-color: var(--dl-superficie) !important;
        align-items: center !important;
    }

    .st-key-contenedor_subida [data-testid="stTextInput"] input {
        min-height: 48px !important;
        height: 48px !important;
        font-size: 0.95rem !important;
        color: var(--dl-texto) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.container(key="contenedor_subida"):
    st.markdown(
        """
        <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
            <h3 style="margin: 0; font-size: 1.25rem; color: var(--dl-texto);">Subir archivo propio</h3>
            <span style="
                background-color: var(--dl-chip);
                color: var(--dl-chip-texto);
                border-radius: 999px;
                padding: 0.1rem 0.65rem;
                font-size: 0.75rem;
                font-weight: 700;
            ">CSV / EXCEL</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_izq, col_der = st.columns([1.4, 1], gap="large")

    with col_izq:
        # Ojo: El límite real de carga lo controla .streamlit/config.toml (maxUploadSize = 20) se debe modificar allá
        archivo_subido = st.file_uploader(
            "Arrastra o selecciona un archivo CSV o Excel (máx. 20 MB)",
            type=["csv", "xlsx"],
        )

    with col_der:
        # Este texto viaja luego a Gemini como contexto del dominio del dataset.
        # El widget usa su propia key (w_contexto) porque Streamlit la borra al salir de Inicio;
        # "contexto" conserva el texto para las demás páginas
        if "w_contexto" not in st.session_state:
            st.session_state["w_contexto"] = st.session_state.get("contexto", "")
        st.session_state["contexto"] = st.text_input(
            "Contexto del dataset (opcional)",
            key="w_contexto",
            placeholder="Ej. Registros mensuales de consumo eléctrico y de agua",
            help="Aplica tanto para la galería como para archivos subidos.",
        )

        if archivo_subido is not None:
            try:
                df_subido = cargar_archivo(archivo_subido)
                usar_dataset(df_subido, archivo_subido.name)
                st.switch_page("pages/2_Preparacion.py")
            except ValueError as error:
                st.error(str(error))