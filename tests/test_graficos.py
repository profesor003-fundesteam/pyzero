# TODO(Noel): docstring del módulo

import os
import subprocess
import sys

import pandas as pd
import pytest
from matplotlib.figure import Figure

from datos import cargar_demo, detectar_tipos, limpiar
from graficos import (
    generar_codigo,
    generar_codigo_especial,
    generar_informe,
    graficar,
    graficos_especiales,
    validar_especificacion,
)

SUPERMERCADO = "Ventas de supermercado"


def _espec(tipo, x, y=None, transformacion="ninguna", agregacion="ninguna"):
    return {
        "tipo": tipo, "x": x, "transformacion": transformacion,
        "y": y, "agregacion": agregacion, "titulo": f"{tipo} de {x}",
    }


VALIDAS = [
    _espec("barras", "Product line", "Sales", agregacion="suma"),
    _espec("barras", "Date", "Sales", "dia_semana", "suma"),
    _espec("barras", "Payment", agregacion="conteo"),
    _espec("linea", "Date", "Sales", agregacion="suma"),
    _espec("linea", "Date", "Sales", "mes", "promedio"),
    _espec("histograma", "Sales"),
    _espec("dispersion", "Unit price", "Quantity"),
    _espec("boxplot", "Branch", "Rating"),
]

INVALIDAS = [
    _espec("pastel", "Product line"),
    _espec("barras", "No existe", agregacion="conteo"),
    _espec("barras", "Product line", agregacion="suma"),
    _espec("barras", "Date", "Sales", agregacion="suma"),
    _espec("linea", "Product line", "Sales", agregacion="suma"),
    _espec("histograma", "Product line"),
    _espec("dispersion", "Sales"),
    _espec("boxplot", "Sales", "Rating"),
    _espec("barras", "Product line", "Sales", "mes", "suma"),
]


@pytest.fixture(scope="module")
def crudo() -> pd.DataFrame:
    return cargar_demo(SUPERMERCADO)


@pytest.fixture(scope="module")
def supermercado(crudo) -> pd.DataFrame:
    df, _ = limpiar(crudo)
    return df


@pytest.mark.parametrize("espec", VALIDAS, ids=lambda e: f"{e['tipo']}-{e['x']}-{e['transformacion']}")
def test_graficar_devuelve_una_figura_para_cada_tipo(supermercado, espec):
    assert validar_especificacion(espec, detectar_tipos(supermercado)) == []
    assert isinstance(graficar(supermercado, espec), Figure)


def test_los_cinco_tipos_del_catalogo_estan_cubiertos():
    assert {e["tipo"] for e in VALIDAS} == {"barras", "linea", "histograma", "dispersion", "boxplot"}


@pytest.mark.parametrize("espec", INVALIDAS, ids=[
    "tipo_desconocido", "columna_inexistente", "suma_sin_y", "fecha_sin_transformacion",
    "linea_sin_fecha", "histograma_de_texto", "dispersion_sin_y", "boxplot_con_x_numerica",
    "transformacion_en_categoria",
])
def test_una_especificacion_invalida_lanza_value_error(supermercado, espec):
    assert validar_especificacion(espec, detectar_tipos(supermercado))
    with pytest.raises(ValueError):
        graficar(supermercado, espec)


def test_graficar_funciona_con_el_clima_y_los_estudiantes():
    clima, _ = limpiar(cargar_demo("Clima diario de Delhi"))
    estudiantes, _ = limpiar(cargar_demo("Factores de rendimiento estudiantil"))
    graficar(clima, _espec("linea", "date", "meantemp", "mes", "promedio"))
    graficar(estudiantes, _espec("boxplot", "Gender", "Exam_Score"))
    graficar(estudiantes, _espec("dispersion", "Hours_Studied", "Exam_Score"))


def test_la_linea_con_fechas_en_texto_sigue_el_orden_del_tiempo(crudo, supermercado):
    espec = _espec("linea", "Date", "Sales", agregacion="suma")
    puntos = graficar(crudo, espec).axes[0].lines[0].get_xdata()
    assert len(puntos) == supermercado["Date"].nunique()
    assert list(puntos) == sorted(puntos)


def test_graficos_especiales_de_los_tres_perfiles():
    correlaciones = pd.DataFrame([[1.0, 0.5], [0.5, 1.0]], index=["a", "b"], columns=["a", "b"])
    pareto = pd.DataFrame({
        "grupo": ["A", "B", "C"], "valor": [60.0, 30.0, 10.0],
        "porcentaje_acumulado": [60.0, 90.0, 100.0],
    })
    serie = pd.DataFrame({
        "fecha": pd.date_range("2024-01-01", periods=10, freq="D"),
        "valor": range(10),
        "media_movil": [None] * 6 + [3.0, 4.0, 5.0, 6.0],
    })
    assert len(graficos_especiales("generico", {"correlaciones": correlaciones})) == 1
    assert len(graficos_especiales("comercial", {"pareto": pareto})) == 1
    assert len(graficos_especiales("temporal", {"serie": serie})) == 1


def test_graficos_especiales_sin_metricas_devuelve_una_lista_vacia():
    assert graficos_especiales("comercial", {}) == []


@pytest.mark.parametrize("espec", VALIDAS, ids=lambda e: f"{e['tipo']}-{e['x']}-{e['transformacion']}")
def test_el_codigo_generado_corre_fuera_de_la_app(supermercado, espec, tmp_path):
    supermercado.to_csv(tmp_path / "datos.csv", index=False)
    codigo = generar_codigo(espec)
    assert codigo.count("ax.bar(") + codigo.count("ax.plot(") <= 1
    script = tmp_path / "grafico.py"
    script.write_text(codigo, encoding="utf-8")
    entorno = {**os.environ, "MPLBACKEND": "Agg", "PYTHONIOENCODING": "utf-8"}
    resultado = subprocess.run(
        [sys.executable, str(script)], cwd=tmp_path, env=entorno, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=60,
    )
    assert resultado.returncode == 0, resultado.stderr


def test_generar_codigo_rechaza_un_tipo_desconocido():
    with pytest.raises(ValueError):
        generar_codigo(_espec("pastel", "Product line"))


def test_informe_es_html_con_imagenes_y_tablas(supermercado):
    figura = graficar(supermercado, VALIDAS[0])
    html = generar_informe(
        "Ventas de supermercado",
        {"filas": 1000, "columnas": 17, "duplicados": 0},
        {"perfil": "comercial", "origen": "usuario"},
        {"total": 322966.75, "por_categoria": pd.DataFrame({"grupo": ["A"], "valor": [1.0]})},
        [{"accion": "Convertir a fecha", "columna": "Date", "filas": 1000, "detalle": "…"}],
        [figura],
    )
    assert html.startswith("<!DOCTYPE html>")
    assert "data:image/png;base64," in html
    assert "<table" in html
    assert "Análisis sin IA." in html


def test_informe_escapa_el_texto_del_usuario():
    html = generar_informe("<script>alert(1)</script>", {}, {}, {}, [], [])
    assert "<script>alert(1)</script>" not in html


def _ejecutar(codigo, carpeta):
    script = carpeta / "grafico.py"
    script.write_text(codigo, encoding="utf-8")
    entorno = {**os.environ, "MPLBACKEND": "Agg", "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [sys.executable, str(script)], cwd=carpeta, env=entorno, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=60,
    )


@pytest.mark.parametrize("transformacion", ["dia_semana", "mes", "anio"])
def test_el_codigo_generado_tolera_fechas_vacias_o_invalidas(transformacion, tmp_path):
    pd.DataFrame({
        "Fecha": ["2024-01-01", "2024-01-02", None, "no es fecha"],
        "Monto": [1.0, 2.0, 3.0, 4.0],
    }).to_csv(tmp_path / "datos.csv", index=False)
    codigo = generar_codigo(_espec("barras", "Fecha", "Monto", transformacion, "suma"))
    resultado = _ejecutar(codigo, tmp_path)
    assert resultado.returncode == 0, resultado.stderr


def test_el_codigo_generado_lee_excel_si_el_archivo_es_xlsx():
    codigo = generar_codigo(VALIDAS[0], "ventas.xlsx")
    assert "pd.read_excel('ventas.xlsx')" in codigo


@pytest.mark.parametrize("perfil, demo, roles", [
    ("generico", "Factores de rendimiento estudiantil", {}),
    ("comercial", SUPERMERCADO, {"monto": "Sales", "categoria": "Product line"}),
    ("temporal", "Clima diario de Delhi", {"fecha": "date", "valor": "meantemp"}),
])
def test_el_codigo_especial_corre_solo_con_pandas_y_matplotlib(perfil, demo, roles, tmp_path):
    limpio, _ = limpiar(cargar_demo(demo))
    limpio.to_csv(tmp_path / "limpio.csv", index=False)
    codigo = generar_codigo_especial(perfil, roles, "limpio.csv")
    assert "from analisis" not in codigo and "from graficos" not in codigo
    resultado = _ejecutar(codigo, tmp_path)
    assert resultado.returncode == 0, resultado.stderr


def test_el_codigo_especial_sin_roles_obligatorios_devuelve_none():
    assert generar_codigo_especial("comercial", {"monto": "Sales"}) is None
    assert generar_codigo_especial("temporal", {}) is None


def test_informe_incluye_hallazgos_supuestos_y_siguiente_paso():
    interpretacion = {
        "resumen": "Resumen.",
        "hallazgos": [{"metrica": "total", "texto": "Las ventas suman <mucho>."}],
        "advertencias": [],
        "supuestos": ["Los montos están en la misma moneda."],
        "siguiente_paso": "Revisar la sucursal Giza.",
    }
    html = generar_informe("Demo", {}, {}, {"total": 1.0}, [], [], interpretacion)
    assert "Hallazgos" in html and "Las ventas suman &lt;mucho&gt;." in html
    assert "Los montos están en la misma moneda." in html
    assert "Revisar la sucursal Giza." in html
