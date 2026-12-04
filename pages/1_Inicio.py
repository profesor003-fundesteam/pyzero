import streamlit as st
import pandas as pd
from datos import DEMOS, RUTA_DATOS, crear_ficha

# --- DEBO INTEGRAR ---
# Cuando Rol 1 (Noel) termine `cargar_archivo` y `cargar_demo` en datos.py,
# descomentar la siguiente línea y eliminar `leer_dataset_local`:
# from datos import cargar_archivo, cargar_demo


@st.cache_data
def leer_dataset_local(nombre_archivo: str) -> pd.DataFrame:
    """
    Lee un CSV de ejemplo desde RUTA_DATOS y lo deja en caché.
    Ojo: Mientras Rol 1 termina `cargar_demo`, lee el archivo real indicado en DEMOS.
    """
    ruta_oficial = RUTA_DATOS / nombre_archivo
    if not ruta_oficial.exists():
        archivos_en_data = [f.name for f in RUTA_DATOS.glob("*")] if RUTA_DATOS.exists() else []
        raise FileNotFoundError(
            f"No se encontró '{nombre_archivo}' en '{RUTA_DATOS}'. "
            f"Archivos disponibles: {archivos_en_data}"
        )
    return pd.read_csv(ruta_oficial)

# Fondo degradado suave y cabecera transparente (solo la coloqué en esta pag)
st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(135deg, #f5f5f5 70%, #e3b09a 100%);
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def usar_dataset(df: pd.DataFrame, nombre: str, perfil_sugerido: str | None = None) -> None:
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
    st.session_state["metricas"] = None
    st.session_state["figuras"] = []
    st.session_state["figuras_pedidas"] = []
    st.session_state["interpretacion"] = None
    st.session_state["espec_explorada"] = None
    st.session_state["espec_chat"] = None

    if perfil_sugerido:
        st.session_state["decision"] = {
            "perfil": perfil_sugerido,
            "roles": {},
            "origen": "demo",
            "justificacion": "",
        }
    else:
        st.session_state["decision"] = None


def tarjeta_dataset(
    titulo: str,
    descripcion: str,
    perfil: str,
    key: str,
    color: str = "#ffffff",
    pastilla: str = "#864e5a96",
    color_desc: str = "#64748B",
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
            border: 1px solid #DCDFE4;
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
                    <div style="font-size: 1.08rem; font-weight: 700; color: #111111; line-height: 1.25;">
                        {titulo}
                    </div>
                </div>
                <span style="
                    display: inline-block;
                    background-color: {pastilla};
                    color: #ffffff;
                    border-radius: 999px;
                    padding: 0.15rem 0.9rem;
                    font-size: 0.8rem;
                    font-weight: 600;
                    margin-bottom: 0.75rem;
                ">
                    Perfil: {perfil}
                </span>
                <div style="height: 42px; font-size: 0.88rem; color: {color_desc}; line-height: 1.4; overflow: hidden;">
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
            use_container_width=True,
        )


# ---- SECCIÓN 1: LOGO Y TÍTULO ----

# Se usan 3 columnas para colocar el logo centrado
_, col_centro, _ = st.columns([2, 1, 2])
with col_centro:
    st.image("assets/logo_datalizer.png", use_container_width=True)

st.markdown(
    """
    <div style="text-align: center; margin-top: 0.5rem; margin-bottom: 2.5rem;">
    <h1 style="margin: 0 0 0.5rem 0; font-size: 2.5rem; font-weight: 600; color: #111111;">
    ¡Hello, Bienvenida/o a DataLizer!
    </h1>
    <p style="margin: 0; font-size: 1.15rem; color: #64748B;">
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
        background-color: #111111 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 999px !important;
        min-height: 52px !important;
        height: 52px !important;
        font-size: 0.94rem !important;
        font-weight: 600 !important;
    }

    .st-key-contenedor_galeria div[data-testid="stButton"] button p {
        color: #ffffff !important;
    }

    .st-key-contenedor_galeria div[data-testid="stButton"] button:hover {
        background-color: #333333 !important;
        color: #ffffff !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.container(key="contenedor_galeria"):
    columnas = st.columns(len(DEMOS))
    pastillas = ["#e3b09ac1", "#864e5a96"]

    for indice, (nombre_demo, info) in enumerate(DEMOS.items()):
        with columnas[indice]:
            perfil_etiqueta = info["perfil"].capitalize()
            if tarjeta_dataset(
                titulo=nombre_demo,
                descripcion=info["descripcion"],
                perfil=perfil_etiqueta,
                key=f"demo_{indice}",
                color="#ffffff",
                pastilla=pastillas[indice % 2],
            ):
                try:
                    # --- DEBO INTEGRAR ---
                    # Reemplazar `leer_dataset_local(info["archivo"])` por `cargar_demo(nombre_demo)`
                    # cuando Rol 1 elimine `_ejemplo()` en datos.py:
                    df = leer_dataset_local(info["archivo"])
                    usar_dataset(df, nombre_demo, perfil_sugerido=info["perfil"])
                    st.switch_page("pages/2_Preparacion.py")
                except FileNotFoundError as error:
                    st.error(str(error))


# ---- SECCIÓN 3: SUBIDA DE ARCHIVO PROPIO ----

# Estilos de la tarjeta translúcida, zona de arrastre y caja de contexto a 52px de alto
st.markdown(
    """
    <style>
    .st-key-contenedor_subida {
        background-color: rgba(255, 255, 255, 0.72);
        border: 1px solid #DCDFE4;
        border-radius: 24px;
        padding: 1.75rem;
        margin-top: 1.5rem;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
    }

    .st-key-contenedor_subida [data-testid="stFileUploaderDropzone"] {
        background-color: #ffffff;
        border: 1.5px dashed #CBD5E1;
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
        border-color: #DCDFE4 !important;
        background-color: #ffffff !important;
        align-items: center !important;
    }

    .st-key-contenedor_subida [data-testid="stTextInput"] input {
        min-height: 48px !important;
        height: 48px !important;
        font-size: 0.95rem !important;
        color: #111111 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.container(key="contenedor_subida"):
    st.markdown(
        """
        <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
            <h3 style="margin: 0; font-size: 1.25rem; color: #111111;">Subir archivo propio</h3>
            <span style="
                background-color: #864e5a96;
                color: #ffffff;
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
        # Ojo: El límite real de carga lo controla .streamlit/config.toml (maxUploadSize = 20)
        archivo_subido = st.file_uploader(
            "Arrastra o selecciona un archivo CSV o Excel (máx. 20 MB)",
            type=["csv", "xlsx"],
        )

    with col_der:
        # Este texto viaja luego a Gemini como contexto del dominio del dataset
        st.session_state["contexto"] = st.text_input(
            "Contexto del dataset (opcional)",
            value=st.session_state.get("contexto", ""),
            placeholder="Ej. Registros mensuales de consumo eléctrico y de agua",
            help="Aplica tanto para la galería como para archivos subidos.",
        )

        if archivo_subido is not None:
            try:
                # --- DEBO INTEGRAR ---
                # Reemplazar este bloque por `df_subido = cargar_archivo(archivo_subido)`
                # cuando Rol 1 termine esa función en datos.py:
                if archivo_subido.name.lower().endswith(".csv"):
                    df_subido = pd.read_csv(archivo_subido)
                else:
                    df_subido = pd.read_excel(archivo_subido)

                usar_dataset(df_subido, archivo_subido.name)
                st.switch_page("pages/2_Preparacion.py")

            except Exception as error:
                st.error(f"No se pudo leer el archivo: {error}")