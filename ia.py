"""IA de DataLizer (Rol 4): Gemini propone perfiles y gráficos y explica métricas.

Principio: Python calcula; Gemini propone y explica. Gemini nunca escribe
código, nunca calcula cifras y nunca recibe el dataset completo (solo la
ficha técnica, 5 filas de muestra y las métricas ya calculadas).

Las funciones públicas nunca lanzan errores: si algo falla devuelven el
perfil genérico o None, y la app sigue funcionando sin IA.
"""
import json
import time
from pathlib import Path
from typing import Literal

import pandas as pd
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
REINTENTOS = 2           # intentos por modelo ante errores temporales de Gemini
PAUSA_REINTENTO = 2.0    # segundos de espera entre intentos
TIEMPO_MAXIMO_MS = 30_000  # tiempo máximo de espera por llamada a Gemini


def crear_cliente(clave: str) -> genai.Client | None:
    """Crea el cliente de Gemini con un tiempo máximo de espera, o None si no hay clave."""
    clave = (clave or "").strip()
    if not clave:
        return None
    try:
        opciones = types.HttpOptions(timeout=TIEMPO_MAXIMO_MS)
        return genai.Client(api_key=clave, http_options=opciones)
    except Exception:
        try:
            return genai.Client(api_key=clave)    # sin límite, pero con IA
        except Exception:
            return None


def verificar_clave(clave: str) -> bool:
    """Comprueba la clave consultando los datos del modelo, sin generar texto ni gastar cuota.

    Devuelve True si Gemini reconoce la clave (también ante errores temporales
    429, 500 o 503, porque la clave sí llegó a validarse) y False si no hay
    clave o Gemini la rechaza.
    """
    cliente = crear_cliente(clave)
    if cliente is None:
        return False
    for modelo in (MODELO, MODELO_RESPALDO):
        try:
            cliente.models.get(model=modelo)
            return True
        except Exception as error:
            codigo = getattr(error, "code", None)
            if codigo in (429, 500, 503):
                return True
            if codigo == 404:
                continue     # el modelo no existe: se prueba el de respaldo
            return False     # 400, 401 o 403: clave inválida o sin permisos
    return False


def _pedir_json(cliente, sistema: str, prompt: str, esquema) -> dict | None:
    """Pide una respuesta JSON, la valida con Pydantic y la devuelve como dict.

    Prueba primero MODELO y, si falla, MODELO_RESPALDO. Ante un error
    temporal de Gemini (429, 500 o 503) repite el intento una vez tras una
    pausa corta. Devuelve None si algo falla o si la respuesta no cumple
    el esquema.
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
        for intento in range(REINTENTOS):
            try:
                respuesta = cliente.models.generate_content(
                    model=modelo, contents=prompt, config=config)
                return esquema.model_validate_json(respuesta.text).model_dump()
            except ValidationError:
                return None      # la respuesta no cumple el esquema
            except Exception as error:
                temporal = getattr(error, "code", None) in (429, 500, 503)
                if temporal and intento + 1 < REINTENTOS:
                    time.sleep(PAUSA_REINTENTO)
                    continue     # error temporal: se reintenta con el mismo modelo
                break            # otro error: se pasa al modelo de respaldo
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


# 3. Instrucciones del modelo de IA:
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


def _filtrar_hallazgos(interpretacion: dict | None, metricas: dict) -> dict | None:
    """Quita los hallazgos que citan una métrica inexistente y limita las sugerencias.

    Devuelve una copia de la interpretación (mismas claves que ia.interpretar)
    o None si no había interpretación.
    """
    if not interpretacion:
        return None
    resultado = dict(interpretacion)
    resultado["hallazgos"] = [h for h in interpretacion.get("hallazgos", [])
                              if h.get("metrica") in metricas]
    resultado["sugerencias"] = interpretacion.get("sugerencias", [])[:MAX_SUGERENCIAS]
    return resultado


def _simplificar(valor):
    """Convierte métricas a tipos simples: redondea a 2 decimales y limita las tablas."""
    if isinstance(valor, pd.DataFrame):
        if not isinstance(valor.index, pd.RangeIndex):
            valor = valor.reset_index()
        return _simplificar(valor.head(MAX_FILAS).to_dict("records"))
    if isinstance(valor, pd.Series):
        return _simplificar(valor.head(MAX_FILAS).to_dict())
    if isinstance(valor, dict):
        return {str(k): _simplificar(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_simplificar(v) for v in valor[:MAX_FILAS]]
    if isinstance(valor, float):
        return None if valor != valor else round(valor, 2)
    if hasattr(valor, "item") and not isinstance(valor, (str, bytes)):
        return _simplificar(valor.item())     # escalares de NumPy
    return valor


def _texto_json(objeto) -> str:
    """Convierte a texto JSON (fechas como texto, sin escapar tildes)."""
    return json.dumps(objeto, default=str, ensure_ascii=False)


def _metricas_a_texto(metricas: dict) -> str:
    """Devuelve las métricas como JSON redondeado a 2 decimales y con tablas de hasta 15 filas."""
    return _texto_json(_simplificar(metricas))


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
    """Explica las métricas ya calculadas; devuelve la interpretación o None.

    Devuelve un diccionario con las claves: resumen, hallazgos
    ([{texto, metrica}]), advertencias, supuestos, siguiente_paso y
    sugerencias ([{especificacion, motivo}], máximo 4). Cada hallazgo cita una
    métrica que existe en `metricas`.
    """
    try:
        if cliente is None:
            return None
        enfoque = PERFILES.get(decision["perfil"], {}).get("enfoque_ia", "")
        prompt = (
            f"Idioma de la respuesta: {IDIOMAS.get(idioma, 'español')}.\n"
            f"Perfil: {decision['perfil']}. Enfoque: {enfoque}.\n"
            f"Roles (rol: columna): {_texto_json(decision.get('roles', {}))}\n"
            f"Acciones de limpieza aplicadas: {_texto_json(_simplificar(acciones))}\n"
            f"Claves válidas para el campo «metrica»: {_texto_json(list(metricas))}\n"
            f"Métricas: {_metricas_a_texto(metricas)}")
        respuesta = _pedir_json(cliente, _leer_instrucciones("Interpretación"),
                                prompt, Interpretacion)
        return _filtrar_hallazgos(respuesta, metricas)
    except Exception:
        return None


def traducir_pedido(cliente: genai.Client | None, pedido: str, ficha: dict) -> dict | None:
    """Traduce un pedido en lenguaje natural a una especificación de gráfico.

    Devuelve {"especificacion": dict | None, "aclaracion": str | None} o None
    si no hay IA. La página debe validar la especificación con
    graficos.validar_especificacion antes de dibujarla.
    """
    try:
        if cliente is None:
            return None
        pedido = (pedido or "").strip()[:300]
        if not pedido:
            return {"especificacion": None,
                    "aclaracion": "Escribe qué gráfico quieres ver."}
        prompt = (
            f"Pedido del usuario: {pedido}\n"
            f"Columnas disponibles y sus tipos: {_texto_json(ficha.get('tipos', {}))}")
        respuesta = _pedir_json(cliente, _leer_instrucciones("Gráfico a pedido"),
                                prompt, RespuestaGrafico)
        if respuesta is None:
            return None
        if not respuesta["especificacion"] and not respuesta["aclaracion"]:
            return None
        especificacion = respuesta["especificacion"]
        if especificacion and especificacion["agregacion"] == "conteo":
            especificacion["y"] = None   # contar filas no usa una columna Y
        return respuesta
    except Exception:
        return None