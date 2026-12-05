"""
Pruebas de datos.py (Correspondiente a Rol 1: Datos, pruebas e integración).

Comprueban las 4 secciones del módulo con los datasets de la galería:
1. Carga: los 4 demos, CSV con distintos separadores y codificaciones, Excel y los errores por formato
no compatible o archivo vacío.
2. Revisión: tipos de columna, ficha técnica, atípicos por IQR y diagnóstico.
3. Limpieza: duplicados, unificación de categorías, conversión de tipos, opciones de limpieza
y que el original no cambie.
4. Filtros y exportación: categorías, fechas, rangos y descargas CSV y Excel.

Dependen de data/supermarket_sales_con_errores.csv, generado con 
data/crear_dataset_con_errores.py (semilla 42). Las filas de los negativos y de los atípicos
insertados son las de ese archivo; si cambia el script o la semilla, hay que actualizarlas.

No llaman a Gemini. Se ejecutan con: python -m pytest.
"""

import io
import json

import pandas as pd
import pytest

# Importa las funciones necesarias para realizar los tests de aplicación de los datos.
from datos import (
    nombre_descarga,
    DEMOS,
    a_csv,
    a_excel,
    aplicar_filtros,
    atipicos_iqr,
    cargar_archivo,
    cargar_demo,
    crear_ficha,
    detectar_tipos,
    diagnosticar,
    limpiar,
    opciones_filtro,
)

SUPERMERCADO = "Ventas de supermercado"
CON_ERRORES = "Ventas de supermercado (con errores)"
FILAS_NEGATIVAS = {113, 117, 376, 430, 924}
FILAS_ATIPICAS = {225, 234, 258, 442, 520}


# Imita el archivo que entrega st.file_uploader: bytes con un atributo .name.
class _Archivo(io.BytesIO):
    def __init__(self, contenido: bytes, nombre: str) -> None:
        super().__init__(contenido)
        self.name = nombre


# Carga el demo de supermercado una sola vez para todas las pruebas del archivo.
@pytest.fixture(scope="module")
def supermercado() -> pd.DataFrame:
    return cargar_demo(SUPERMERCADO)


# Carga el dataset con errores una sola vez para todas las pruebas del archivo.
@pytest.fixture(scope="module")
def con_errores() -> pd.DataFrame:
    return cargar_demo(CON_ERRORES)


# Limpia el dataset con errores una sola vez; devuelve (df_limpio, acciones).
@pytest.fixture(scope="module")
def limpio(con_errores: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    return limpiar(con_errores)


# 1. Carga


# La galería tiene los 4 datasets de demostración.
def test_galeria_tiene_cuatro_datasets():
    assert len(DEMOS) == 4


# Cada demo de la galería carga como un DataFrame con filas.
@pytest.mark.parametrize("nombre", list(DEMOS))
def test_los_demos_cargan(nombre):
    df = cargar_demo(nombre)
    assert isinstance(df, pd.DataFrame)
    assert len(df) > 0


# El dataset con errores tiene 1000 filas más 30 duplicados y las 17 columnas.
def test_el_dataset_con_errores_tiene_1030_filas(con_errores):
    assert con_errores.shape == (1030, 17)


# Un nombre que no está en DEMOS lanza ValueError.
def test_cargar_demo_rechaza_un_nombre_desconocido():
    with pytest.raises(ValueError):
        cargar_demo("No existe")


# La primera columna se lee sin el BOM (\ufeff) del archivo.
def test_cargar_demo_quita_el_bom_del_encabezado(supermercado):
    assert supermercado.columns[0] == "Invoice ID"


# Un archivo que no es .csv ni .xlsx lanza ValueError.
def test_cargar_archivo_rechaza_un_formato_no_compatible():
    with pytest.raises(ValueError):
        cargar_archivo(_Archivo(b"a,b\n1,2\n", "datos.txt"))


# Un archivo vacío lanza ValueError.
def test_cargar_archivo_rechaza_un_archivo_vacio():
    with pytest.raises(ValueError):
        cargar_archivo(_Archivo(b"", "datos.csv"))


# Un CSV separado por punto y coma y en Latin-1 conserva columnas y tildes.
def test_cargar_archivo_lee_punto_y_coma_y_latin1():
    contenido = "nombre;edad\nÁngel;30\nMaría;25\n".encode("latin-1")
    df = cargar_archivo(_Archivo(contenido, "personas.csv"))
    assert list(df.columns) == ["nombre", "edad"]
    assert df.loc[0, "nombre"] == "Ángel"


# Un Excel escrito con a_excel se lee igual que el DataFrame original.
def test_cargar_archivo_lee_excel():
    original = pd.DataFrame({"producto": ["A", "B"], "monto": [10.5, 20.0]})
    df = cargar_archivo(_Archivo(a_excel(original), "ventas.xlsx"))
    pd.testing.assert_frame_equal(df, original)


# 2. Revisión

# Los tipos del supermercado coinciden con los que espera el documento v3.
def test_tipos_del_supermercado(supermercado):
    tipos = detectar_tipos(supermercado)
    assert tipos["Date"] == "fecha"
    assert tipos["Sales"] == "numerica"
    assert tipos["Product line"] == "categorica"
    assert tipos["Invoice ID"] == "identificador"


# Una columna con solo horas (Time) se clasifica como texto, no como fecha.
def test_una_columna_de_horas_es_texto(supermercado):
    assert detectar_tipos(supermercado)["Time"] == "texto"


# Los tipos principales del clima y de estudiantes se detectan bien.
def test_tipos_del_clima_y_estudiantes():
    clima = detectar_tipos(cargar_demo("Clima diario de Delhi"))
    estudiantes = detectar_tipos(cargar_demo("Factores de rendimiento estudiantil"))
    assert clima["date"] == "fecha"
    assert clima["meantemp"] == "numerica"
    assert estudiantes["Gender"] == "categorica"
    assert estudiantes["Exam_Score"] == "numerica"


# La ficha tiene las 7 claves de la sección 10 y 5 filas de muestra.
def test_ficha_tiene_las_claves_del_formato(supermercado):
    ficha = crear_ficha(supermercado)
    assert set(ficha) == {"filas", "columnas", "tipos", "nulos", "unicos", "duplicados", "muestra"}
    assert ficha["filas"] == 1000
    assert len(ficha["muestra"]) == 5


# La ficha se convierte a JSON sin valores NaN, lista para enviar a Gemini.
def test_ficha_se_puede_enviar_como_json(limpio):
    df, _ = limpio
    texto = json.dumps(crear_ficha(df), ensure_ascii=False)
    assert "NaN" not in texto


# IQR marca los valores fuera de los límites por abajo y por arriba; los vacíos no.
def test_atipicos_iqr_marca_los_valores_extremos():
    serie = pd.Series([-10, 10, 11, 12, 13, 14, 200, None])
    esperado = [True, False, False, False, False, False, True, False]
    assert atipicos_iqr(serie).tolist() == esperado


# Buscar atípicos en una columna de texto lanza ValueError.
def test_atipicos_iqr_rechaza_una_columna_de_texto():
    with pytest.raises(ValueError):
        atipicos_iqr(pd.Series(["a", "b"]))


# El diagnóstico tiene las columnas fila, columna, problema y valor.
def test_diagnosticar_tiene_las_columnas_del_formato(con_errores):
    assert list(diagnosticar(con_errores).columns) == ["fila", "columna", "problema", "valor"]


# Los 5 negativos insertados se reportan en Quantity con su fila original.
def test_diagnosticar_encuentra_los_negativos_en_sus_filas_originales(con_errores):
    problemas = diagnosticar(con_errores)
    negativos = problemas.loc[problemas["problema"] == "posible valor imposible (negativo)"]
    assert set(negativos["fila"]) == FILAS_NEGATIVAS
    assert set(negativos["columna"]) == {"Quantity"}


# Los 5 atípicos insertados en Sales aparecen en el diagnóstico.
def test_diagnosticar_encuentra_los_atipicos_insertados(con_errores):
    problemas = diagnosticar(con_errores)
    atipicos = problemas.loc[
        (problemas["problema"] == "atípico (IQR)") & (problemas["columna"] == "Sales")
    ]
    assert FILAS_ATIPICAS <= set(atipicos["fila"])


# Se reportan al menos 50 vacíos por columna y los 30 duplicados del final.
def test_diagnosticar_encuentra_vacios_y_duplicados(con_errores):
    problemas = diagnosticar(con_errores)
    vacios = problemas.loc[problemas["problema"] == "vacío"].groupby("columna").size()
    duplicados = problemas.loc[problemas["problema"] == "duplicado", "fila"]
    for columna in ("Rating", "Payment", "Quantity"):
        assert vacios[columna] >= 50
    assert len(duplicados) == 30
    assert (duplicados >= 1000).all()


# Un dataset sin problemas devuelve un diagnóstico vacío.
def test_diagnosticar_sin_problemas_devuelve_una_tabla_vacia():
    df = pd.DataFrame({"categoria": ["A", "B"], "monto": [10.0, 20.0]})
    assert diagnosticar(df).empty


# 3. Limpieza

# La limpieza deja 1000 filas, 6 líneas de producto y registra los 30 duplicados.
def test_limpiar_elimina_30_duplicados_y_unifica_6_lineas(limpio):
    df, acciones = limpio
    assert len(df) == 1000
    assert df["Product line"].nunique() == 6
    duplicados = [a for a in acciones if a["accion"] == "Eliminar duplicados"]
    assert duplicados[0]["filas"] == 30


# Limpiar, incluso con las dos opciones, no cambia el DataFrame recibido.
def test_limpiar_no_modifica_el_original(con_errores):
    copia = con_errores.copy()
    limpiar(con_errores, rellenar_mediana=True, eliminar_vacios=True)
    pd.testing.assert_frame_equal(con_errores, copia)


# Las filas limpias conservan su índice original (los negativos siguen en 113, 117...).
def test_limpiar_conserva_el_indice_original(limpio):
    df, _ = limpio
    assert FILAS_NEGATIVAS <= set(df.index)
    assert (df.loc[sorted(FILAS_NEGATIVAS), "Quantity"] < 0).all()


# La columna Date queda convertida a fecha.
def test_limpiar_convierte_las_fechas(limpio):
    df, _ = limpio
    assert pd.api.types.is_datetime64_any_dtype(df["Date"])


# Cada acción tiene las 4 claves de la sección 10 y filas como int.
def test_las_acciones_tienen_el_formato(limpio):
    _, acciones = limpio
    assert acciones
    for accion in acciones:
        assert set(accion) == {"accion", "columna", "filas", "detalle"}
        assert isinstance(accion["filas"], int)


# Con rellenar_mediana no quedan vacíos en Rating ni en Quantity.
def test_limpiar_rellena_con_la_mediana(con_errores):
    df, _ = limpiar(con_errores, rellenar_mediana=True)
    assert df["Rating"].isna().sum() == 0
    assert df["Quantity"].isna().sum() == 0


# Con eliminar_vacios no queda ningún vacío en el resultado.
def test_limpiar_elimina_filas_con_vacios(con_errores):
    df, _ = limpiar(con_errores, eliminar_vacios=True)
    assert df.isna().sum().sum() == 0


# Un dataset ya limpio no cambia y no registra acciones.
def test_limpiar_un_dataset_limpio_no_registra_cambios_de_filas():
    df = pd.DataFrame({"categoria": ["A", "B"], "monto": [10.0, 20.0]})
    limpio, acciones = limpiar(df)
    pd.testing.assert_frame_equal(limpio, df)
    assert acciones == []


# 4. Filtros y exportación

# Las opciones de filtro tienen fechas, categorías y rangos para las columnas esperadas.
def test_opciones_filtro_tiene_el_formato(limpio):
    df, _ = limpio
    opciones = opciones_filtro(df, detectar_tipos(df))
    assert set(opciones) == {"fechas", "categorias", "rangos"}
    assert "Date" in opciones["fechas"]
    assert sorted(opciones["categorias"]["Branch"]) == ["Alex", "Cairo", "Giza"]
    assert "Sales" in opciones["rangos"]


# Filtrar por una sucursal deja exactamente las filas de esa sucursal.
def test_filtrar_por_categoria_deja_solo_esas_filas(limpio):
    df, _ = limpio
    filtrado = aplicar_filtros(df, {"categorias": {"Branch": ["Alex"]}})
    assert len(filtrado) > 0
    assert set(filtrado["Branch"]) == {"Alex"}
    assert len(filtrado) == (df["Branch"] == "Alex").sum()


# Un rango de un solo día incluye las ventas de ese día.
def test_filtrar_por_fecha_incluye_los_extremos(limpio):
    df, _ = limpio
    filtrado = aplicar_filtros(df, {"fechas": {"Date": ("2019-01-01", "2019-01-01")}})
    assert len(filtrado) == (df["Date"] == pd.Timestamp("2019-01-01")).sum()
    assert len(filtrado) > 0


# Filtrar por rango deja solo valores dentro del mínimo y el máximo.
def test_filtrar_por_rango_numerico(limpio):
    df, _ = limpio
    filtrado = aplicar_filtros(df, {"rangos": {"Sales": (100, 500)}})
    assert filtrado["Sales"].between(100, 500).all()


# Una lista de categorías vacía no filtra ninguna fila.
def test_lista_de_categorias_vacia_no_filtra(limpio):
    df, _ = limpio
    assert len(aplicar_filtros(df, {"categorias": {"Branch": []}})) == len(df)


# Filtrar por una columna que no existe lanza ValueError.
def test_filtrar_una_columna_inexistente_lanza_error(limpio):
    df, _ = limpio
    with pytest.raises(ValueError):
        aplicar_filtros(df, {"categorias": {"No existe": ["A"]}})


# Un rango con mínimo mayor que el máximo lanza ValueError.
def test_un_rango_invertido_lanza_error(limpio):
    df, _ = limpio
    with pytest.raises(ValueError):
        aplicar_filtros(df, {"rangos": {"Sales": (500, 100)}})


# CSV y Excel son bytes y contienen exactamente las filas filtradas.
def test_exportaciones_devuelven_bytes_con_las_filas_filtradas(limpio):
    df, _ = limpio
    filtrado = aplicar_filtros(df, {"categorias": {"Branch": ["Giza"]}})
    csv, excel = a_csv(filtrado), a_excel(filtrado)
    assert isinstance(csv, bytes) and isinstance(excel, bytes)
    assert len(pd.read_csv(io.BytesIO(csv), encoding="utf-8-sig")) == len(filtrado)
    assert len(pd.read_excel(io.BytesIO(excel), engine="openpyxl")) == len(filtrado)


@pytest.mark.parametrize("nombre, esperado", [
    ("ventas.csv", "limpio_ventas"),
    ("Ventas.XLSX", "limpio_Ventas"),
    ("Ventas de supermercado", "limpio_Ventas de supermercado"),
])
def test_nombre_descarga_no_repite_la_extension(nombre, esperado):
    assert nombre_descarga(nombre) == esperado
