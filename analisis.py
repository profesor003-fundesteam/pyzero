import numpy as np
import pandas as pd

from datos import atipicos_iqr, detectar_tipos

# 1. Funciones de estadística:


def _numericas(df: pd.DataFrame) -> pd.DataFrame:
    """Selecciona columnas de números reales."""
    return df.select_dtypes(include=["integer", "floating"], exclude="timedelta")


def estadisticas_descriptivas(df: pd.DataFrame) -> pd.DataFrame:
    """Devuelve conteo, media, mediana, desviación, mínimo, Q1, Q3 y máximo por columna numérica."""
    numericas = _numericas(df)
    cuartiles = numericas.quantile([0.25, 0.75])

    return pd.DataFrame({
        "conteo": numericas.count(),
        "media": numericas.mean(),
        "mediana": numericas.median(),
        "desviacion": numericas.std(),
        "minimo": numericas.min(),
        "q1": cuartiles.loc[0.25],
        "q3": cuartiles.loc[0.75],
        "maximo": numericas.max(),
    }).rename_axis("columna")


def frecuencias(df: pd.DataFrame, columna: str, top: int = 15) -> pd.DataFrame:
    """Devuelve valor, conteo y porcentaje sobre los valores presentes de una columna."""
    if columna not in df.columns:
        raise ValueError(f"No existe la columna «{columna}» para calcular frecuencias.")
    if top < 0:
        raise ValueError("El límite de frecuencias debe ser cero o un número positivo.")

    conteos = df[columna].value_counts(sort=False, dropna=True)
    conteos = conteos.loc[conteos > 0].sort_values(ascending=False, kind="stable")
    tabla = conteos.head(top).rename_axis("valor").reset_index(name="conteo")
    tabla["porcentaje"] = tabla["conteo"] / conteos.sum() * 100
    return tabla


def correlaciones(df: pd.DataFrame) -> pd.DataFrame:
    """Devuelve la matriz de Pearson, vacía si hay menos de dos columnas numéricas."""
    numericas = _numericas(df)
    if numericas.shape[1] < 2:
        return pd.DataFrame()
    return numericas.corr(method="pearson")

# 2. Funciones de agrupación de los datos:

def agrupar(
        df: pd.DataFrame,
        x: str,
        transformacion: str = "ninguna",
        y: str | None = None,
        agregacion: str = "conteo",
        top: int | None = 15,
) -> pd.DataFrame:
    """Devuelve las columnas grupo y valor después de transformar y agregar."""
    operaciones = {"suma": "sum", "promedio": "mean", "mediana": "median"}
    if x not in df.columns:
        raise ValueError(f"No existe la columna «{x}» para agrupar.")
    if transformacion not in ("ninguna", "dia_semana", "mes", "anio"):
        raise ValueError(f"Transformación de fecha desconocida: «{transformacion}».")
    if agregacion not in operaciones and agregacion not in ("conteo", "ninguna"):
        raise ValueError(f"Agregación desconocida: «{agregacion}».")
    if top is not None and top < 0:
        raise ValueError("El límite de categorías debe ser cero o un número positivo.")

    grupo = df[x]
    es_fecha = pd.api.types.is_datetime64_any_dtype(grupo)
    if transformacion != "ninguna":
        grupo = _transformar_fecha(grupo, transformacion)
        es_fecha = True

    datos = grupo.to_frame(name="grupo")
    if agregacion != "conteo":
        if y is None or y not in df.columns:
            raise ValueError("Selecciona una columna de valores existente.")
        if not pd.api.types.is_numeric_dtype(df[y]):
            raise ValueError(f"La columna de valores «{y}» debe ser numérica.")
        datos["valor"] = df[y]
    datos = datos.dropna()

    if agregacion == "ninguna":
        tabla = datos
    else:
        grupos = datos.groupby("grupo", sort=False, observed=True)
        if agregacion == "conteo":
            valores = grupos.size()
        else:
            valores = grupos["valor"].agg(operaciones[agregacion])
        tabla = valores.reset_index(name="valor")

    if es_fecha:
        tabla = tabla.sort_values("grupo", kind="stable")
        if transformacion == "dia_semana":
            dias = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
            tabla["grupo"] = tabla["grupo"].map(dict(enumerate(dias)))
    else:
        tabla = tabla.sort_values("valor", ascending=False, kind="stable")
        if top is not None:
            categorias = tabla["grupo"].drop_duplicates().head(top)
            tabla = tabla.loc[tabla["grupo"].isin(categorias)]

    return tabla.reset_index(drop=True)


def _convertir_fechas(columna: pd.Series) -> pd.Series:
    """Convierte fechas y deja como vacías las entradas inválidas."""
    mensaje = f"La columna «{columna.name}» debe contener fechas válidas."
    if pd.api.types.is_numeric_dtype(columna):
        raise ValueError(mensaje)

    try:
        fechas = pd.to_datetime(columna, errors="coerce", format="mixed")
    except (TypeError, ValueError) as error:
        raise ValueError(mensaje) from error
    if fechas.isna().all() and columna.notna().any():
        raise ValueError(mensaje)
    return fechas


def _transformar_fecha(columna: pd.Series, transformacion: str) -> pd.Series:
    """Obtiene el día de la semana, el mes o el año de cada fecha."""
    fechas = _convertir_fechas(columna)
    if transformacion == "dia_semana":
        return fechas.dt.day_of_week
    if transformacion == "mes":
        return fechas.dt.strftime("%Y-%m")
    return fechas.dt.year.astype("Int64")


# 3. Funciones de perfiles de dominio:

def _columna_rol(df: pd.DataFrame, roles: dict[str, str], rol: str) -> str:
    """Devuelve la columna asignada a un rol utilizado por el perfil."""
    columna = roles.get(rol)
    if columna is None or columna not in df.columns:
        raise ValueError(f"Selecciona una columna existente para el rol «{rol}».")
    return columna


def _medida(df: pd.DataFrame, roles: dict[str, str], rol: str) -> pd.Series:
    """Devuelve los valores numéricos de la columna asignada al rol."""
    columna = _columna_rol(df, roles, rol)
    serie = df[columna]
    if not pd.api.types.is_any_real_numeric_dtype(serie):
        raise ValueError(f"La columna «{columna}» del rol «{rol}» debe ser numérica.")
    return serie


def _especificacion(
    tipo: str,
    x: str,
    titulo: str,
    *,
    y: str | None = None,
    transformacion: str = "ninguna",
    agregacion: str = "ninguna",
) -> dict:
    """Devuelve una especificación plana del catálogo de gráficos."""
    return {
        "tipo": tipo,
        "x": x,
        "transformacion": transformacion,
        "y": y,
        "agregacion": agregacion,
        "titulo": titulo,
    }


def calcular_generico(df: pd.DataFrame, roles: dict[str, str]) -> dict:
    """Devuelve descriptivas, frecuencias, correlaciones y atipicos por IQR."""
    descriptivas = estadisticas_descriptivas(df)
    tipos = detectar_tipos(df)
    resumen_atipicos = []
    for columna, presentes in descriptivas["conteo"].items():
        cantidad = int(atipicos_iqr(df[columna]).sum()) if presentes else 0
        porcentaje = cantidad / presentes * 100 if presentes else 0.0
        resumen_atipicos.append((columna, cantidad, porcentaje))

    return {
        "descriptivas": descriptivas,
        "frecuencias": {
            columna: frecuencias(df, columna)
            for columna, tipo in tipos.items()
            if tipo == "categorica"
        },
        "correlaciones": correlaciones(df),
        "atipicos": pd.DataFrame(
            resumen_atipicos, columns=["columna", "cantidad", "porcentaje"]
        ),
    }


def graficos_generico(df: pd.DataFrame, roles: dict[str, str]) -> list[dict]:
    """Devuelve histogramas y barras de frecuencia para columnas con datos."""
    numericas = _numericas(df).dropna(axis="columns", how="all").columns[:4]
    categoricas = [
        columna for columna, tipo in detectar_tipos(df).items()
        if tipo == "categorica" and df[columna].notna().any()
    ][:2]
    return [
        _especificacion("histograma", columna, f"Distribución de {columna}")
        for columna in numericas
    ] + [
        _especificacion("barras", columna, f"Frecuencia de {columna}", agregacion="conteo")
        for columna in categoricas
    ]


def calcular_temporal(df: pd.DataFrame, roles: dict[str, str]) -> dict:
    """Devuelve la serie, su periodo, cambio porcentual, extremos, volatilidad y pendiente."""
    columna_fecha = _columna_rol(df, roles, "fecha")
    observaciones = pd.DataFrame({
        "fecha": _convertir_fechas(df[columna_fecha]),
        "valor": _medida(df, roles, "valor"),
    }).dropna()
    dias = observaciones["fecha"].dt.normalize().drop_duplicates().sort_values()
    separacion = dias.diff().median()
    periodo = "D"
    if separacion >= pd.Timedelta(days=28):
        periodo = "ME"
    elif separacion >= pd.Timedelta(days=7):
        periodo = "W"

    valores = observaciones.resample(periodo, on="fecha")["valor"].mean()
    observados = valores.dropna()
    serie = pd.DataFrame({
        "valor": valores,
        "media_movil": valores.rolling(7, min_periods=1).mean(),
    }).dropna(subset=["valor"]).reset_index(names="fecha")

    cambio = pendiente = None
    maximo = {"fecha": None, "valor": None}
    minimo = {"fecha": None, "valor": None}
    if not observados.empty:
        maximo = {"fecha": observados.idxmax(), "valor": float(observados.max())}
        minimo = {"fecha": observados.idxmin(), "valor": float(observados.min())}
    if len(observados) > 1:
        primero = observados.iloc[0]
        if primero != 0:
            cambio = float((observados.iloc[-1] / primero - 1) * 100)
        periodos = np.flatnonzero(valores.notna().to_numpy())
        pendiente = float(np.polyfit(periodos, observados.to_numpy(dtype=float), 1)[0])

    previo = valores.shift().replace(0, np.nan)
    cambios = (valores / previo - 1) * 100
    volatilidad = cambios.std()
    return {
        "periodo": periodo,
        "serie": serie,
        "cambio_porcentual": cambio,
        "maximo": maximo,
        "minimo": minimo,
        "volatilidad": float(volatilidad) if pd.notna(volatilidad) else None,
        "pendiente": pendiente,
    }


def graficos_temporal(df: pd.DataFrame, roles: dict[str, str]) -> list[dict]:
    """Devuelve la especificación de barras para el promedio por mes."""
    fecha = _columna_rol(df, roles, "fecha")
    valor = _columna_rol(df, roles, "valor")
    return [
        _especificacion(
            "barras", fecha, f"Promedio mensual de {valor}",
            y=valor, transformacion="mes", agregacion="promedio",
        ),
    ]


def calcular_comercial(df: pd.DataFrame, roles: dict[str, str]) -> dict:
    """Devuelve total, ticket promedio, participación, Pareto y agrupaciones opcionales."""
    montos = _medida(df, roles, "monto")
    monto = montos.name
    categoria = _columna_rol(df, roles, "categoria")
    fecha, segmento = roles.get("fecha"), roles.get("segmento")

    por_categoria = agrupar(df, categoria, y=monto, agregacion="suma", top=None)
    subtotal = por_categoria["valor"].sum()
    base_participacion = subtotal if subtotal != 0 else np.nan
    por_categoria["participacion"] = por_categoria["valor"] / base_participacion * 100

    pareto = pd.DataFrame(columns=["grupo", "valor", "porcentaje_acumulado"])
    categorias_80 = 0
    if subtotal > 0 and por_categoria["valor"].ge(0).all():
        pareto = por_categoria[["grupo", "valor"]].assign(
            porcentaje_acumulado=por_categoria["participacion"].cumsum()
        )
        categorias_80 = int(pareto["valor"].cumsum().searchsorted(subtotal * 0.8)) + 1

    ticket = montos.mean()
    return {
        "total": float(montos.sum()),
        "ticket_promedio": float(ticket) if pd.notna(ticket) else None,
        "por_categoria": por_categoria,
        "pareto": pareto,
        "categorias_80": categorias_80,
        "por_dia_semana": agrupar(df, fecha, "dia_semana", monto, "suma") if fecha else None,
        "por_mes": agrupar(df, fecha, "mes", monto, "suma") if fecha else None,
        "por_segmento": agrupar(df, segmento, y=monto, agregacion="suma", top=None) if segmento else None,
    }


def graficos_comercial(df: pd.DataFrame, roles: dict[str, str]) -> list[dict]:
    """Devuelve las especificaciones de ventas por categoría, día y segmento."""
    monto = _columna_rol(df, roles, "monto")
    categoria = _columna_rol(df, roles, "categoria")
    especificaciones = [
        _especificacion("barras", categoria, "Total por categoría", y=monto, agregacion="suma"),
    ]
    if roles.get("fecha"):
        especificaciones.append(_especificacion(
            "barras", _columna_rol(df, roles, "fecha"), "Total por día de la semana",
            y=monto, transformacion="dia_semana", agregacion="suma",
        ))
    if roles.get("segmento"):
        especificaciones.append(_especificacion(
            "barras", _columna_rol(df, roles, "segmento"), "Total por segmento",
            y=monto, agregacion="suma",
        ))
    return especificaciones


# 4. Registro de los perfiles de dominio:

PERFILES = {
    "generico": {
        "roles": {},
        "enfoque_ia": "Distribución de las variables, correlaciones y valores atípicos",
        "calcular": calcular_generico,
        "graficos": graficos_generico,
    },
    "temporal": {
        "roles": {
            "fecha": {"tipo": "fecha", "obligatorio": True},
            "valor": {"tipo": "numerica", "obligatorio": True},
            "volumen": {"tipo": "numerica", "obligatorio": False},
        },
        "enfoque_ia": "Evolución en el tiempo, tendencia y variación entre periodos",
        "calcular": calcular_temporal,
        "graficos": graficos_temporal,
    },
    "comercial": {
        "roles": {
            "monto": {"tipo": "numerica", "obligatorio": True},
            "categoria": {"tipo": "categorica", "obligatorio": True},
            "fecha": {"tipo": "fecha", "obligatorio": False},
            "cantidad": {"tipo": "numerica", "obligatorio": False},
            "segmento": {"tipo": "categorica", "obligatorio": False},
        },
        "enfoque_ia": "Concentración de ventas y patrones semanales",
        "calcular": calcular_comercial,
        "graficos": graficos_comercial,
    },
}

def calcular_perfil(df: pd.DataFrame, perfil: str, roles:  dict[str, str]) -> dict:
    """Función que calcula las métricas del perfil elegido sobre los datos de trabajo.

    Devuelve el diccionario de métricas del perfil y las métricas opcionales valen None si falta su rol."""
    return PERFILES[perfil]["calcular"](df, roles)

def graficos_perfil(df: pd.DataFrame, perfil: str, roles: dict[str, str]) -> list[dict]:
    """Función que devuelve las especificaciones de los gráficos fijos del perfil elegido."""
    return PERFILES[perfil]["graficos"](df, roles)

