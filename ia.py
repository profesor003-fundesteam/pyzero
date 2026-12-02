"""IA de DataLizer (Rol 4): Gemini propone perfiles y gráficos y explica métricas.

Principio: Python calcula; Gemini propone y explica. Gemini nunca escribe
código, nunca calcula cifras y nunca recibe el dataset completo (solo la
ficha técnica, 5 filas de muestra y las métricas ya calculadas).

Las funciones públicas nunca lanzan errores: si algo falla devuelven el
perfil genérico o None, y la app sigue funcionando sin IA.
"""
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError
import json
from pathlib import Path
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from analisis import PERFILES
# 1. Conexión de los modelos de gemini
MODELO = "gemini-3.5-flash"
MODELO_RESPALDO = "gemini-3.1-flash-lite"

CONFIANZA_MINIMA = 0.6   # por debajo de este valor se usa el perfil genérico
MAX_SUGERENCIAS = 4      # máximo de gráficos sugeridos por la IA
MAX_FILAS = 15           # filas de cada tabla que se envían a Gemini
IDIOMAS = {"es": "español", "en": "inglés"}


def crear_cliente(clave: str) -> genai.Client | None:
    """Crea el cliente de Gemini, o devuelve None si no hay clave."""
    clave = (clave or "").strip()
    if not clave:
        return None
    try:
        return genai.Client(api_key=clave)
    except Exception:
        return None


def _pedir_json(cliente, sistema: str, prompt: str, esquema) -> dict | None:
    """Pide una respuesta JSON, la valida con Pydantic y la devuelve como dict.

    Prueba primero MODELO y, si falla la conexión, la clave o el límite,
    MODELO_RESPALDO. Devuelve None si algo falla o si la respuesta no
    cumple el esquema.
    """
    if cliente is None:
        return None
    try:
        config = types.GenerateContentConfig(
            system_instruction=sistema, temperature=0.2,
            response_mime_type="application/json", response_schema=esquema)
    except Exception:
        return None
    for modelo in (MODELO, MODELO_RESPALDO):
        try:
            respuesta = cliente.models.generate_content(
                model=modelo, contents=prompt, config=config)
            return esquema.model_validate_json(respuesta.text).model_dump()
        except ValidationError:
            return None      # la respuesta no cumple el esquema
        except Exception:
            continue         # red, clave o límite: se prueba el respaldo
    return None


# 2. Esquemas de validación del modelo de IA:
class Especificacion(BaseModel):
    tipo: Literal["barras", "linea", "histograma", "dispersion", "boxplot"]
    x: str
    transformacion: Literal["ninguna", "dia_semana", "mes", "anio"] = "ninguna"
    y: str | None = None
    agregacion: Literal["suma", "promedio", "conteo", "mediana",
                        "ninguna"] = "ninguna"
    titulo: str


class AsignacionRol(BaseModel):
    rol: str
    columna: str


class PlanPerfil(BaseModel):
    perfil: Literal["generico", "temporal", "comercial"]
    confianza: float
    roles: list[AsignacionRol]
    justificacion: str


class RespuestaGrafico(BaseModel):
    especificacion: Especificacion | None = None
    aclaracion: str | None = None


class Hallazgo(BaseModel):
    texto: str
    metrica: str              # clave exacta del diccionario de métricas


class Sugerencia(BaseModel):
    especificacion: Especificacion
    motivo: str


class Interpretacion(BaseModel):
    resumen: str
    hallazgos: list[Hallazgo]
    advertencias: list[str]
    supuestos: list[str]
    siguiente_paso: str
    sugerencias: list[Sugerencia]

# TODO Rol 4: modelos de Pydantic de la sección 5.3


# 3. Instrucciones del modelo de IA:

# TODO Rol 4: _leer_instrucciones(seccion) con instrucciones_ia.md
RUTA_INSTRUCCIONES = Path(__file__).with_name("instrucciones_ia.md")


def _leer_instrucciones(seccion: str) -> str:
    """Devuelve las reglas generales más la sección pedida del archivo .md.

    `seccion` debe coincidir con un título «## ...» de instrucciones_ia.md.
    """
    texto = RUTA_INSTRUCCIONES.read_text(encoding="utf-8")
    partes = {}
    for bloque in texto.split("\n## ")[1:]:
        titulo, _, cuerpo = bloque.partition("\n")
        partes[titulo.strip()] = cuerpo.strip()
    return partes["Reglas generales"] + "\n\n" + partes[seccion]

# 4. Validación de los modelos de IA:

# TODO Rol 4: _validar_plan, _filtrar_hallazgos y _metricas_a_texto
def _decision_generica(motivo: str) -> dict:
    """Decisión de respaldo: perfil genérico, sin roles y con origen «generico»."""
    return {"perfil": "generico", "roles": {}, "origen": "generico",
            "confianza": 0.0, "justificacion": motivo}


def _validar_plan(plan: dict, ficha: dict) -> dict | None:
    """Comprueba el plan de Gemini y devuelve la decisión de perfil, o None.

    Exige un perfil que exista en PERFILES, confianza >= CONFIANZA_MINIMA y
    todos los roles obligatorios con una columna que exista en la ficha y
    cuyo tipo coincida con el del rol. Las asignaciones inválidas se ignoran.
    La decisión tiene las claves: perfil, roles ({rol: columna}), origen
    («ia»), confianza y justificacion.
    """
    perfil = plan.get("perfil")
    if perfil not in PERFILES:
        return None
    if plan.get("confianza", 0) < CONFIANZA_MINIMA:
        return None
    definidos = PERFILES[perfil]["roles"]
    tipos = ficha.get("tipos", {})
    roles = {}
    for asignacion in plan.get("roles", []):
        rol, columna = asignacion.get("rol"), asignacion.get("columna")
        if rol not in definidos or columna not in tipos:
            continue
        if tipos[columna] != definidos[rol]["tipo"]:
            continue
        roles[rol] = columna
    faltantes = [r for r, d in definidos.items()
                 if d["obligatorio"] and r not in roles]
    if faltantes:
        return None
    return {"perfil": perfil, "roles": roles, "origen": "ia",
            "confianza": plan["confianza"],
            "justificacion": plan.get("justificacion", "")}


def _texto_json(objeto) -> str:
    """Convierte a texto JSON (fechas como texto, sin escapar tildes)."""
    return json.dumps(objeto, default=str, ensure_ascii=False)


def _describir_perfiles() -> dict:
    """Resume PERFILES (roles y enfoque) para enviarlo a Gemini."""
    return {nombre: {"roles": datos["roles"], "enfoque": datos.get("enfoque_ia", "")}
            for nombre, datos in PERFILES.items()}

# 5. Funciones públicas del modelo

def proponer_perfil(cliente: genai.Client | None, ficha: dict, contexto: str) -> dict:
    """Propone el perfil y los roles del dataset; siempre devuelve una decisión.

    Devuelve un diccionario con las claves: perfil, roles ({rol: columna}),
    origen («ia» o «generico»), confianza y justificacion. Si no hay clave,
    Gemini falla o el plan no pasa la validación, devuelve el perfil genérico.
    """
    try:
        if cliente is None:
            return _decision_generica("Sin clave de Gemini: se usa el perfil genérico.")
        prompt = (
            "Clasifica este dataset.\n"
            f"Perfiles y roles disponibles: {_texto_json(_describir_perfiles())}\n"
            f"Ficha técnica: {_texto_json(ficha)}\n"
            f"Contexto del usuario: {(contexto or '').strip() or 'sin contexto'}")
        plan = _pedir_json(cliente, _leer_instrucciones("Clasificación"),
                           prompt, PlanPerfil)
        if plan is None:
            return _decision_generica(
                "Gemini no respondió o su respuesta no era válida: perfil genérico.")
        decision = _validar_plan(plan, ficha)
        if decision is None:
            return _decision_generica(
                "La propuesta de Gemini no pasó la validación: perfil genérico.")
        return decision
    except Exception:
        return _decision_generica("Error inesperado en la IA: perfil genérico.")

def interpretar(
    cliente: genai.Client | None,
    decision: dict,
    metricas: dict,
    acciones: list[dict],
    idioma: str,
) -> dict | None:
    # TODO(Noel): docstring
    # TODO Rol 4: reemplazar el valor de ejemplo por la llamada validada
    return None


def traducir_pedido(cliente: genai.Client | None, pedido: str, ficha: dict) -> dict | None:
    # TODO(Noel): docstring
    # TODO Rol 4: reemplazar el valor de ejemplo por la llamada validada
    return None

