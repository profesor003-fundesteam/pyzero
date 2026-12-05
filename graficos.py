import base64
import html
import io
from collections.abc import Mapping, Sequence
from typing import Any

from matplotlib.colors import LinearSegmentedColormap
import pandas as pd
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from analisis import agrupar
from datos import detectar_tipos

# 1. Funciones de estilo de los gráficos

_COLORES_CLARO = {
    "principal": "#5145CE",
    "relleno": "#E8E7FB",
    "secundaria": "#0E8C8A",
    "referencia": "#E0603F",
    "fondo": "#FFFFFF",
    "titulo": "#1F2350",
    "ejes": "#58607A",
    "rejilla": "#E3E8F0",
    "divergente": ("#0E8C8A", "#F6F8FB", "#5145CE"),
}

_COLORES_OSCURO = {
    "principal": "#8F87F0",
    "relleno": "#2A2850",
    "secundaria": "#2DD4BF",
    "referencia": "#FB923C",
    "fondo": "#182036",
    "titulo": "#EAF0FA",
    "ejes": "#9EA9BF",
    "rejilla": "#26304A",
    "divergente": ("#2DD4BF", "#182036", "#8F87F0"),
}

_PALETAS = {"claro": _COLORES_CLARO, "oscuro": _COLORES_OSCURO}

_DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
_TIPOS_GRAFICO = {"barras", "linea", "histograma", "dispersion", "boxplot"}
_TRANSFORMACIONES = {"ninguna", "dia_semana", "mes", "anio"}
_AGREGACIONES = {"suma", "promedio", "conteo", "mediana", "ninguna"}

def _preparar_figura(titulo: str, modo: str = "claro") -> tuple[Figure, Axes]:
    """Crea una figura con el título y la paleta del modo seleccionado.

    Args:
        titulo: Texto que aparece como título del gráfico.
        modo: Tema visual; admite ``"claro"`` u ``"oscuro"``.

    Returns:
        La figura de Matplotlib y sus ejes principales.

    Raises:
        ValueError: Si ``modo`` no es ``"claro"`` ni ``"oscuro"``.
    """
    colores = _colores_para_modo(modo)
    fig = Figure(figsize=(8, 4.5), constrained_layout=True, facecolor=colores["fondo"])
    ax = fig.subplots()
    ax.set_facecolor(colores["fondo"])
    # Aplicamos aquí el formato común para que todos los gráficos se vean parte
    # de la misma aplicación y las funciones individuales sean más sencillas.
    ax.set_title(str(titulo), fontsize=14, fontweight="bold", loc="left", pad=14, color=colores["titulo"])
    ax.xaxis.label.set_color(colores["titulo"])
    ax.yaxis.label.set_color(colores["titulo"])
    ax.tick_params(axis="both", labelsize=9, colors=colores["ejes"])
    ax.grid(axis="y", color=colores["rejilla"], alpha=0.9, linestyle="--")
    ax.set_axisbelow(True)
    for borde in ("top", "right"):
        ax.spines[borde].set_visible(False)
    for borde in ("left", "bottom"):
        ax.spines[borde].set_color(colores["ejes"])
    return fig, ax

def _colores_para_modo(modo: str) -> dict[str, Any]:
    """Devuelve los colores del tema solicitado o informa si no existe."""
    if not isinstance(modo, str) or modo not in _PALETAS:
        raise ValueError("El modo debe ser 'claro' u 'oscuro'.")
    return _PALETAS[modo]

def _texto_eje_x(columna: str, transformacion: str) -> str:
    # Aclara en la etiqueta del eje si las fechas se agruparon por día, mes o año.
    sufijos = {"dia_semana": "(día de la semana)", "mes": "(mes)", "anio": "(año)"}
    sufijo = sufijos.get(transformacion)
    return f"{columna} {sufijo}" if sufijo else columna


# 2. Funciones de validación de los gráficos

def validar_especificacion(espec: dict, tipos: dict[str, str]) -> list[str]:
    """Comprueba que el tipo de gráfico y sus columnas sean compatibles.

    Args:
        espec: Tipo de gráfico, columnas X/Y, agregación y transformación.
        tipos: Mapa de columnas a sus tipos detectados.

    Returns:
        Lista de errores; queda vacía si la especificación es válida.
    """
    errores: list[str] = []
    if not isinstance(espec, Mapping):
        return ["La especificación debe ser un diccionario."]

    # La especificación es la instrucción del gráfico: tipo, columnas y cálculo.
    tipo = espec.get("tipo")
    x = espec.get("x")
    y = espec.get("y")
    transformacion = espec.get("transformacion", "ninguna") or "ninguna"
    agregacion = espec.get("agregacion", "ninguna") or "ninguna"

    # Primero validamos que las opciones existan y que las columnas estén en el dataset.
    if tipo not in _TIPOS_GRAFICO:
        errores.append(f"Tipo de gráfico no válido: {tipo!r}. Opciones: {', '.join(sorted(_TIPOS_GRAFICO))}.")
    if not isinstance(tipos, Mapping):
        return errores + ["El catálogo de tipos debe ser un diccionario de columna a tipo."]
    if not isinstance(x, str) or not x:
        errores.append("Debes indicar una columna X.")
    elif x not in tipos:
        errores.append(f"La columna X {x!r} no existe en el dataset.")
    if y is not None and (not isinstance(y, str) or y not in tipos):
        errores.append(f"La columna Y {y!r} no existe en el dataset.")
    if transformacion not in _TRANSFORMACIONES:
        errores.append(f"Transformación no válida: {transformacion!r}.")
    if agregacion not in _AGREGACIONES:
        errores.append(f"Agregación no válida: {agregacion!r}.")
    if not isinstance(x, str) or x not in tipos:
        return errores

    # Luego revisamos que el tipo de dato de cada columna sirva para ese gráfico.
    tipo_x = tipos[x]
    tipo_y = tipos.get(y) if y is not None else None
    es_fecha = tipo_x == "fecha"
    es_categoria = tipo_x in {"categorica", "texto", "identificador"}
    es_numerica = tipo_x == "numerica"

    if transformacion != "ninguna" and not es_fecha:
        errores.append("Las transformaciones solo se pueden aplicar a una columna de fecha.")
    if tipo == "barras":
        if not (es_categoria or es_fecha):
            errores.append("Barras requiere una columna categórica o de fecha como X.")
        if es_fecha and transformacion == "ninguna":
            errores.append("Barras requiere una transformación cuando X es una fecha.")
        if y is not None and tipo_y != "numerica":
            errores.append("Para barras, la columna Y debe ser numérica.")
        if agregacion not in {"suma", "promedio", "mediana", "conteo"}:
            errores.append("Barras requiere suma, promedio, mediana o conteo.")
        elif agregacion != "conteo" and y is None:
            errores.append("Para sumar, promediar o sacar la mediana, elige una columna Y numérica.")
    elif tipo == "linea":
        if not es_fecha:
            errores.append("Línea requiere una columna de fecha como X.")
        if y is None or tipo_y != "numerica":
            errores.append("Línea requiere una columna Y numérica.")
        if agregacion not in {"suma", "promedio", "mediana"}:
            errores.append("Línea requiere suma, promedio o mediana.")
    elif tipo == "histograma":
        if not es_numerica:
            errores.append("Histograma requiere una columna X numérica.")
    elif tipo == "dispersion":
        if not es_numerica or y is None or tipo_y != "numerica":
            errores.append("Dispersión requiere columnas X e Y numéricas.")
    elif tipo == "boxplot":
        if not es_categoria:
            errores.append("Boxplot requiere una columna categórica como X.")
        if y is None or tipo_y != "numerica":
            errores.append("Boxplot requiere una columna Y numérica.")
    return errores

def _validar_o_lanzar(df: pd.DataFrame, espec: dict) -> None:
    # La interfaz de validar_especificacion devuelve todos los problemas juntos.
    # Para dibujar, basta con detenerse y mostrar el primer mensaje claro.
    errores = validar_especificacion(espec, detectar_tipos(df))
    if errores:
        raise ValueError(errores[0])


# 3. Funciones directas de graficación:
def _agrupar_para_grafico(df: pd.DataFrame, espec: dict) -> pd.DataFrame:
    """Usa la función compartida por el Rol 2; no duplica su lógica."""
    # analisis.agrupar aplica la transformación de fechas, la agregación y el
    # límite de categorías. Devuelve siempre las columnas "grupo" y "valor".
    x = espec["x"]
    if detectar_tipos(df[[x]])[x] == "fecha" and not pd.api.types.is_datetime64_any_dtype(df[x]):
        # Si la fecha aún es texto, se convierte para que agrupar la ordene en el tiempo.
        df = df.copy()
        df[x] = pd.to_datetime(df[x], errors="coerce", format="mixed")
    return agrupar(
        df,
        espec["x"],
        transformacion=espec.get("transformacion", "ninguna") or "ninguna",
        y=espec.get("y"),
        agregacion=espec.get("agregacion", "conteo") or "conteo",
        top=15,
    )

def graficar(df: pd.DataFrame, espec: dict, modo: str = "claro") -> Figure:
    """Construye un gráfico directo a partir del DataFrame y su especificación.

    Args:
        df: Datos que se van a visualizar.
        espec: Instrucciones del gráfico y columnas que utilizará.
        modo: Tema visual ``"claro"`` u ``"oscuro"``; por defecto, claro.

    Returns:
        Figura de Matplotlib lista para mostrar o guardar.

    Raises:
        ValueError: Si los datos, la especificación o el modo no son válidos.
    """
    colores = _colores_para_modo(modo)
    if not isinstance(df, pd.DataFrame):
        raise ValueError("Los gráficos requieren un DataFrame.")
    _validar_o_lanzar(df, espec)
    # Guardamos las opciones en variables para usarlas en la rama de dibujo elegida.
    tipo = espec["tipo"]
    x, y = espec["x"], espec.get("y")
    transformacion = espec.get("transformacion", "ninguna") or "ninguna"
    agregacion = espec.get("agregacion", "conteo") or "conteo"
    titulo = espec.get("titulo") or f"{tipo.capitalize()} de {x}"
    fig, ax = _preparar_figura(titulo, modo)

    if tipo in {"barras", "linea"}:
        # Para barras y líneas, primero resumimos los datos por grupo (por ejemplo,
        # ventas por día de la semana) y luego dibujamos el resultado resumido.
        tabla = _agrupar_para_grafico(df, espec)
        if tipo == "linea" and transformacion == "ninguna":
            grupos = pd.to_datetime(tabla["grupo"], errors="coerce")
        else:
            grupos = tabla["grupo"].astype(str).tolist()
        valores = pd.to_numeric(tabla["valor"], errors="coerce").fillna(0).to_numpy()
        if tipo == "barras":
            # Una barra representa el valor agregado de cada categoría o período.
            ax.bar(
                grupos, 
                   valores, 
                color=colores["principal"], 
                edgecolor=colores["fondo"],
                   linewidth=0.8,
                   width=0.72,
            )
            ax.set_ylabel(
                "Cantidad" if y is None or agregacion == "conteo"
                else f"{y} ({agregacion})"
            )
            if len(grupos) > 7:
                ax.tick_params(axis="x", labelrotation=35)
                for etiqueta in ax.get_xticklabels():
                    etiqueta.set_ha("right")
        else:
            # La línea conecta los valores para que se aprecien cambios en el tiempo.
            ax.plot(grupos, valores, color=colores["principal"], linewidth=2.2, marker="o", markersize=4)
            ax.set_ylabel(f"{y} ({agregacion})")
            if len(grupos) > 10:
                ax.tick_params(axis="x", labelrotation=35)
                for etiqueta in ax.get_xticklabels():
                    etiqueta.set_ha("right")
        ax.set_xlabel(_texto_eje_x(x, transformacion))
        if transformacion == "ninguna":
            fig.autofmt_xdate()
    elif tipo == "histograma":
        # Un histograma agrupa números en 20 intervalos y cuenta cuántos caen
        # en cada intervalo; así se ve la distribución de una columna numérica.
        valores = pd.to_numeric(df[x], errors="coerce").dropna().to_numpy()
        if not len(valores):
            raise ValueError(f"La columna {x!r} no contiene valores numéricos para graficar.")
        ax.hist(valores, bins=20, color=colores["principal"], edgecolor="white", alpha=0.92)
        ax.set_xlabel(x)
        ax.set_ylabel("Frecuencia")
    elif tipo == "dispersion":
        # Cada punto representa una fila: su posición combina los valores X e Y.
        puntos = df[[x, y]].apply(pd.to_numeric, errors="coerce").dropna()
        # Si hay muchas filas, una muestra fija mantiene el gráfico legible y repetible.
        if len(puntos) > 2000:
            puntos = puntos.sample(n=2000, random_state=42)
        if puntos.empty:
            raise ValueError("No hay pares numéricos completos para el gráfico de dispersión.")
        ax.scatter(
            puntos[x], puntos[y], s=28, alpha=0.72, color=colores["principal"], 
            edgecolors="white", linewidth=0.35
        ) 
        ax.set_xlabel(x)
        ax.set_ylabel(y)
    else:  # boxplot
        # El boxplot compara la distribución numérica de Y entre categorías de X.
        trabajo = df[[x, y]].copy()
        trabajo[y] = pd.to_numeric(trabajo[y], errors="coerce")
        trabajo = trabajo.dropna()
        # Limitamos a las 15 categorías más frecuentes para que las etiquetas no se amontonen.
        top_categorias = trabajo[x].value_counts().head(15).index
        trabajo = trabajo[trabajo[x].isin(top_categorias)]
        categorias = list(dict.fromkeys(trabajo[x].tolist()))
        grupos = [trabajo.loc[trabajo[x] == categoria, y].to_numpy() for categoria in categorias]
        if not grupos:
            raise ValueError("No hay datos completos para construir el boxplot.")
        ax.boxplot(
            grupos, 
            tick_labels=[str(c) for c in categorias], 
            patch_artist=True,
            boxprops={"facecolor": colores["relleno"], "color": colores["principal"]},
            medianprops={"color": colores["referencia"], "linewidth": 1.5},
            whiskerprops={"color": colores["ejes"]},
            capprops={"color": colores["ejes"]},
        )
        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.tick_params(axis="x", labelrotation=25)
        for etiqueta in ax.get_xticklabels():
            etiqueta.set_ha("right")
    return fig


def graficos_especiales(perfil: str, metricas: dict, modo: str = "claro") -> list[Figure]:
    """Genera los gráficos especiales disponibles para el perfil analizado.

    Args:
        perfil: Perfil de análisis (genérico, comercial o temporal).
        metricas: Resultados ya calculados por el módulo de análisis.
        modo: Tema visual ``"claro"`` u ``"oscuro"``; por defecto, claro.

    Returns:
        Figuras correspondientes a las métricas disponibles para el perfil.

    Raises:
        ValueError: Si el modo visual no es válido.
    """
    # Estos gráficos reciben resultados ya calculados por analisis.py. Aquí solo
    # se convierten en visualizaciones; no se vuelven a calcular las métricas.
    colores = _colores_para_modo(modo)
    metricas = metricas or {}
    figuras: list[Figure] = []
    if perfil == "generico":
        # El mapa de calor muestra correlaciones: valores cercanos a 1/-1 indican
        # relación positiva/negativa y valores cercanos a 0, relación lineal débil.
        corr = metricas.get("correlaciones")
        if isinstance(corr, pd.DataFrame) and not corr.empty:
            fig, ax = _preparar_figura("Mapa de calor de correlaciones", modo)
            matriz = corr.apply(pd.to_numeric, errors="coerce")
            mapa_correlacion = LinearSegmentedColormap.from_list(
                "datalizer_correlacion",
                colores["divergente"],
            )
            imagen = ax.imshow(matriz.to_numpy(), cmap=mapa_correlacion, vmin=-1, vmax=1, aspect="auto")
            ax.set_xticks(range(len(matriz.columns)), labels=matriz.columns, rotation=35, ha="right")
            ax.set_yticks(range(len(matriz.index)), labels=matriz.index)
            ax.grid(False)
            barra_color = fig.colorbar(imagen, ax=ax, label="Correlación")
            barra_color.set_label("Correlación", color=colores["ejes"])
            barra_color.ax.tick_params(colors=colores["ejes"])
            barra_color.outline.set_edgecolor(colores["ejes"])
            figuras.append(fig)
    elif perfil == "comercial":
        # Pareto ordena categorías por valor y dibuja el porcentaje acumulado para
        # ver qué categorías concentran la mayor parte del resultado.
        pareto = metricas.get("pareto")
        if isinstance(pareto, pd.DataFrame) and not pareto.empty:
            columnas = {str(c).casefold(): c for c in pareto.columns}
            grupo_col = columnas.get("grupo")
            valor_col = columnas.get("valor")
            pct_col = columnas.get("porcentaje_acumulado")
            if grupo_col and valor_col and pct_col:
                tabla = pareto.head(15)
                fig, ax = _preparar_figura("Análisis de Pareto por categoría", modo)
                etiquetas = tabla[grupo_col].astype(str).tolist()
                valores = pd.to_numeric(tabla[valor_col], errors="coerce").fillna(0).to_numpy()
                acumulado = pd.to_numeric(tabla[pct_col], errors="coerce").fillna(0).to_numpy()
                ax.bar(
                    etiquetas, valores, 
                    color=colores["principal"],
                    alpha=0.92, edgecolor=colores["fondo"], linewidth=0.6,
                )
                ax.set_ylabel("Valor")
                ax.set_xlabel("Categoría")
                ax.tick_params(axis="x", labelrotation=30)
                for etiqueta in ax.get_xticklabels():
                    etiqueta.set_ha("right")
                ax2 = ax.twinx()
                ax2.plot(etiquetas, acumulado, color=colores["secundaria"], marker="o", linewidth=2.2)
                ax2.axhline(80, color=colores["referencia"], linestyle="--", linewidth=1.4)
                ax2.set_ylabel("Porcentaje acumulado",color=colores["titulo"])
                ax2.tick_params(axis="y", colors=colores["ejes"])
                for borde in ax2.spines.values():
                    borde.set_color(colores["ejes"])
                ax2.set_ylim(0, 105)
                ax2.grid(False)
                figuras.append(fig)
    elif perfil == "temporal":
        # La serie temporal compara los valores observados con su media móvil,
        # que ayuda a distinguir la tendencia de las variaciones puntuales.
        serie = metricas.get("serie")
        if isinstance(serie, pd.DataFrame) and not serie.empty and {"fecha", "valor"}.issubset(serie.columns):
            tabla = serie.copy()
            tabla["fecha"] = pd.to_datetime(tabla["fecha"], errors="coerce")
            tabla["valor"] = pd.to_numeric(tabla["valor"], errors="coerce")
            tabla = tabla.dropna(subset=["fecha", "valor"]).sort_values("fecha")
            if not tabla.empty:
                fig, ax = _preparar_figura("Serie temporal y media móvil", modo)
                ax.plot(tabla["fecha"], tabla["valor"], color=colores["principal"], label="Valor", linewidth=1.6)
                if "media_movil" in tabla:
                    media = pd.to_numeric(tabla["media_movil"], errors="coerce")
                    ax.plot(tabla["fecha"], media, color=colores["secundaria"], label="Media móvil", linewidth=2.6)
                ax.set_xlabel("Fecha")
                ax.set_ylabel("Valor")
                leyenda = ax.legend(frameon=False)
                for texto in leyenda.get_texts():
                    texto.set_color(colores["ejes"])
                fig.autofmt_xdate()
                figuras.append(fig)
    return figuras


# 4. Funciones de código (Convierten especificaciones de la app en código de Python)

def generar_codigo(espec: dict, nombre_archivo: str = "datos.csv") -> str:
    """Genera código Python que reproduce el gráfico solicitado.

    Args:
        espec: Especificación del gráfico que se va a convertir en código.
        nombre_archivo: Ruta del CSV que leerá el código generado.

    Returns:
        Código Python listo para copiar y ejecutar con la paleta clara.

    Raises:
        ValueError: Si faltan columnas o las opciones del gráfico no son válidas.
    """
    # Esta función no dibuja en la aplicación: arma y devuelve un texto Python
    # que el usuario puede copiar y ejecutar por su cuenta.
    # Validación estructural aquí; el catálogo de tipos depende del DataFrame real.
    if not isinstance(espec, Mapping) or espec.get("tipo") not in _TIPOS_GRAFICO:
        raise ValueError("La especificación debe incluir un tipo de gráfico válido.")
    tipo = espec["tipo"]
    x = espec.get("x")
    y = espec.get("y")
    trans = espec.get("transformacion", "ninguna") or "ninguna"
    agg = espec.get("agregacion", "conteo") or "conteo"
    titulo = espec.get("titulo") or f"{tipo.capitalize()} de {x}"
    if not isinstance(x, str) or not x:
        raise ValueError("La especificación debe incluir una columna X.")
    if trans not in _TRANSFORMACIONES or agg not in _AGREGACIONES:
        raise ValueError("La transformación o agregación no pertenece al catálogo permitido.")

    # repr evita que nombres de columnas, títulos o rutas rompan la plantilla.
    x_repr, y_repr = repr(x), repr(y)
    titulo_repr, archivo_repr = repr(str(titulo)), repr(str(nombre_archivo))
    lector = "read_excel" if str(nombre_archivo).lower().endswith(".xlsx") else "read_csv"
    encabezado = f'''import pandas as pd
import matplotlib.pyplot as plt

df = pd.{lector}({archivo_repr})
'''
    if tipo in {"barras", "linea"}:
        # Preparamos la columna X según la transformación elegida para las fechas.
        if trans == "dia_semana":
            prep = f'''df[{x_repr}] = pd.to_datetime(df[{x_repr}], errors="coerce", format="mixed")
dias = {repr(_DIAS)}
df["_grupo"] = df[{x_repr}].dt.day_of_week.map(dict(enumerate(dias)))
orden = dias
'''
        elif trans == "mes":
            prep = f'''df[{x_repr}] = pd.to_datetime(df[{x_repr}], errors="coerce", format="mixed")
df["_grupo"] = df[{x_repr}].dt.to_period("M").astype(str)
orden = sorted(df["_grupo"].dropna().unique())
'''
        elif trans == "anio":
            prep = f'''df[{x_repr}] = pd.to_datetime(df[{x_repr}], errors="coerce", format="mixed")
df["_grupo"] = df[{x_repr}].dt.year
orden = sorted(df["_grupo"].dropna().unique())
'''
        else:
            if tipo == "linea":
                prep = f'''df[{x_repr}] = pd.to_datetime(df[{x_repr}], errors="coerce", format="mixed")
df["_grupo"] = df[{x_repr}]
orden = sorted(df["_grupo"].dropna().unique())
'''
            else:
                prep = f'''df["_grupo"] = df[{x_repr}]
orden = None
'''
        # Si no se indica Y, o se pide conteo, contamos las filas de cada grupo.
        # Para las demás agregaciones aplicamos el método correspondiente a Y.
        if y is None or agg == "conteo":
            expr = 'df.groupby("_grupo", dropna=True).size()'
        else:
            metodo = {"suma": "sum", "promedio": "mean", "mediana": "median"}.get(agg)
            if metodo is None:
                raise ValueError("Esta agregación requiere suma, promedio, mediana o conteo.")
            expr = f'df.groupby("_grupo", dropna=True)[{y_repr}].{metodo}()'
        chart = f'''tabla = {expr}
if orden is not None:
    tabla = tabla.reindex([item for item in orden if item in tabla.index])
else:
    tabla = tabla.sort_values(ascending=False).head(15)

fig, ax = plt.subplots(figsize=(8, 4.5))
'''
        if tipo == "barras":
            chart += 'ax.bar(tabla.index.astype(str), tabla.values, color="#2563EB")\n'
        elif trans == "ninguna":
            chart += 'ax.plot(tabla.index, tabla.values, color="#2563EB", marker="o")\n'
        else:
            chart += 'ax.plot(tabla.index.astype(str), tabla.values, color="#2563EB", marker="o")\n'
        ylabel = "Cantidad" if y is None or agg == "conteo" else f"{y} ({agg})"
        ajuste_fechas = (
            "fig.autofmt_xdate()\n"
            if tipo == "linea" and trans == "ninguna"
            else ""
        )
        chart += f'''ax.set_title({titulo_repr})
ax.set_xlabel({_texto_eje_x(x, trans)!r})
ax.set_ylabel({ylabel!r})
ax.tick_params(axis="x", labelrotation=35)
{ajuste_fechas}fig.tight_layout()
plt.show()
'''
        return encabezado + prep + chart
    if tipo == "histograma":
        return encabezado + f'''fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hist(pd.to_numeric(df[{x_repr}], errors="coerce").dropna(), bins=20, color="#2563EB")
ax.set_title({titulo_repr})
ax.set_xlabel({x_repr})
ax.set_ylabel("Frecuencia")
fig.tight_layout()
plt.show()
'''
    if tipo == "dispersion":
        if not isinstance(y, str):
            raise ValueError("Dispersión requiere una columna Y.")
        return encabezado + f'''puntos = df[[{x_repr}, {y_repr}]].apply(pd.to_numeric, errors="coerce").dropna()
if len(puntos) > 2000:
    puntos = puntos.sample(n=2000, random_state=42)
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.scatter(puntos[{x_repr}], puntos[{y_repr}], alpha=0.65, color="#2563EB")
ax.set_title({titulo_repr})
ax.set_xlabel({x_repr})
ax.set_ylabel({y_repr})
fig.tight_layout()
plt.show()
'''
    if not isinstance(y, str):
        raise ValueError("Boxplot requiere una columna Y.")
    return encabezado + f'''datos = df[[{x_repr}, {y_repr}]].copy()
datos[{y_repr}] = pd.to_numeric(datos[{y_repr}], errors="coerce")
datos = datos.dropna().copy()
top = datos[{x_repr}].value_counts().head(15).index
datos = datos[datos[{x_repr}].isin(top)]
grupos = [datos.loc[datos[{x_repr}] == categoria, {y_repr}].to_numpy()
          for categoria in datos[{x_repr}].drop_duplicates()]
etiquetas = [str(categoria) for categoria in datos[{x_repr}].drop_duplicates()]
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.boxplot(grupos, tick_labels=etiquetas, patch_artist=True)
ax.set_title({titulo_repr})
ax.set_xlabel({x_repr})
ax.set_ylabel({y_repr})
fig.tight_layout()
plt.show()
'''


def generar_codigo_especial(perfil: str, roles: dict, nombre_archivo: str = "datos.csv") -> str | None:
    """Devuelve código pandas/Matplotlib independiente que reproduce el gráfico especial del perfil.

    Repite los mismos pasos que analisis.py y graficos_especiales: mapa de calor de
    correlaciones (genérico), Pareto por categoría (comercial) o serie con media
    móvil de 7 periodos (temporal). Devuelve None si el perfil no tiene gráfico
    especial o le falta un rol obligatorio.
    """
    roles = roles or {}
    archivo_repr = repr(str(nombre_archivo))
    lector = "read_excel" if str(nombre_archivo).lower().endswith(".xlsx") else "read_csv"
    encabezado = f'''import pandas as pd
import matplotlib.pyplot as plt

df = pd.{lector}({archivo_repr})
'''
    if perfil == "generico":
        return encabezado + '''corr = df.select_dtypes(include=["integer", "floating"]).corr()
fig, ax = plt.subplots(figsize=(8, 4.5))
imagen = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
ax.set_xticks(range(len(corr.columns)), labels=corr.columns, rotation=35, ha="right")
ax.set_yticks(range(len(corr.index)), labels=corr.index)
fig.colorbar(imagen, ax=ax, label="Correlación")
ax.set_title("Mapa de calor de correlaciones")
fig.tight_layout()
plt.show()
'''
    if perfil == "comercial":
        monto, categoria = roles.get("monto"), roles.get("categoria")
        if not monto or not categoria:
            return None
        return encabezado + f'''tabla = df.groupby({categoria!r})[{monto!r}].sum().sort_values(ascending=False)
acumulado = tabla.cumsum() / tabla.sum() * 100
tabla, acumulado = tabla.head(15), acumulado.head(15)
etiquetas = tabla.index.astype(str)

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.bar(etiquetas, tabla.values, color="#2563EB")
ax.set_xlabel("Categoría")
ax.set_ylabel("Valor")
ax.tick_params(axis="x", labelrotation=30)
ax2 = ax.twinx()
ax2.plot(etiquetas, acumulado.values, color="#F59E0B", marker="o")
ax2.axhline(80, color="#EF4444", linestyle="--", linewidth=1)
ax2.set_ylim(0, 105)
ax2.set_ylabel("Porcentaje acumulado")
ax.set_title("Análisis de Pareto por categoría")
fig.tight_layout()
plt.show()
'''
    if perfil == "temporal":
        fecha, valor = roles.get("fecha"), roles.get("valor")
        if not fecha or not valor:
            return None
        return encabezado + f'''datos = pd.DataFrame({{
    "fecha": pd.to_datetime(df[{fecha!r}], errors="coerce", format="mixed"),
    "valor": pd.to_numeric(df[{valor!r}], errors="coerce"),
}}).dropna()

# Periodo según la separación típica entre fechas: diario, semanal o mensual.
dias = datos["fecha"].dt.normalize().drop_duplicates().sort_values()
separacion = dias.diff().median()
periodo = "D"
if separacion >= pd.Timedelta(days=28):
    periodo = "ME"
elif separacion >= pd.Timedelta(days=7):
    periodo = "W"

valores = datos.resample(periodo, on="fecha")["valor"].mean()
media_movil = valores.rolling(7, min_periods=1).mean()
hay_dato = valores.notna()

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(valores.index[hay_dato], valores[hay_dato], color="#2563EB", label="Valor")
ax.plot(media_movil.index[hay_dato], media_movil[hay_dato], color="#F59E0B", label="Media móvil")
ax.set_xlabel("Fecha")
ax.set_ylabel("Valor")
ax.legend(frameon=False)
ax.set_title("Serie temporal y media móvil")
fig.autofmt_xdate()
fig.tight_layout()
plt.show()
'''
    return None


# 5. Funciones para el informe en HTML:

def _figura_a_base64(fig: Figure) -> str:
    """Serializa una figura PNG y devuelve su contenido codificado en base64."""
    # BytesIO mantiene la imagen en memoria; base64 permite incluirla dentro
    # del propio HTML sin crear archivos PNG separados.
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=110, bbox_inches="tight")
    return base64.b64encode(buffer.getvalue()).decode("ascii")

def _valor_html(valor: Any) -> str:
    """Convierte un valor de métrica en HTML legible y con texto escapado."""
    # Convierte distintos tipos de resultados (tablas, listas y valores simples)
    # a HTML. `escape=True` y html.escape evitan interpretar texto como etiquetas HTML.
    if isinstance(valor, pd.DataFrame):
        if valor.empty:
            return "<p class='muted'>Sin datos para mostrar.</p>"
        mostrar_indice = (
            valor.index.name is not None
            or not isinstance(valor.index, pd.RangeIndex)
        )
        return valor.to_html(
            index=mostrar_indice,
            border=0,
            classes="tabla",
            na_rep="—",
            escape=True,
        )
    if isinstance(valor, pd.Series):
        return valor.to_frame().to_html(border=0, classes="tabla", na_rep="—", escape=True)
    if isinstance(valor, Mapping):
        return "<dl>" + "".join(
            f"<dt>{html.escape(str(k))}</dt><dd>{_valor_html(v)}</dd>" for k, v in valor.items()
        ) + "</dl>"
    if isinstance(valor, Sequence) and not isinstance(valor, (str, bytes, bytearray)):
        return "<ul>" + "".join(f"<li>{_valor_html(v)}</li>" for v in valor) + "</ul>"
    if valor is None:
        return "<span class='muted'>—</span>"
    if isinstance(valor, (float, np.floating)):
        return html.escape(f"{float(valor):,.3f}")
    return html.escape(str(valor))

def generar_informe(
    nombre: str,
    ficha: dict,
    decision: dict,
    metricas: dict,
    acciones: list[dict],
    figuras: list[Figure],
    interpretacion: dict | None = None,
) -> str:
    """Construye un informe HTML autocontenido con ficha, métricas y gráficos.

    Args:
        nombre: Nombre del dataset que aparecerá en el encabezado.
        ficha: Resumen de filas, columnas, tipos, nulos y valores únicos.
        decision: Perfil detectado y origen de la decisión.
        metricas: Resultados del análisis que se incluirán en el informe.
        acciones: Acciones de limpieza realizadas o registradas.
        figuras: Figuras de Matplotlib, opcionalmente junto a un título.
        interpretacion: Resumen, hallazgos, supuestos, conclusiones y alertas.

    Returns:
        Documento HTML con las figuras PNG incrustadas en base64.
    """
    # Normalizamos argumentos opcionales para poder trabajar con diccionarios
    # y listas vacíos cuando alguna etapa no tenga resultados.
    ficha = ficha or {}
    decision = decision or {}
    metricas = metricas or {}
    acciones = acciones or []
    figuras = figuras or []
    interpretacion = interpretacion or {}
    perfil = decision.get("perfil", "generico")
    origen = decision.get("origen", "usuario")
    justificacion = interpretacion.get("resumen") or decision.get("justificacion") or "Análisis sin IA."
    hallazgos = interpretacion.get("hallazgos", [])
    supuestos = interpretacion.get("supuestos", [])
    siguiente_paso = interpretacion.get("siguiente_paso", "")
    conclusiones = interpretacion.get("conclusiones", [])

    # Solo estos tres valores van en las tarjetas de resumen.
    metadatos = {
        clave: ficha.get(clave)
        for clave in ("filas", "columnas", "duplicados")
        if clave in ficha
    }

    # Tipos, nulos y valores únicos se mostrarán juntos en una tabla.
    tipos = ficha.get("tipos", {})
    nulos = ficha.get("nulos", {})
    unicos = ficha.get("unicos", {})

    if not isinstance(tipos, Mapping):
        tipos = {}
    if not isinstance(nulos, Mapping):
        nulos = {}
    if not isinstance(unicos, Mapping):
        unicos = {}

    total_filas = int(ficha.get("filas", 0) or 0)
    filas_tabla = []
    total_nulos = 0
    columnas_con_nulos = 0

    for columna, tipo in tipos.items():
        cantidad_nulos = int(nulos.get(columna, 0) or 0) 
        cantidad_unicos = unicos.get(columna, "—")
        
        total_nulos += cantidad_nulos
        columnas_con_nulos += cantidad_nulos > 0
        
        porcentaje_nulos = (
            cantidad_nulos / total_filas * 100
            if total_filas > 0 else 0
        )
        completitud = max(0, 100 - porcentaje_nulos)
        clase_nulos = "nulos-alerta" if cantidad_nulos else "nulos-cero"

        filas_tabla.append(
            f"<tr>"
            f"<td>{html.escape(str(columna))}</td>"
            f"<td><span class='tipo-badge'>{html.escape(str(tipo))}</span></td>"
            f"<td class='{clase_nulos}'>{cantidad_nulos} "
            f"({porcentaje_nulos:.1f}%)</td>"
            f"<td>{_valor_html(cantidad_unicos)}</td>"
            f"<td><div class='barra-completitud'>"
            f"<span style='width:{completitud:.1f}%'></span>"
            f"</div>{completitud:.0f}%</td>"
            f"</tr>"
 )

    total_celdas = total_filas * len(tipos)
    porcentaje_completo = (
        (total_celdas - total_nulos) / total_celdas * 100
        if total_celdas > 0 else 0
    )

    resumen_calidad = (
        f"{len(tipos)} columnas · {columnas_con_nulos} con valores nulos · "
        f"{porcentaje_completo:.1f}% de celdas completas"
    )

    tabla_ficha_html = (
        "<table class='ficha-tabla'>"
        "<thead><tr>"
        "<th>Columna</th><th>Tipo</th><th>Nulos</th>"
        "<th>Valores únicos</th><th>Completitud</th>"
        "</tr></thead>"
        f"<tbody>{''.join(filas_tabla)}</tbody>"
        "</table>"
        if filas_tabla
        else "<p class='muted'>No hay columnas para mostrar.</p>"
    )

    # Los valores simples se muestran en tarjetas.
    # Las tablas y listas se mantienen en secciones de ancho completo.
    tarjetas_metricas = []
    secciones_metricas = []

    for clave, valor in metricas.items():
        titulo = html.escape(str(clave).replace("_", " ").capitalize())

        es_valor_complejo = isinstance(
            valor, (pd.DataFrame, pd.Series, Mapping)
        ) or (
            isinstance(valor, Sequence)
            and not isinstance(valor, (str, bytes, bytearray))
        )

        if es_valor_complejo:
            secciones_metricas.append(
                f"<section><h3>{titulo}</h3>{_valor_html(valor)}</section>"
            )
        else:
            tarjetas_metricas.append(
                f"<div class='kpi-card'>"
                f"<span class='kpi-label'>{titulo}</span>"
                f"<strong>{_valor_html(valor)}</strong>" 
                f"</div>"
            )

    metricas_html = ""

    if tarjetas_metricas:
        metricas_html += (
            f"<div class='tarjetas'>{''.join(tarjetas_metricas)}</div>"
        )

    metricas_html += "".join(secciones_metricas)

    if not metricas_html:
        metricas_html = (
            "<p class='muted'>No hay métricas disponibles.</p>"
        )

    # Cada Figure se serializa como PNG base64 y queda dentro del HTML exportado.
    # También se acepta (título, Figure) para que la interfaz pueda poner nombres.
    imagenes = []
    for indice, elemento in enumerate(figuras, start=1):
        titulo_figura = f"Gráfico {indice}"
        fig = elemento
        if isinstance(elemento, tuple) and len(elemento) == 2:
            titulo_figura, fig = elemento
        if isinstance(fig, Figure):
            imagenes.append(
                f"<figure><figcaption>{html.escape(str(titulo_figura))}</figcaption>"
                f"<img alt='{html.escape(str(titulo_figura))}' src='data:image/png;base64,{_figura_a_base64(fig)}'>"
                "</figure>"
            )
    # Estilos del informe: legible en pantalla y con reglas básicas para imprimirlo.
    css = """

    :root {
        color-scheme: light;
        --ink: #252b3d;
        --muted: #697386;
        --indigo: #1F2350;
        --primary: #5145CE;
        --teal: #0E8C8A;
        --line: #e1e5ee;
        --soft: #f6f7fb;
        --paper: #ffffff;
    }

    * { box-sizing: border-box; }
    body {
        margin: 0;
        padding: 34px 18px;
        background: #f0f2f7;
        color: var(--ink);
        font-family: Arial, Helvetica, sans-serif;
        line-height: 1.55;
    }
    .report-shell {
        max-width: 1080px;
        margin: 0 auto;
        padding: 30px;
        background: var(--paper);
        border: 1px solid var(--line);
        border-radius: 18px;
        box-shadow: 0 14px 38px rgba(31, 35, 80, .08);
    }
    .report-header {
        margin: -30px -30px 28px;
        padding: 30px 34px;
        color: #fff;
        background: linear-gradient(125deg, #1F2350 0%, #5145CE 100%);
        border-radius: 18px 18px 0 0;
    }
    .eyebrow {
        margin: 0 0 8px;
        color: #dedcff;
        font-size: .76rem;
        font-weight: 700;
        letter-spacing: .12em;
        text-transform: uppercase;
    }
    .report-header h1 {
        margin: 0 0 4px;
        color: #fff;
        font-size: clamp(1.7rem, 3vw, 2.2rem);
        line-height: 1.2;
    }
    .dataset-name { margin: 0 0 17px; color: #f0efff; font-size: 1rem; }
    .metadata { display: flex; flex-wrap: wrap; gap: 8px; }
    .metadata span {
        padding: 5px 11px;
        border: 1px solid rgba(255,255,255,.35);
        border-radius: 999px;
        color: #fff;
        font-size: .82rem;
    }
    .report-section {
        margin: 24px 0;
        padding: 0 0 22px;
        border-bottom: 1px solid var(--line);
    }
    .section-title {
        display: flex;
        align-items: center;
        gap: 11px;
        margin: 0 0 15px;
        padding-bottom: 10px;
        border-bottom: 1px solid var(--line);
    }
    .section-number {
        color: var(--primary);
        font-size: .78rem;
        font-weight: 700;
        letter-spacing: .08em;
    }
    .section-title h2 { margin: 0; color: var(--indigo); font-size: 1.2rem; }
    h3 { color: var(--indigo); font-size: 1rem; }
    .muted { color: var(--muted); }

    .tarjetas {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 13px;
        margin: 14px 0;
    }
    .kpi-card {
        min-width: 0;
        padding: 15px 17px;
        background: #fbfbfe;
        border: 1px solid var(--line);
        border-top: 3px solid var(--primary);
        border-radius: 11px;
    }
    .kpi-label { display: block; margin-bottom: 4px; color: var(--muted); font-size: .8rem; }
    .kpi-card strong { color: var(--indigo); font-size: 1.5rem; overflow-wrap: anywhere; }
    .resumen-calidad {
        margin: 14px 0;
        padding: 11px 14px;
        background: #edf7f6;
        border-left: 4px solid var(--teal);
        border-radius: 7px;
        color: #246765;
        font-size: .9rem;
    }
    .tabla-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 11px; }
    .ficha-tabla, .tabla { width: 100%; border-collapse: collapse; font-size: .86rem; }
    .ficha-tabla th {
        padding: 10px 12px;
        background: #f0efff;
        color: var(--indigo);
        text-align: left;
    }
    .ficha-tabla td, .tabla th, .tabla td {
        padding: 9px 12px;
        border-bottom: 1px solid #e9ebf2;
        text-align: left;
    }
    .ficha-tabla tbody tr:nth-child(even), .tabla tbody tr:nth-child(even) { background: #fafbfc; }
    .ficha-tabla tbody tr:last-child td, .tabla tbody tr:last-child td { border-bottom: 0; }
    .tipo-badge {
        display: inline-block;
        padding: 3px 8px;
        border-radius: 999px;
        background: #f0efff;
        color: var(--indigo);
        font-size: .78rem;
    }
    .nulos-cero { color: var(--muted); }
    .nulos-alerta { color: #a45135; font-weight: 700; }
    .barra-completitud {
        display: inline-block;
        width: 65px;
        height: 7px;
        margin-right: 7px;
        overflow: hidden;
        vertical-align: middle;
        background: #e5e8ef;
        border-radius: 999px;
    }
    .barra-completitud span { display: block; height: 100%; background: var(--teal); border-radius: inherit; }
    .alerta {
        margin-top: 14px;
        padding: 12px 15px;
        background: #fff7ed;
        border-left: 4px solid #E0603F;
        border-radius: 7px;
    }
    .alerta h3 { margin: 0 0 6px; color: #9a432e; }
    .hallazgos, .supuestos, .conclusiones {
        margin: 12px 0;
        padding: 13px 15px;
        background: #f6f5ff;
        border-left: 4px solid var(--primary);
        border-radius: 7px;
    }
    .hallazgos h3, .supuestos h3, .conclusiones h3 { margin: 0 0 6px; }
    .siguiente-paso {
        margin: 12px 0;
        padding: 13px 15px;
        background: #edf7f6;
        border-left: 4px solid var(--teal);
        border-radius: 7px;
    }
    .metricas section {
        margin: 12px 0;
        padding: 15px;
        overflow-x: auto;
        background: #fbfbfe;
        border: 1px solid var(--line);
        border-radius: 11px;
    }
    .metricas section h3 { margin-top: 0; }
    .tabla { min-width: 520px; }
    figure {
        margin: 14px 0;
        padding: 17px;
        background: #fff;
        border: 1px solid var(--line);
        border-radius: 12px;
        break-inside: avoid;
    }
    figure img { display: block; width: 100%; max-width: 100%; height: auto; margin-top: 8px; }
    figcaption { color: var(--indigo); font-weight: 700; }
    dt { margin-top: 8px; color: var(--indigo); font-weight: 700; }
    dd { margin-left: 0; color: var(--muted); }
    footer { margin-top: 27px; padding-top: 12px; border-top: 1px solid var(--line); font-size: .8rem; }

    @media (max-width: 700px) {
        body { padding: 12px; }
        .report-shell { padding: 18px; border-radius: 12px; }
        .report-header { margin: -18px -18px 20px; padding: 23px 18px; border-radius: 12px 12px 0 0; }
        .tarjetas { grid-template-columns: 1fr; }
        .ficha-tabla { min-width: 650px; }
    }
    @media print {
        body { padding: 0; background: #fff; }
        .report-shell { max-width: none; padding: 0; border: 0; box-shadow: none; }
        .report-header { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
        .report-section, .kpi-card, figure { break-inside: avoid; }
        .tabla-wrap { overflow: visible; }
    }

    """
    # Construimos los bloques finales del reporte y escapamos nombres/texto dinámico.
    cards = "".join(
        f"<div class='kpi-card'>"
        f"<span class='kpi-label'>{html.escape(str(clave).capitalize())}</span>"
        f"<strong>{_valor_html(valor)}</strong>"
        f"</div>"
        for clave, valor in metadatos.items()
    ) or "<p class='muted'>No hay ficha técnica disponible.</p>"
    accion_html = _valor_html(acciones) if acciones else "<p class='muted'>No se registraron acciones de limpieza.</p>"
    idioma = html.escape(str(interpretacion.get("idioma", "es")))
    advertencias = _valor_html(interpretacion.get("advertencias", []))
    advertencias_html = (
        f"<aside class='alerta'><h3>Advertencias</h3>{advertencias}</aside>"
        if interpretacion.get("advertencias") else ""
    )
    items_hallazgos = "".join(
        f"<li><strong>{html.escape(str(h.get('metrica', '')))}:</strong> "
        f"{html.escape(str(h.get('texto', '')))}</li>"
        for h in hallazgos or []
        if isinstance(h, Mapping)
    )
    hallazgos_html = (
        f"<div class='hallazgos'><h3>Hallazgos</h3><ul>{items_hallazgos}</ul></div>"
        if items_hallazgos else ""
    )
    supuestos_html = (
        f"<div class='supuestos'><h3>Supuestos</h3>{_valor_html(supuestos)}</div>"
        if supuestos else ""
    )
    siguiente_paso_html = (
        f"<aside class='siguiente-paso'><strong>Siguiente paso:</strong> "
        f"{html.escape(str(siguiente_paso))}</aside>"
        if siguiente_paso else ""
    )
    conclusiones_html = (
        f"<div class='conclusiones'><h3>Conclusiones</h3>{_valor_html(conclusiones)}</div>"
        if conclusiones else ""
    )
    contenido_graficos = (
        "".join(imagenes)
        if imagenes else "<p class='muted'>No se generaron gráficos.</p>"
    )
    return f"""<!DOCTYPE html>
<html lang="{idioma}">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Informe DataLizer · {html.escape(str(nombre))}</title>
    <style>{css}</style>
</head>
<body>
<main class="report-shell">
    <header class="report-header">
        <p class="eyebrow">DataLizer · Informe de análisis</p>
        <h1>Informe del dataset</h1>
        <p class="dataset-name">{html.escape(str(nombre))}</p>
        <div class="metadata">
            <span>Perfil: {html.escape(str(perfil))}</span>
            <span>Origen: {html.escape(str(origen))}</span>
        </div>
    </header>

    <section class="report-section">
        <div class="section-title"><span class="section-number">01</span><h2>Ficha técnica</h2></div>
        <div class="tarjetas">{cards}</div>
        <div class="resumen-calidad">{resumen_calidad}</div>
        <div class="tabla-wrap">{tabla_ficha_html}</div>
    </section>

    <section class="report-section">
        <div class="section-title"><span class="section-number">02</span><h2>Interpretación</h2></div>
        <p>{html.escape(str(justificacion))}</p>
        {hallazgos_html}
        {supuestos_html}
        {siguiente_paso_html}
        {conclusiones_html}
        {advertencias_html}
    </section>

    <section class="report-section">
        <div class="section-title"><span class="section-number">03</span><h2>Acciones de limpieza</h2></div>
        {accion_html}
    </section>

    <section class="report-section metricas">
        <div class="section-title"><span class="section-number">04</span><h2>Métricas del perfil</h2></div>
        {metricas_html}
    </section>

    <section class="report-section">
        <div class="section-title"><span class="section-number">05</span><h2>Gráficos</h2></div>
        {contenido_graficos}
    </section>

    <footer class="muted"><p>Informe generado por DataLizer.</p></footer>
</main>
</body>
</html>"""