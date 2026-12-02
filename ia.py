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


# 4. Validación de los modelos de IA:

# TODO Rol 4: _validar_plan, _filtrar_hallazgos y _metricas_a_texto


# 5. Funciones públicas del modelo

def proponer_perfil(cliente: genai.Client | None, ficha: dict, contexto: str) -> dict:
    # TODO(Noel): docstring
    # TODO Rol 4: reemplazar el valor de ejemplo; si algo falla, se devuelve este genérico
    return {
        "perfil": "generico",
        "roles": {},
        "origen": "generico",
        "confianza": 0.0,
        "justificacion": "",
    }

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

