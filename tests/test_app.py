"""
Pruebas de la interfaz (integración Rol 1 + Rol 5) con streamlit.testing.

Recorren el flujo real Inicio → Preparación → Análisis con los datasets de la galería
y comprueban que la interfaz usa las funciones del núcleo sin errores. No llaman a
Gemini: las decisiones de la IA se simulan escribiendo en session_state.
Se ejecutan con: python -m pytest.
"""

import pytest
from streamlit.testing.v1 import AppTest

from datos import DEMOS

APP = "../streamlit_app.py"


def _correr(at):
    at.run(timeout=120)
    assert not at.exception, [e.value for e in at.exception]
    return at


def _abrir_demo(indice):
    at = _correr(AppTest.from_file(APP, default_timeout=120))
    at.button(key=f"btn_demo_{indice}").click()
    return _correr(at)


def _selector(at, etiqueta):
    return next(s for s in at.selectbox if s.label.startswith(etiqueta))


def _roles(at):
    return {s.label.split(" ")[0]: s.value for s in at.selectbox if s.key and s.key.startswith("sel_rol_")}


@pytest.mark.parametrize("indice", range(len(DEMOS)))
def test_flujo_completo_sin_errores(indice):
    at = _abrir_demo(indice)
    at.button(key="btn_limp_1").click()
    _correr(at)
    at.switch_page("pages/3_Analisis.py")
    _correr(at)
    for perfil in ("comercial", "temporal", "generico"):
        _selector(at, "Perfil activo").set_value(perfil)
        _correr(at)
    at.button(key="btn_explicar_metricas").click()
    _correr(at)
    assert at.session_state["interpretacion"]["resumen"]


def test_los_filtros_se_conservan_al_volver_de_analisis():
    at = _abrir_demo(0)
    _selector(at, "Selecciona una columna").set_value("Branch")
    _correr(at)
    at.multiselect[0].set_value(["Alex"])
    _correr(at)
    filas = len(at.session_state["df_trabajo"])
    assert filas < 1000

    at.switch_page("pages/3_Analisis.py")
    _correr(at)
    at.switch_page("pages/2_Preparacion.py")
    _correr(at)
    assert len(at.session_state["df_trabajo"]) == filas
    assert at.session_state["filtros"]["categorias"] == {"Branch": ["Alex"]}


def test_los_roles_propuestos_por_la_ia_se_aplican(monkeypatch):
    import ia

    decision_ia = {
        "perfil": "comercial", "roles": {"monto": "Sales", "categoria": "Product line"},
        "origen": "ia", "confianza": 0.9, "justificacion": "prueba",
    }
    # Sustituye la llamada a Gemini; la página la importa de ia en cada ejecución.
    monkeypatch.setattr(ia, "proponer_perfil", lambda cliente, ficha, contexto: dict(decision_ia))
    at = _abrir_demo(0)
    at.switch_page("pages/3_Analisis.py")
    _correr(at)
    _selector(at, "Perfil activo").set_value("comercial")
    _correr(at)
    assert _roles(at)["monto"] != "Sales"  # sin IA se elige la primera columna numérica
    at.button(key="btn_proponer_perfil").click()
    _correr(at)
    assert _roles(at)["monto"] == "Sales"
    assert _roles(at)["categoria"] == "Product line"
    assert at.session_state["decision"]["origen"] == "ia"


def test_un_rol_no_acepta_columnas_de_otro_tipo():
    at = _abrir_demo(1)  # Clima de Delhi: no tiene columnas categóricas
    at.switch_page("pages/3_Analisis.py")
    _correr(at)
    _selector(at, "Perfil activo").set_value("comercial")
    _correr(at)
    assert "categoria" not in _roles(at)
    assert any("Mostrando métricas genéricas" in w.value for w in at.warning)


def test_la_interpretacion_se_descarta_al_cambiar_de_perfil():
    at = _abrir_demo(0)
    at.switch_page("pages/3_Analisis.py")
    _correr(at)
    at.button(key="btn_explicar_metricas").click()
    _correr(at)
    assert at.session_state["interpretacion"] is not None
    _selector(at, "Perfil activo").set_value("comercial")
    _correr(at)
    assert at.session_state["interpretacion"] is None
