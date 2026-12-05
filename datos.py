import csv
import io
import json
from pathlib import Path
from typing import BinaryIO

import pandas as pd

# 1. Funciones de carga de los datos

# Definición de la ruta de datos
RUTA_DATOS = Path(__file__).with_name("data")

# Definición de los dataset demo a utilizar
DEMOS = {
    "Ventas de supermercado": {
        "archivo": "supermarket_sales.csv",
        "descripcion": "1000 ventas de 3 sucursales, enero a marzo de 2019.",
        "perfil": "comercial",
    },
    "Clima diario de Delhi": {
        "archivo": "clima_delhi.csv",
        "descripcion": "Temperatura, humedad, viento y presión diarios.",
        "perfil": "temporal",
    },
    "Factores de rendimiento estudiantil": {
        "archivo": "student_performance.csv",
        "descripcion": "Factores asociados a la nota de 6607 estudiantes.",
        "perfil": "generico",
    },
    "Ventas de supermercado (con errores)": {
        "archivo": "supermarket_sales_con_errores.csv",
        "descripcion": "Copia con errores conocidos para mostrar la limpieza.",
        "perfil": "comercial",
    },
}

CODIFICACIONES = ("utf-8-sig", "latin-1")
SEPARADORES = ",;\t|"


def _validar_tabla(df: pd.DataFrame) -> pd.DataFrame:
    """"
    Arroja un ValueError si el DataFrame a analizar está vacío. De otra forma, devuelve el DataFrame completo.
    """
    if df.empty or len(df.columns) == 0:
        raise ValueError("El archivo no tiene filas con datos.")
    return df


def _detectar_separador(texto: str) -> str:
    """
    Analiza una muestra de texto para deducir el separador del archivo .csv
    Si no logra identificarlo, devuelve ','
    """
    try:
        return csv.Sniffer().sniff(texto[:20000], delimiters=SEPARADORES).delimiter
    except csv.Error:
        return ","


def _leer_csv(contenido: bytes) -> pd.DataFrame:
    """
    Intenta decodificar el archivo .csv según los codificadores válidos.
    Arroja un UnicodeDecodeError si el formato no es válido para ninguno.
    Arroja un ValueError si el archivo está vacío y si no se pudo leer.
    Devuelve el DataFrame pasado por el método de validación.
    """
    for codificacion in CODIFICACIONES:
        try:
            texto = contenido.decode(codificacion)
            break
        except UnicodeDecodeError:
            continue
    if not texto.strip():
        raise ValueError("El archivo está vacío.")
    try:
        df = pd.read_csv(io.StringIO(texto), sep=_detectar_separador(texto))
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise ValueError(f"No se pudo leer el CSV: revisa su formato ({error}).") from error
    return _validar_tabla(df)


def _leer_excel(contenido: bytes) -> pd.DataFrame:
    """
    Arroja ValueError si no logra leer el archivo.
    Devuelve el DataFrame pasado por el método de validación.
    """
    try:
        df = pd.read_excel(io.BytesIO(contenido), sheet_name=0, engine="openpyxl")
    except Exception as error:
        raise ValueError("No se pudo leer el Excel: debe ser un archivo .xlsx válido.") from error
    return _validar_tabla(df)


def cargar_archivo(archivo: BinaryIO) -> pd.DataFrame:
    """
    Valida y carga un archivo binario en un DataFrame de Pandas.
    Arroja un ValueError si la extensión no es compatible o el archivo está vacío.
    Devuelve un DataFrame con los datos cargados.
    """
    nombre = getattr(archivo, "name", "") # Extrae de forma segura el nombre del archivo
    extension = Path(nombre).suffix.lower()
    if extension not in (".csv", ".xlsx"):
        raise ValueError(
            f"Formato no compatible: «{extension or nombre}». Sube un archivo .csv o .xlsx."
        )
    contenido = archivo.read()
    if not contenido:
        raise ValueError("El archivo está vacío.")
    if extension == ".csv":
        return _leer_csv(contenido)
    return _leer_excel(contenido)


def cargar_demo(nombre: str) -> pd.DataFrame:
    """
    Valida y carga los datasets de demostración para el MVP.
    Arroja ValueError si no existe el dataset o no lo encuentra.
    Devuelve la información almacenada en la ruta.
    """
    if nombre not in DEMOS:
        raise ValueError(f"No existe el dataset de demostración «{nombre}».")
    ruta = RUTA_DATOS / DEMOS[nombre]["archivo"]
    if not ruta.exists():
        raise ValueError(
            f"No se encontró el archivo «{ruta.name}» en data/. "
            "Si es el dataset con errores, genera el archivo con data/crear_dataset_con_errores.py."
        )
    return _leer_csv(ruta.read_bytes())


# 2. Funciones de revisión de los datos:

# Constantes aplicables a umbrales de métodos:

UMBRAL_CONVERSION = 0.90      # Establece el porcentaje necesario para detectar el tipo de columna. (Numérico, fecha)
UMBRAL_IDENTIFICADOR = 0.95   # Establece el porcentaje para distinguir entre identificador o categórica en el dataset.
MAX_CATEGORIAS = 50           # Establece el máximo de categorias para que un gráfico sea entendible
PROPORCION_CATEGORIAS = 0.05  # Alternativa al máximo de categorías si los valores distintos son <= 5% de las filas
UMBRAL_NO_NEGATIVOS = 0.95    # Usado en el método diagnosticar para identificar valores imposibles


def _es_texto(serie: pd.Series) -> bool:
    """
    Recibe una serie de pandas y retorna un valor booleano.
    Determina si una columna puede contener texto.
    """
    return pd.api.types.is_string_dtype(serie) or pd.api.types.is_object_dtype(serie)


def _proporcion_numerica(serie: pd.Series) -> float:
    """
    Calcula la proporción de valores no nulos de una serie de pandas que son convertibles a números.
    Devuelve un valor flotante entre 0.0 y 1.0 que representa el porcentaje de elementos numéricos válidos.
    """
    valores = serie.dropna()
    if valores.empty:
        return 0.0
    return float(pd.to_numeric(valores, errors="coerce").notna().mean())


def _proporcion_fecha(serie: pd.Series) -> float:
    """
    Calcula la proporción de valores no nulos que pueden convertirse a fechas válidas.
    Devuelve un valor flotante entre 0.0 y 1.0 que representa la proporción de elementos
    no nulos que corresponden a fechas válidas.
    """
    conteos = serie.dropna().astype(str).value_counts()
    if conteos.empty:
        return 0.0
    fechas = pd.to_datetime(pd.Series(conteos.index), errors="coerce", format="mixed")
    validas = fechas.notna().to_numpy()
    if not validas.any():
        return 0.0
    dias = set(fechas[validas].dt.normalize())
    if dias == {pd.Timestamp.today().normalize()}:
        return 0.0
    return float(conteos.to_numpy()[validas].sum() / conteos.sum())


def detectar_tipos(df: pd.DataFrame) -> dict[str, str]:
    """
    Mira cada columna de un DataFrame y lo etiqueta con uno de cinco tipos:
    1. numerica
    2. fecha
    3. identificador
    4. categorica
    5. texto

    Sirve para que el resto de la aplicación decida lo que puede hacer con cada columna.
    Devuelve un diccionario con par columna:tipo.
    """
    tipos = {}
    for columna in df.columns: # Recorre las columnas en el DataFrame.
        serie = df[columna]
        valores = serie.dropna()
        if pd.api.types.is_bool_dtype(serie):
            tipos[columna] = "categorica"
        elif pd.api.types.is_numeric_dtype(serie):
            tipos[columna] = "numerica"
        elif pd.api.types.is_datetime64_any_dtype(serie):
            tipos[columna] = "fecha"
        elif valores.empty:
            tipos[columna] = "texto"
        elif _es_texto(serie) and _proporcion_numerica(serie) >= UMBRAL_CONVERSION:
            tipos[columna] = "numerica"
        elif _es_texto(serie) and _proporcion_fecha(serie) >= UMBRAL_CONVERSION:
            tipos[columna] = "fecha"
        else:
            unicos = valores.nunique()
            if unicos > MAX_CATEGORIAS and unicos / len(valores) >= UMBRAL_IDENTIFICADOR:
                tipos[columna] = "identificador"
            elif unicos <= MAX_CATEGORIAS or unicos <= PROPORCION_CATEGORIAS * len(df):
                tipos[columna] = "categorica"
            else:
                tipos[columna] = "texto"
    return tipos


def crear_ficha(df: pd.DataFrame) -> dict:
    """
    Construye la ficha técnica del dataset para mostrar al usuario y como contexto del modelo de IA.
    Carga una muestra del dataset y recoge datos estadísticos sencillos.
    """
    muestra = json.loads(df.head(5).to_json(orient="records", date_format="iso", force_ascii=False))
    return {
        "filas": len(df),
        "columnas": len(df.columns),
        "tipos": detectar_tipos(df),
        "nulos": {columna: int(n) for columna, n in df.isna().sum().items()},
        "unicos": {columna: int(n) for columna, n in df.nunique().items()},
        "duplicados": int(df.duplicated().sum()),
        "muestra": muestra,
    }


def atipicos_iqr(serie: pd.Series) -> pd.Series:
    """
    Marca los valores en una columna numérica que son atípicos siguiendo la regla IQR.
    Arroja un ValueError si la columna no es numérica
    Devuelve una columna de valores booleanos
    
    """
    if not pd.api.types.is_numeric_dtype(serie) or pd.api.types.is_bool_dtype(serie):
        raise ValueError(f"La columna «{serie.name}» debe ser numérica para buscar atípicos.")
    q1, q3 = serie.quantile(0.25), serie.quantile(0.75)
    iqr = q3 - q1
    fuera = (serie < q1 - 1.5 * iqr) | (serie > q3 + 1.5 * iqr)
    return fuera.fillna(False).astype(bool) # True: Outlier, False: Normal


def _como_numero(serie: pd.Series) -> pd.Series:
    """
    Convierte una serie a tipo numérico si aún no lo es, transformando valores inválidos en NaN.
    Devuelve una serie de pandas con tipo de dato numérico y valores NaN.
    """
    if pd.api.types.is_numeric_dtype(serie) and not pd.api.types.is_bool_dtype(serie):
        return serie
    return pd.to_numeric(serie, errors="coerce")


def _problemas(serie: pd.Series, mascara: pd.Series, columna: str, problema: str) -> pd.DataFrame:
    """
    Construye un reporte tabular con los registros de una serie que presentan un error.
    Devuelve un DataFrame detallando cada incidencia encontrada. Si el problema es 'vacío'
    cada campo se registra de esa forma.
    """
    filas = serie.loc[mascara]
    return pd.DataFrame({
        "fila": filas.index,
        "columna": columna,
        "problema": problema,
        "valor": filas.astype(str).to_numpy() if problema != "vacío" else "",
    })


def diagnosticar(df: pd.DataFrame) -> pd.DataFrame:
    """
    Analiza un DataFrame para detectar problemas de calidad de datos por celda y fila.

    Evalúa todas las columnas en busca de valores nulos y filas duplicadas.
    Para las columnas inferidas como numéricas, detecta adicionalmente valores atípicos mediante
    rango intercuartílico (IQR) y valores negativos cuando la columna es predominantemente no negativa.

    Devuelve un DataFrame ordenado por número de fila.
    Los tipos de problema reportados son:
    - 'vacío': Celdas con valores nulos (NaN/None).
    -'atípico (IQR)': Valores numéricos fuera de los límites del rango intercuartílico
    -'posible valor imposible (negativo)': Valores < 0 en columnas donde la proporción de valores >=0
    alcanza o supera 'UMBRAL_NO_NEGATIVOS'
    """
    tipos = detectar_tipos(df)
    partes = []
    for columna in df.columns:
        serie = df[columna]
        partes.append(_problemas(serie, serie.isna(), columna, "vacío"))
        if tipos[columna] != "numerica":
            continue
        numeros = _como_numero(serie)
        if numeros.notna().sum() == 0:
            continue
        partes.append(_problemas(numeros, atipicos_iqr(numeros), columna, "atípico (IQR)"))
        negativos = numeros < 0
        if (numeros.dropna() >= 0).mean() >= UMBRAL_NO_NEGATIVOS and negativos.any():
            partes.append(
                _problemas(numeros, negativos, columna, "posible valor imposible (negativo)")
            )
    duplicadas = df.duplicated(keep="first")
    partes.append(pd.DataFrame({
        "fila": df.index[duplicadas],
        "columna": "(todas)",
        "problema": "duplicado",
        "valor": "",
    }))
    partes = [parte for parte in partes if not parte.empty]
    if not partes:
        return pd.DataFrame(columns=["fila", "columna", "problema", "valor"])
    problemas = pd.concat(partes, ignore_index=True)
    return problemas.sort_values("fila", kind="stable").reset_index(drop=True)


# 3. Funciones de limpieza de los datos:

def _accion(accion: str, columna: str, filas: int, detalle: str) -> dict:
    """
    Construye una entrada del registro de limpieza de los datos.
    Devuelve un diccionario con parámetros de la entrada del registro.
    """
    return {"accion": accion, "columna": columna, "filas": int(filas), "detalle": detalle}


def _recortar_espacios(serie: pd.Series) -> pd.Series:
    """
    Limpia una columna de texto de dos formas:
    1. Elimina espacios en el inicio y final de cada valor
    2. Transforma valores con solo espacios en celdas vacías (NaN)

    Devuelve una nueva columna y no modifica la que recibe.
    """
    if pd.api.types.is_string_dtype(serie):
        recortada = serie.str.strip()
    else:
        recortada = serie.map(lambda valor: valor.strip() if isinstance(valor, str) else valor)
    return recortada.mask(recortada == "")


def _unificar_variantes(serie: pd.Series) -> tuple[pd.Series, int]:
    """
    Encuentra variantes de escritura en la misma categoría y las reescribe a la forma más frecuente.
    Devuelve una serie con las variantes reemplazadas con el valor más frecuente.
    """
    conteos = serie.dropna().value_counts()
    forma_por_clave = {}
    for valor in conteos.index:
        clave = " ".join(str(valor).casefold().split())
        forma_por_clave.setdefault(clave, valor)
    reemplazos = {
        valor: forma_por_clave[" ".join(str(valor).casefold().split())]
        for valor in conteos.index
    }
    reemplazos = {valor: forma for valor, forma in reemplazos.items() if valor != forma}
    if not reemplazos:
        return serie, 0
    return serie.replace(reemplazos), len(reemplazos)


def limpiar(
    df: pd.DataFrame, rellenar_mediana: bool = False, eliminar_vacios: bool = False
) -> tuple[pd.DataFrame, list[dict]]:
    """
    Ejecuta in pipeline secuencial de limpieza y estandarización sobre un DataFrame.

    No modifica el DataFrame original. Aplica las transformaciones en el siguiente orden:
    1. Elimina filas y columnas completamente vacías.
    2. Recorta espacios en blanco en columnas de texto (convirtiendo cadenas vacías en nulos).
    3. Unifica variantes de mayúsculas/minúsculas en columnas categóricas.
    4. Convierte columnas detectadas como 'numerica' o 'fecha' a sus tipos nativos.
    5. Elimina filas duplicadas exactas (conservando la primera aparición).
    6. (Opcional) Imputa valores nulos en columnas numéricas usando la mediana.
    7. (Opcional) Elimina cualquier fila que aún conserve al menos un valor nulo.

    Devuelve una tupla '(df_limpio, acciones)' donde:
    -'df_limpio': Copia del DataFrame con todas las transformaciones aplicadas.
    -'acciones': Lista de diccionarios generados por '_accion' que registran el historial auditado
    de cada cambio realizado.
    """
    df = df.copy()
    acciones = []

    filas_antes = len(df)
    df = df.dropna(how="all")
    if len(df) < filas_antes:
        acciones.append(_accion(
            "Eliminar filas vacías", "(todas)", filas_antes - len(df),
            f"Se eliminaron {filas_antes - len(df)} filas sin ningún dato.",
        ))
    for columna in [c for c in df.columns if df[c].isna().all()]:
        df = df.drop(columns=columna)
        acciones.append(_accion(
            "Eliminar columna vacía", columna, len(df),
            f"La columna «{columna}» no tenía datos y se eliminó.",
        ))

    for columna in df.columns:
        if not _es_texto(df[columna]):
            continue
        antes = df[columna]
        despues = _recortar_espacios(antes)
        cambiadas = int((antes.notna() & antes.ne(despues)).sum())
        if cambiadas:
            df[columna] = despues
            acciones.append(_accion(
                "Recortar espacios", columna, cambiadas,
                f"Se recortaron espacios en {cambiadas} valores de «{columna}»; "
                "los textos vacíos quedaron como vacíos.",
            ))

    tipos = detectar_tipos(df)
    for columna, tipo in tipos.items():
        if tipo != "categorica" or not _es_texto(df[columna]):
            continue
        antes = df[columna]
        despues, variantes = _unificar_variantes(antes)
        if variantes:
            cambiadas = int((antes.notna() & antes.ne(despues)).sum())
            df[columna] = despues
            acciones.append(_accion(
                "Unificar mayúsculas", columna, cambiadas,
                f"Se unificaron {variantes} variantes de escritura en «{columna}» "
                f"({cambiadas} filas); quedan {despues.nunique()} categorías.",
            ))

    for columna, tipo in tipos.items():
        serie = df[columna]
        if tipo == "numerica" and not pd.api.types.is_numeric_dtype(serie):
            df[columna] = pd.to_numeric(serie, errors="coerce")
            destino = "número"
        elif tipo == "fecha" and not pd.api.types.is_datetime64_any_dtype(serie):
            df[columna] = pd.to_datetime(serie, errors="coerce", format="mixed")
            destino = "fecha"
        else:
            continue
        convertidas = int(df[columna].notna().sum())
        perdidas = int(serie.notna().sum()) - convertidas
        detalle = f"Se convirtieron {convertidas} valores de «{columna}» a {destino}."
        if perdidas:
            detalle += f" {perdidas} valores no se pudieron convertir y quedaron vacíos."
        acciones.append(_accion(f"Convertir a {destino}", columna, convertidas, detalle))

    duplicadas = int(df.duplicated().sum())
    if duplicadas:
        df = df.drop_duplicates()
        acciones.append(_accion(
            "Eliminar duplicados", "(todas)", duplicadas,
            f"Se eliminaron {duplicadas} filas duplicadas exactas (se conserva la primera).",
        ))

    if rellenar_mediana:  # Evalúa la condición opcional de rellenar valores nulos con mediana.
        for columna in df.columns:
            serie = df[columna]
            if pd.api.types.is_bool_dtype(serie) or not pd.api.types.is_numeric_dtype(serie):
                continue
            vacios = int(serie.isna().sum())
            if vacios and serie.notna().any():
                mediana = serie.median()
                df[columna] = serie.fillna(mediana)
                acciones.append(_accion(
                    "Rellenar con la mediana", columna, vacios,
                    f"Se rellenaron {vacios} vacíos de «{columna}» con la mediana ({mediana:.2f}).",
                ))

    if eliminar_vacios:  #  Evalúa la condición opcional de eliminar los espacios vacíos.
        filas_antes = len(df)
        df = df.dropna(how="any")
        if len(df) < filas_antes:
            acciones.append(_accion(
                "Eliminar filas con vacíos", "(todas)", filas_antes - len(df),
                f"Se eliminaron {filas_antes - len(df)} filas con al menos un vacío.",
            ))

    return df, acciones


# 4. Funciones de filtro y exportación de los datos:

def _como_fecha(serie: pd.Series) -> pd.Series:
    """
    Convierte una serie a tipo fecha/hora si aún no lo es, transformando valores inválidos en (NaT)
    """
    if pd.api.types.is_datetime64_any_dtype(serie):
        return serie
    return pd.to_datetime(serie, errors="coerce", format="mixed")


def opciones_filtro(df: pd.DataFrame, tipos: dict[str, str]) -> dict:
    """
    Extrae los límites y valores disponibles por columna para construir controles de filtrado.

    Inspecciona cada columna según su tipo semántico y calcula el rango o catálogo de valores válidos
    (ignorando nulos). Las columnas sin datos válidos o con tipos no filtrables se omiten.

    Devuelve un diccionario estructurado en los límites por columna.
    """
    opciones = {"fechas": {}, "categorias": {}, "rangos": {}}
    for columna, tipo in tipos.items():
        if columna not in df.columns:
            continue
        serie = df[columna]
        if tipo == "fecha":
            fechas = _como_fecha(serie).dropna()
            if not fechas.empty:
                opciones["fechas"][columna] = (fechas.min().date(), fechas.max().date())
        elif tipo == "categorica":
            valores = serie.dropna().unique().tolist()
            if valores:
                opciones["categorias"][columna] = sorted(valores, key=str)
        elif tipo == "numerica":
            numeros = _como_numero(serie).dropna()
            if not numeros.empty:
                opciones["rangos"][columna] = (float(numeros.min()), float(numeros.max()))
    return opciones


def _revisar_columna(df: pd.DataFrame, columna: str) -> None:
    """
    Valida que una columna exista en el DataFrame antes de aplicar un filtro.
    Arroja un ValueError si la columna no forma parte del dataframe.
    """
    if columna not in df.columns:
        raise ValueError(f"No se puede filtrar: no existe la columna «{columna}».")


def aplicar_filtros(df: pd.DataFrame, filtros: dict) -> pd.DataFrame:
    """
    Filtra un DataFrame aplicando criterios combinados (AND) de fechas, categorías y rangos numéricos.

    Todos los criterios activos se evalúan de forma acumulativa. Si una categoría recibe una lista vacía 
    de valores, ese filtro se ignora. Los límites 'None' en fechas o rangos indican ausencia de cota inferior
    o superior.

    Arroja o ValueError si alguna columna no existe en el DataFrame, si 'fecha_inicio' es posterior a 'fecha_fin'
    o si 'minimo' es mayor que 'maximo'

    Devuelve una copia del DataFrame que contiene únicamente las filas que cumplen con todos los criterios especificados.
    """
    mascara = pd.Series(True, index=df.index)

    for columna, (inicio, fin) in filtros.get("fechas", {}).items():
        _revisar_columna(df, columna)
        fechas = _como_fecha(df[columna])
        if inicio is not None and fin is not None and pd.Timestamp(inicio) > pd.Timestamp(fin):
            raise ValueError(f"En «{columna}», la fecha inicial es posterior a la final.")
        if inicio is not None:
            mascara &= fechas >= pd.Timestamp(inicio).normalize()
        if fin is not None:
            mascara &= fechas < pd.Timestamp(fin).normalize() + pd.Timedelta(days=1)

    for columna, valores in filtros.get("categorias", {}).items():
        _revisar_columna(df, columna)
        if valores:
            mascara &= df[columna].isin(list(valores))

    for columna, (minimo, maximo) in filtros.get("rangos", {}).items():
        _revisar_columna(df, columna)
        if minimo is not None and maximo is not None and minimo > maximo:
            raise ValueError(f"En «{columna}», el mínimo es mayor que el máximo.")
        numeros = _como_numero(df[columna])
        if minimo is not None:
            mascara &= numeros >= minimo
        if maximo is not None:
            mascara &= numeros <= maximo

    return df.loc[mascara.fillna(False).astype(bool)].copy()


def nombre_descarga(nombre: str) -> str:
    """
    Devuelve el nombre base de los archivos descargados («limpio_<nombre sin extensión>»).
    La página Análisis usa el mismo nombre en el código Python generado, para que
    el código lea exactamente el CSV que el usuario descargó en Preparación.
    """
    base = str(nombre or "dataset")
    if Path(base).suffix.lower() in (".csv", ".xlsx"):
        base = Path(base).stem
    return f"limpio_{base}"


def a_csv(df: pd.DataFrame) -> bytes:
    """
    Convierte un DataFrame a un archivo .csv.
    """
    return df.to_csv(index=False).encode("utf-8-sig")


def a_excel(df: pd.DataFrame) -> bytes:
    """
    Convierte un DataFrame en memoria a un archivo Excel (.xlsx).
    """
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False, engine="openpyxl")
    return buffer.getvalue()
