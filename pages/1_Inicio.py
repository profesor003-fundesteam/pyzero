import streamlit as st
import pandas as pd


@st.cache_data
def leer_dataset_local(ruta: str) -> pd.DataFrame:
    """
    Lee un CSV de ejemplo desde el disco y lo deja en caché para no releerlo cada vez que se recargue Streamlit.
    Ojo: Asume que el archivo usa coma como separador y codificación UTF-8.
    """
    # --- DEBO INTEGRAR---
    # Si el módulo de datos (Rol 1) tiene un lector unificado con detección de separador,
    # reemplazar pd.read_csv(ruta) por esa función:
    return pd.read_csv(ruta)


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


def usar_dataset(df: pd.DataFrame, nombre: str) -> None:
    """
    Guarda el dataset elegido en `session_state` y reinicia todo el progreso anterior.
    Ojo: No borra `clave_api`, `idioma_ia` ni `contexto` para que el usuario no pierda lo que ya escribió.
    """
    st.session_state["df_original"] = df
    st.session_state["nombre_dataset"] = nombre

    # Se crean dos copias independientes para no alterar los datos originales al limpiar o filtrar
    st.session_state["df_limpio"] = df.copy()
    st.session_state["df_trabajo"] = df.copy()

    # Limpia resultados de análisis previos para arrancar desde cero con el nuevo archivo
    st.session_state["acciones"] = []
    st.session_state["problemas"] = None
    st.session_state["filtros"] = {}
    st.session_state["decision"] = None
    st.session_state["metricas"] = None
    st.session_state["figuras"] = []
    st.session_state["figuras_pedidas"] = []
    st.session_state["interpretacion"] = None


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
            <h3 style="margin: 0 0 0.45rem 0; font-size: 1.2rem; color: #111111;">{titulo}</h3>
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
            <p style="margin: 0 0 1rem 0; font-size: 0.92rem; color: {color_desc}; line-height: 1.45;">
                {descripcion}
            </p>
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
    col1, col2, col3, col4 = st.columns(4)

    # --- DEBO INTEGRAR---
    # Aquí van los 4 datasets reales del catálogo (títulos, descripciones, perfiles y rutas CSV).
    # Por ahora las 4 tarjetas apuntan temporalmente a "consumos.csv":
    #Debo añadir la funcion del rol 1
    with col1:
        if tarjeta_dataset(
            titulo="(Prueba 1)",
            descripcion="Aquí va la descripción",
            perfil="Temporal",
            key="btn_uno",
            color="#ffffff",
            pastilla="#e3b09ac1",
        ):
            df = leer_dataset_local("consumos.csv")
            usar_dataset(df, "Consumo de agua")
            st.switch_page("pages/2_Preparacion.py")

    with col2:
        if tarjeta_dataset(
            titulo="(Prueba 2)",
            descripcion="Aquí va la descripción",
            perfil="Temporal",
            key="btn_dos",
            color="#ffffff",
            pastilla="#864e5a96",
        ):
            df = leer_dataset_local("consumos.csv")
            usar_dataset(df, "Consumo eléctrico")
            st.switch_page("pages/2_Preparacion.py")

    with col3:
        if tarjeta_dataset(
            titulo="(Prueba 3)",
            descripcion="Aquí va la descripción",
            perfil="Temporal",
            key="btn_tres",
            color="#ffffff",
            pastilla="#e3b09ac1",
        ):
            df = leer_dataset_local("consumos.csv")
            usar_dataset(df, "Consumo eléctrico")
            st.switch_page("pages/2_Preparacion.py")

    with col4:
        if tarjeta_dataset(
            titulo="(Prueba 4)",
            descripcion="Aquí va la descripción",
            perfil="Temporal",
            key="btn_cuatro",
            color="#ffffff",
            pastilla="#864e5a96",
        ):
            df = leer_dataset_local("consumos.csv")
            usar_dataset(df, "Consumo eléctrico")
            st.switch_page("pages/2_Preparacion.py")


# ---- SECCIÓN 3: SUBIDA DE ARCHIVO PROPIO (versión beta, no muy funcional actualmente) ----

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
        # Ojo: Aunque el texto menciona 20 MB, el límite real de carga (aunque es el mismo) lo controla config.toml (maxUploadSize) asi que se debe modificar la capacidad allá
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
                # --- DEBO INTEGRAR: ---
                # Aquí va la función cargar_archivo(archivo_subido) del módulo de datos (Rol 1)
                # con validación de tamaño, hojas de Excel y separadores.
                # Por ahora lee directo con pandas:
                if archivo_subido.name.lower().endswith(".csv"):
                    df_subido = pd.read_csv(archivo_subido)
                else:
                    df_subido = pd.read_excel(archivo_subido)

                usar_dataset(df_subido, archivo_subido.name)
                st.switch_page("pages/2_Preparacion.py")

            except Exception as error:
                st.error(f"No se pudo leer el archivo: {error}")