# TODO(Noel): docstring del módulo

import pandas as pd
import pytest

from analisis import PERFILES, agrupar, calcular_perfil, graficos_perfil
from datos import cargar_demo, detectar_tipos, limpiar
from graficos import graficar, validar_especificacion

CLAVES = {
    "generico": {"descriptivas", "frecuencias", "correlaciones", "atipicos"},
    "temporal": {
        "periodo", "serie", "cambio_porcentual", "maximo", "minimo", "volatilidad", "pendiente",
    },
    "comercial": {
        "total", "ticket_promedio", "por_categoria", "pareto",
        "categorias_80", "por_dia_semana", "por_mes", "por_segmento",
    },
}

CASOS = {
    "generico": ("Factores de rendimiento estudiantil", {}),
    "temporal": (
        "Clima diario de Delhi",
        {"fecha": "date", "valor": "meantemp", "volumen": "humidity"},
    ),
    "comercial": (
        "Ventas de supermercado",
        {
            "monto": "Sales", "categoria": "Product line", "fecha": "Date",
            "cantidad": "Quantity", "segmento": "Branch",
        },
    ),
}


@pytest.fixture(scope="module")
def supermercado() -> pd.DataFrame:
    df, _ = limpiar(cargar_demo("Ventas de supermercado"))
    return df


def _datos(perfil: str) -> tuple[pd.DataFrame, dict[str, str]]:
    nombre, roles = CASOS[perfil]
    df, _ = limpiar(cargar_demo(nombre))
    return df, roles


def test_perfiles_tiene_los_tres_perfiles():
    assert set(PERFILES) == {"generico", "temporal", "comercial"}
    for perfil in PERFILES.values():
        assert set(perfil) == {"roles", "enfoque_ia", "calcular", "graficos"}


def test_los_roles_de_cada_perfil_tienen_tipo_y_obligatorio():
    tipos_validos = {"numerica", "fecha", "categorica"}
    for perfil in PERFILES.values():
        for definicion in perfil["roles"].values():
            assert definicion["tipo"] in tipos_validos
            assert isinstance(definicion["obligatorio"], bool)


def test_agrupar_dia_semana_conserva_el_total(supermercado):
    tabla = agrupar(supermercado, "Date", "dia_semana", "Sales", "suma")
    assert list(tabla.columns) == ["grupo", "valor"]
    assert tabla["valor"].sum() == pytest.approx(supermercado["Sales"].sum())


def test_agrupar_dia_semana_ordena_de_lunes_a_domingo(supermercado):
    tabla = agrupar(supermercado, "Date", "dia_semana", "Sales", "suma")
    assert tabla["grupo"].tolist() == [
        "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo",
    ]


def test_agrupar_por_mes_va_en_orden_cronologico(supermercado):
    tabla = agrupar(supermercado, "Date", "mes", "Sales", "suma")
    assert tabla["grupo"].tolist() == sorted(tabla["grupo"])
    assert tabla["valor"].sum() == pytest.approx(supermercado["Sales"].sum())


def test_agrupar_conteo_suma_todas_las_filas(supermercado):
    tabla = agrupar(supermercado, "Product line", agregacion="conteo", top=None)
    assert tabla["valor"].sum() == len(supermercado)
    assert tabla["valor"].is_monotonic_decreasing


def test_agrupar_limita_las_categorias_a_top(supermercado):
    tabla = agrupar(supermercado, "Invoice ID", agregacion="conteo", top=15)
    assert len(tabla) == 15


def test_agrupar_rechaza_una_agregacion_desconocida(supermercado):
    with pytest.raises(ValueError):
        agrupar(supermercado, "Product line", y="Sales", agregacion="maximo")


@pytest.mark.parametrize("perfil", list(CASOS))
def test_cada_perfil_devuelve_todas_sus_claves(perfil):
    df, roles = _datos(perfil)
    metricas = calcular_perfil(df, perfil, roles)
    assert set(metricas) == CLAVES[perfil]


@pytest.mark.parametrize("perfil", list(CASOS))
def test_los_graficos_del_perfil_son_validos_y_se_dibujan(perfil):
    df, roles = _datos(perfil)
    tipos = detectar_tipos(df)
    for espec in graficos_perfil(df, perfil, roles):
        assert validar_especificacion(espec, tipos) == []
        graficar(df, espec)
