from pathlib import Path

import numpy as np
import pandas as pd

RUTA_DATOS = Path(__file__).parent
ORIGEN = RUTA_DATOS / "supermarket_sales.csv" # Se utiliza ese archivo como base para este nuevo dataset.
DESTINO = RUTA_DATOS / "supermarket_sales_con_errores.csv"

SEMILLA = 42 # Establece la semilla para que la generación no cambie.
COLUMNA_CATEGORIA = "Product line"
COLUMNAS_VACIOS = ("Rating", "Payment", "Quantity")
COLUMNA_CANTIDAD = "Quantity"
COLUMNA_MONTO = "Sales"

# Constantes de proporción para la generación de errores en el dataset.

PROPORCION_VARIANTES = 0.10
PROPORCION_VACIOS = 0.05
CANTIDAD_NEGATIVOS = 5
CANTIDAD_ATIPICOS = 5
FACTOR_ATIPICO = 10
MONTO_MINIMO_ATIPICO = 100
CANTIDAD_DUPLICADOS = 30

# Métodos para el script de generación automática del dataset con errores para la demo.


def _variante(valor: str, numero: int) -> str:
    """
    Crea distintas variantes del mismo valor de texto para validar el funcionamiento de la app.
    Devuelve una lista de formas variables del valor.
    """
    formas = ("  " + valor.lower(), valor.upper(), valor + "  ")
    return formas[numero % len(formas)]


def _alterar_categorias(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """
    Altera las categorías del DataFrame usando np.random.Generator.
    Devuelve el DataFrame alterado.
    """
    df = df.copy()
    filas = rng.choice(df.index, size=round(len(df) * PROPORCION_VARIANTES), replace=False)
    for numero, fila in enumerate(filas):
        df.loc[fila, COLUMNA_CATEGORIA] = _variante(df.loc[fila, COLUMNA_CATEGORIA], numero)
    return df


def _insertar_vacios(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """
    Inserta aleatoriamente espacios vacíos en el DataFrame.
    Devuelve el nuevo DataFrame.
    """
    df = df.copy()
    cantidad = round(len(df) * PROPORCION_VACIOS)
    for columna in COLUMNAS_VACIOS:
        filas = rng.choice(df.index, size=cantidad, replace=False)
        df.loc[filas, columna] = np.nan
    return df


def _insertar_negativos(df: pd.DataFrame, rng: np.random.Generator) -> tuple[pd.DataFrame, np.ndarray]:
    """
    Inserta valores negativos en el DataFrame de forma aleatoria.
    Devuelve una tupla con el DataFrame y sus filas.
    """
    df = df.copy()
    candidatas = df.index[df[COLUMNA_CANTIDAD].notna() & (df[COLUMNA_CANTIDAD] > 0)]
    filas = rng.choice(candidatas, size=CANTIDAD_NEGATIVOS, replace=False)
    df.loc[filas, COLUMNA_CANTIDAD] = -df.loc[filas, COLUMNA_CANTIDAD]
    return df, filas


def _insertar_atipicos(df: pd.DataFrame, rng: np.random.Generator) -> tuple[pd.DataFrame, np.ndarray]:
    """
    Inserta valores atípicos en el DataFrame de forma aleatoria.
    Devuelve una tupla con el DataFrame y sus filas.
    """
    df = df.copy()
    candidatas = df.index[df[COLUMNA_MONTO] >= MONTO_MINIMO_ATIPICO]
    filas = rng.choice(candidatas, size=CANTIDAD_ATIPICOS, replace=False)
    df.loc[filas, COLUMNA_MONTO] = df.loc[filas, COLUMNA_MONTO] * FACTOR_ATIPICO
    return df, filas


def _agregar_duplicados(
    df: pd.DataFrame, rng: np.random.Generator, excluir: np.ndarray
) -> pd.DataFrame:
    """
    Agrega valores duplicados al DataFrame de forma aleatoria.
    Devuelve el DataFrame modificado.
    """
    candidatas = df.index.difference(excluir)
    filas = rng.choice(candidatas, size=CANTIDAD_DUPLICADOS, replace=False)
    return pd.concat([df, df.loc[filas]], ignore_index=True)


def _verificar(df: pd.DataFrame, original: pd.DataFrame) -> None:
    """
    Verifica que se hayan introducido errores en el DataFrame de forma sistemática.
    Arroja ValueError si los resultados de las funciones no devuelven el resultado esperado.
    """
    esperadas = len(original) + CANTIDAD_DUPLICADOS
    if len(df) != esperadas:
        raise ValueError(f"Se esperaban {esperadas} filas y hay {len(df)}.")
    if int(df.duplicated().sum()) != CANTIDAD_DUPLICADOS:
        raise ValueError(f"Se esperaban {CANTIDAD_DUPLICADOS} duplicados exactos.")
    if int((df[COLUMNA_CANTIDAD] < 0).sum()) != CANTIDAD_NEGATIVOS:
        raise ValueError(f"Se esperaban {CANTIDAD_NEGATIVOS} cantidades negativas.")
    categorias = df[COLUMNA_CATEGORIA].dropna().str.strip().str.casefold().nunique()
    if categorias != original[COLUMNA_CATEGORIA].nunique():
        raise ValueError("Las variantes de categoría no se reducen a las categorías originales.")


def main() -> None:
    """
    Método de ejecución general del programa.

    Aplica todos los cambios e introduce los errores respectivamente al nuevo DataFrame.
    Por último, guarda el archivo modificado y verifica los resultados cambiados.
    """
    original = pd.read_csv(ORIGEN, encoding="utf-8-sig")
    rng = np.random.default_rng(SEMILLA)
    df = _alterar_categorias(original, rng)
    df = _insertar_vacios(df, rng)
    df, negativos = _insertar_negativos(df, rng)
    df, atipicos = _insertar_atipicos(df, rng)
    df = _agregar_duplicados(df, rng, np.concatenate([negativos, atipicos]))
    df[COLUMNA_CANTIDAD] = df[COLUMNA_CANTIDAD].astype("Int64")
    _verificar(df, original)
    df.to_csv(DESTINO, index=False, encoding="utf-8")
    print(f"Guardado {DESTINO.name}: {len(df)} filas.")
    print(f"Negativos en las filas {sorted(negativos.tolist())}.")
    print(f"Atípicos en las filas {sorted(atipicos.tolist())}.")


# Ejecución de main()
if __name__ == "__main__":
    main()
