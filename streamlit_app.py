import base64
import html

import streamlit as st

from ia import verificar_clave


@st.cache_data(show_spinner=False, ttl=600)
def _verificar_clave_gemini(clave: str) -> bool:
    """Valida la clave con ia.verificar_clave (Rol 4) sin gastar cuota de generación."""
    return verificar_clave(clave)


@st.cache_data(show_spinner=False)
def _logo_base64(ruta: str) -> str:
    """Lee el logo PNG y lo codifica en base64 para incrustarlo en el HTML de la barra lateral."""
    with open(ruta, "rb") as archivo:
        return base64.b64encode(archivo.read()).decode("ascii")


# Configuración global de la ventana; debe ejecutarse antes que cualquier otro comando de Streamlit
st.set_page_config(
    page_title="DataLizer. Limpia, explora y visualiza datos",
    page_icon="assets/favicon_datalizer_512.png",
    layout="wide",
)

# Inicializa el estado del interruptor usando el tema del navegador como valor inicial
if "tema_persistente" not in st.session_state:
    tema_sistema = getattr(getattr(st.context, "theme", None), "type", None) or "light"
    st.session_state["tema_persistente"] = tema_sistema == "dark"

# El interruptor guarda su valor directamente en "tema_persistente" mediante key;
# pasarle value= hacía que Streamlit lo recreara y se perdiera uno de cada dos clics
with st.container(key="barra_tema_global"):
    st.toggle("Tema", key="tema_persistente", label_visibility="collapsed")

es_oscuro = bool(st.session_state["tema_persistente"])
st.session_state["tema_activo"] = "dark" if es_oscuro else "light"
# El encabezado de la barra lateral usa --dl-hero (azul oscuro en ambos temas), por eso
# siempre se usa la versión oscura del logo horizontal, que mantiene buen contraste sobre ese fondo
ruta_logo = "assets/logo_datalizer_horizontal_oscuro.png"

# Sincroniza el tema nativo de Streamlit (inputs, menús, tablas) con el interruptor propio:
# si no coinciden, pulsa en segundo plano la opción Light/Dark del menú ⋮ de Streamlit.
# El selector nativo se oculta para que el interruptor sea el único control de tema.
tema_nativo = "Dark" if es_oscuro else "Light"
st.html(
    f"""
    <style>
    [data-testid="stThemeSwitcher"] {{ display: none !important; }}
    body.dl-sincronizando [data-testid="stMainMenuPopover"] {{ visibility: hidden !important; }}
    </style>
    <script>
    (async () => {{
        const deseado = "{tema_nativo.lower()}";
        const app = document.querySelector(".stApp");
        if (!app || getComputedStyle(app).colorScheme === deseado) return;
        const esperar = async (selector) => {{
            for (let i = 0; i < 40; i++) {{
                const elemento = document.querySelector(selector);
                if (elemento) return elemento;
                await new Promise((r) => setTimeout(r, 50));
            }}
            return null;
        }};
        const menu = await esperar('[data-testid="stMainMenuButton"]');
        if (!menu) return;
        document.body.classList.add("dl-sincronizando");
        try {{
            menu.click();
            const opcion = await esperar('[data-testid="stMainMenuItem-theme-{tema_nativo}"]');
            if (opcion) opcion.click();
            const pausa = (ms) => new Promise((r) => setTimeout(r, ms));
            for (let i = 0; i < 10; i++) {{
                await pausa(100);
                const ventana = document.querySelector('[data-testid="stMainMenuPopover"]');
                if (!ventana) break;
                ventana.dispatchEvent(new KeyboardEvent("keydown", {{ key: "Escape", code: "Escape", bubbles: true }}));
            }}
        }} finally {{
            document.body.classList.remove("dl-sincronizando");
        }}
    }})();
    </script>
    """,
    unsafe_allow_javascript=True,
)

# Definición central de la Paleta C (Índigo + Teal) para modo claro y oscuro

TONOS_DATALIZER = {
    "light": {
        "--dl-fondo": "#F6F8FB",
        "--dl-superficie": "#FFFFFF",
        "--dl-superficie-2": "#EEF2F8",
        "--dl-borde": "#DCE3EE",
        "--dl-borde-2": "#B8C3D6",
        "--dl-texto": "#1F2350",
        "--dl-texto-sec": "#58607A",
        "--dl-primario": "#5145CE",
        "--dl-sobre-primario": "#FFFFFF",
        "--dl-hero": "#1F2350",
        "--dl-hero-texto": "#FFFFFF",
        "--dl-hero-texto-sec": "#B7C0DA",
        "--dl-chip": "#D5F2EF",
        "--dl-chip-texto": "#0B6B69",
        "--dl-degradado": "#CDEFEA",
    },
    "dark": {
        "--dl-fondo": "#0F1424",
        "--dl-superficie": "#182036",
        "--dl-superficie-2": "#212B45",
        "--dl-borde": "#2E3A58",
        "--dl-borde-2": "#465577",
        "--dl-texto": "#EAF0FA",
        "--dl-texto-sec": "#9EA9BF",
        "--dl-primario": "#6D64E8",
        "--dl-sobre-primario": "#FFFFFF",
        "--dl-hero": "#0A0E1A",
        "--dl-hero-texto": "#EAF0FA",
        "--dl-hero-texto-sec": "#9EA9BF",
        "--dl-chip": "#0F3B3C",
        "--dl-chip-texto": "#7EE8DA",
        "--dl-degradado": "#123A44",
    },
}

paleta_elegida = TONOS_DATALIZER["dark" if es_oscuro else "light"]
vars_css = "".join(f"{k}: {v};" for k, v in paleta_elegida.items())
st.markdown(
    f"""
    <style>
    :root {{ {vars_css} }}

    /* Fondo general, encabezado y barra lateral */
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    [data-testid="stHeader"] {{
        background-color: var(--dl-fondo) !important;
        color: var(--dl-texto) !important;
    }}

    [data-testid="stSidebar"] {{
        background-color: var(--dl-superficie) !important;
        color: var(--dl-texto) !important;
    }}

    /* Inputs, selectboxes y menús desplegables nativos */
    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div,
    [data-baseweb="base-input"] > input,
    [data-baseweb="popover"] ul,
    [data-baseweb="menu"] {{
        background-color: var(--dl-superficie) !important;
        color: var(--dl-texto) !important;
        border-color: var(--dl-borde) !important;
    }}

    [data-baseweb="menu"] li:hover {{
        background-color: var(--dl-superficie-2) !important;
    }}

    /* Etiquetas, descripciones, captions y textos del cargador en gris secundario */
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] *,
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] *,
    [data-testid="stFileUploaderDropzone"] span,
    [data-testid="stFileUploaderDropzone"] small,
    [data-testid="stFileUploaderDropzone"] div,
    .stMarkdown small {{
        color: var(--dl-texto-sec) !important;
        -webkit-text-fill-color: var(--dl-texto-sec) !important;
    }}

    /* Placeholders en gris secundario */
    input::placeholder,
    textarea::placeholder {{
        color: var(--dl-texto-sec) !important;
        -webkit-text-fill-color: var(--dl-texto-sec) !important;
        opacity: 0.85 !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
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
    "filtro_columna": None,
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
                border: 1px solid var(--dl-borde) !important;
                overflow-y: auto !important;
            }

            /* Modifica el tamaño y padding general para todos los enlaces del menú */
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
                padding: 0.65rem 0.95rem !important;
                border-radius: 10px !important;
                margin-bottom: 0.25rem !important;
                transition: background-color 0.2s ease !important;
            }

            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span {
                color: var(--dl-texto) !important;
            }

            /* Estado activo y Hover en color primario */
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"],
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
                background-color: var(--dl-primario) !important;
            }

            /* Texto e ícono sobre el color primario cuando está activo o en hover */
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] p,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] span,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] svg,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover p,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover span,
            [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover svg {
                color: var(--dl-sobre-primario) !important;
                fill: var(--dl-sobre-primario) !important;
                font-weight: 600 !important;
            }

            /* Caja hero para la configuración de IA */
            .st-key-caja_ia_sidebar {
                background-color: var(--dl-hero);
                border: 1px solid var(--dl-borde);
                border-radius: 14px;
                padding: 1rem;
                margin-bottom: 0.75rem;
            }
            .st-key-caja_ia_sidebar label,
            .st-key-caja_ia_sidebar label p,
            .st-key-caja_ia_sidebar svg {
                color: var(--dl-hero-texto) !important;
                fill: var(--dl-hero-texto) !important;
            }
            .st-key-caja_ia_sidebar input,
            .st-key-caja_ia_sidebar [data-baseweb="select"] span,
            .st-key-caja_ia_sidebar [data-baseweb="select"] div {
                color: var(--dl-texto) !important;
                -webkit-text-fill-color: var(--dl-texto) !important;
            }

            /* Botón de reiniciar sesión en la barra lateral */
            [data-testid="stSidebar"] div[data-testid="stButton"] button {
                background-color: var(--dl-superficie-2) !important;
                color: var(--dl-texto) !important;
                border: 1px solid var(--dl-borde) !important;
                border-radius: 999px !important;
                min-height: 40px !important;
                height: 40px !important;
                font-size: 0.84rem !important;
                font-weight: 600 !important;
                transition: all 0.2s ease !important;
            }
            [data-testid="stSidebar"] div[data-testid="stButton"] button:hover {
                background-color: var(--dl-primario) !important;
                color: var(--dl-sobre-primario) !important;
                border-color: var(--dl-primario) !important;
            }

            /* Color a la barra divider */
            [data-testid="stSidebar"] hr {
                border-color: var(--dl-primario) !important;
                margin: 0.75rem 0 !important;
            }

            /* Píldora flotante perfectamente centrada en horizontal y vertical */
            .st-key-barra_tema_global {
                position: fixed !important;
                top: 3.6rem !important;
                right: 2.2rem !important;
                z-index: 999990 !important;
                background-color: var(--dl-superficie) !important;
                border: 1px solid var(--dl-borde) !important;
                border-radius: 999px !important;
                padding: 0 14px !important;
                height: 38px !important;
                width: auto !important;
                display: flex !important;
                align-items: center !important;
                justify-content: center !important;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08) !important;
            }

            .st-key-barra_tema_global [data-testid="stCheckbox"] {
                margin: 0 !important;
                padding: 0 !important;
                display: flex !important;
                align-items: center !important;
            }

            .st-key-barra_tema_global [data-testid="stCheckbox"] label {
                display: flex !important;
                align-items: center !important;
                justify-content: center !important;
                gap: 10px !important;
                margin: 0 !important;
                padding: 0 !important;
                height: 36px !important;
                line-height: 1 !important;
            }

            /* Sol minimalista (izquierda) */
            .st-key-barra_tema_global [data-testid="stCheckbox"] label::before {
                content: "";
                width: 16px;
                height: 16px;
                flex-shrink: 0;
                background-repeat: no-repeat;
                background-position: center;
                background-size: contain;
                background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%235145CE' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='4'/%3E%3Cpath d='M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41'/%3E%3C/svg%3E");
            }

            /* Luna minimalista (derecha) */
            .st-key-barra_tema_global [data-testid="stCheckbox"] label::after {
                content: "";
                width: 15px;
                height: 15px;
                flex-shrink: 0;
                background-repeat: no-repeat;
                background-position: center;
                background-size: contain;
                background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%239EA9BF' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z'/%3E%3C/svg%3E");
            }

            /* Oculta el contenedor vacío del texto "Tema" */
            .st-key-barra_tema_global [data-testid="stCheckbox"] label > div:last-child {
                display: none !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        # Encabezado en la barra con el logo horizontal
        with st.container():
            st.markdown(
                f"""
                <div style="background-color: var(--dl-hero); border: 1px solid var(--dl-borde); border-radius: 14px; padding: 1.1rem 1rem; margin-bottom: 1rem;">
                    <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.35rem;">
                        <img src="data:image/png;base64,{_logo_base64(ruta_logo)}" alt="DataLizer" style="height: 30px; width: auto;">
                        <span style="background-color: var(--dl-chip); color: var(--dl-chip-texto); font-size: 0.68rem; font-weight: 700; padding: 0.15rem 0.55rem; border-radius: 999px;">PY:ZERO</span>
                    </div>
                    <p style="margin: 0; font-size: 0.82rem; color: var(--dl-hero-texto-sec); line-height: 1.35;">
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

        # Bloque de credenciales de Gemini e idioma de salida para los módulos de IA.
        # Los widgets guardan su valor con key (clave_api, idioma_ia); usar value= o index=
        # hacía que Streamlit los recreara y se perdiera uno de cada dos cambios
        with st.container(key="caja_ia_sidebar"):
            clave_ingresada = st.text_input(
                "Clave API de Gemini",
                key="clave_api",
                type="password",
                help="Opcional. Sin clave funciona todo el modo manual.",
            )

            st.selectbox(
                "Idioma de salida (IA e informe)",
                options=["es", "en"],
                format_func=lambda x: "Español" if x == "es" else "English",
                key="idioma_ia",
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
                texto_estado = "Clave rechazada por Gemini · Revísala"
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
                    color: var(--dl-hero-texto);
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

        c_bar1 = "var(--dl-primario)" if paso1_ok else "var(--dl-borde)"
        c_bar2 = "var(--dl-primario)" if paso2_ok else "var(--dl-borde)"
        c_bar3 = "var(--dl-primario)" if paso3_ok else "var(--dl-borde)"

        if paso1_ok:
            subtitulo_ds = f"{html.escape(str(dataset_activo))} · {len(df_actual):,} filas"
        else:
            subtitulo_ds = "No hay dataset cargado"

        html_estado = (
            '<div style="background-color: var(--dl-superficie-2); border: 1px solid var(--dl-borde); border-radius: 14px; padding: 0.9rem 1rem; margin-bottom: 0.75rem;">'
            '<div style="font-size: 0.84rem; font-weight: 600; color: var(--dl-texto); margin-bottom: 2px; '
            'white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">'
            f"{subtitulo_ds}</div>"
            '<div style="font-size: 0.75rem; color: var(--dl-texto-sec); margin-bottom: 0.7rem;">'
            f"{len(acciones)} limpieza(s) · {'Análisis listo' if paso3_ok else 'Pendiente de analizar'}</div>"
            '<div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px;">'
            f'<div><div style="height: 4px; border-radius: 999px; background-color: {c_bar1}; margin-bottom: 4px;"></div>'
            '<div style="font-size: 0.7rem; color: var(--dl-texto-sec); text-align: center;">Datos</div></div>'
            f'<div><div style="height: 4px; border-radius: 999px; background-color: {c_bar2}; margin-bottom: 4px;"></div>'
            '<div style="font-size: 0.7rem; color: var(--dl-texto-sec); text-align: center;">Limpieza</div></div>'
            f'<div><div style="height: 4px; border-radius: 999px; background-color: {c_bar3}; margin-bottom: 4px;"></div>'
            '<div style="font-size: 0.7rem; color: var(--dl-texto-sec); text-align: center;">Análisis</div></div>'
            "</div>"
            "</div>"
        )
        st.markdown(html_estado, unsafe_allow_html=True)

        # Limpia datos del análisis actual conservando la clave API y el idioma elegidos
        if st.button("Reiniciar análisis", key="btn_reiniciar_sesion", width="stretch"):
            # Se conserva tema_persistente sin reescribirlo: es la key del interruptor ya dibujado
            conservar = {"clave_api", "idioma_ia", "tema_persistente"}
            for clave_estado in list(st.session_state.keys()):
                if clave_estado not in conservar:
                    del st.session_state[clave_estado]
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
    <div style="border-top: 1px solid var(--dl-borde); padding-top: 1rem; margin-top: 1.5rem; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; font-size: 0.82rem; color: var(--dl-texto-sec); gap: 0.5rem;">
        <span><strong style="color: var(--dl-texto);">DataLizer</strong> · Equipo Py:Zero</span>
        <span>Formatos soportados: CSV · XLSX · Hasta 20 MB</span>
    </div>
    """,
    unsafe_allow_html=True,
)