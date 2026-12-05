# TODO(Noel): docstring del módulo

import pytest

import ia
from ia import _filtrar_hallazgos, _validar_plan, crear_cliente, interpretar, proponer_perfil, traducir_pedido

FICHA = {
    "tipos": {
        "Sales": "numerica", "Product line": "categorica", "Date": "fecha",
        "Invoice ID": "identificador",
    },
}


def _plan(roles, perfil="comercial", confianza=0.9):
    return {
        "perfil": perfil, "confianza": confianza, "justificacion": "prueba",
        "roles": [{"rol": rol, "columna": columna} for rol, columna in roles.items()],
    }


def test_sin_clave_no_hay_cliente():
    assert crear_cliente("") is None
    assert crear_cliente("   ") is None


def test_sin_cliente_el_perfil_es_generico():
    decision = proponer_perfil(None, {}, "")
    assert decision["perfil"] == "generico"
    assert decision["origen"] == "generico"
    assert set(decision) == {"perfil", "roles", "origen", "confianza", "justificacion"}


def test_sin_cliente_las_llamadas_devuelven_none():
    assert interpretar(None, {"perfil": "generico"}, {}, [], "es") is None
    assert traducir_pedido(None, "ventas por mes", {}) is None


def test_validar_plan_acepta_un_plan_correcto():
    decision = _validar_plan(_plan({"monto": "Sales", "categoria": "Product line"}), FICHA)
    assert decision["perfil"] == "comercial"
    assert decision["origen"] == "ia"
    assert decision["roles"] == {"monto": "Sales", "categoria": "Product line"}


def test_validar_plan_detecta_un_rol_obligatorio_faltante():
    assert _validar_plan(_plan({"monto": "Sales"}), FICHA) is None


def test_validar_plan_rechaza_una_columna_inexistente():
    assert _validar_plan(_plan({"monto": "Total", "categoria": "Product line"}), FICHA) is None


def test_validar_plan_rechaza_un_tipo_que_no_coincide():
    assert _validar_plan(_plan({"monto": "Product line", "categoria": "Product line"}), FICHA) is None


def test_validar_plan_rechaza_una_confianza_baja():
    plan = _plan({"monto": "Sales", "categoria": "Product line"}, confianza=0.5)
    assert _validar_plan(plan, FICHA) is None


def test_validar_plan_ignora_roles_opcionales_invalidos():
    plan = _plan({"monto": "Sales", "categoria": "Product line", "fecha": "Invoice ID"})
    assert "fecha" not in _validar_plan(plan, FICHA)["roles"]


def test_filtrar_hallazgos_quita_metricas_inexistentes_y_limita_sugerencias():
    interpretacion = {
        "hallazgos": [
            {"texto": "a", "metrica": "total"},
            {"texto": "b", "metrica": "inventada"},
        ],
        "sugerencias": [{"especificacion": {}, "motivo": str(n)} for n in range(6)],
    }
    resultado = _filtrar_hallazgos(interpretacion, {"total": 10.0})
    assert [h["metrica"] for h in resultado["hallazgos"]] == ["total"]
    assert len(resultado["sugerencias"]) == 4


class _ErrorGemini(Exception):
    def __init__(self, code):
        super().__init__(f"error {code}")
        self.code = code


class _ClienteFalso:
    """Imita cliente.models.get: lanza el error indicado para cada modelo o responde."""

    def __init__(self, errores):
        self.errores = errores
        self.models = self

    def get(self, model):
        codigo = self.errores.get(model)
        if codigo:
            raise _ErrorGemini(codigo)
        return {"name": model}


@pytest.mark.parametrize("errores, esperado", [
    ({}, True),                                            # clave correcta
    ({ia.MODELO: 400, ia.MODELO_RESPALDO: 400}, False),    # clave inválida
    ({ia.MODELO: 403}, False),                             # sin permisos
    ({ia.MODELO: 429}, True),                              # cuota agotada: la clave sí es válida
    ({ia.MODELO: 404}, True),                              # el modelo principal no existe, el respaldo sí
])
def test_verificar_clave(monkeypatch, errores, esperado):
    monkeypatch.setattr(ia, "crear_cliente", lambda clave: _ClienteFalso(errores))
    assert ia.verificar_clave("clave") is esperado


def test_verificar_clave_sin_clave_es_falso():
    assert ia.verificar_clave("") is False
