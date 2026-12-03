# DataLizer

Asistente de preparación y análisis de datasets con perfiles de dominio e IA.
Proyecto de Python del Samsung Innovation Campus 2026 · Equipo Py:Zero.

## Planteamiento

TODO

## Objetivos

TODO

## Herramientas

TODO

## Instalación

Instalar el entorno virtual desde powershell con el comando pip install -r requirements.txt

## Uso

TODO

## Resultado

TODO

## Equipo

- Rol 1 · Datos, pruebas e integración: Noel

- Rol 2 · Análisis estadístico y perfiles: Desiree

- Rol 3 · Visualización, código e informe: (nombre)

- Rol 4 · IA y presentación: (nombre)

- Rol 5 · Aplicación y despliegue: (nombre)

## Aporte de cada rol

### Rol 1 · Datos, pruebas e integración

TODO

### Rol 2 · Análisis estadístico y perfiles

Implementé `analisis.py`, el módulo que calcula las métricas de los tres perfiles de DataLizer. El perfil genérico resume los datos con estadísticas, frecuencias y correlaciones e identifica valores atípicos con el método IQR. El perfil temporal calcula la media móvil, los cambios porcentuales y la tendencia. El perfil comercial calcula el total de ventas, el ticket promedio y qué categorías concentran la mayor parte de las ventas mediante el análisis de Pareto.

También implementé `agrupar()`, que usa el módulo de gráficos para resumir datos por fecha o categoría. Preparé las especificaciones de gráficos de cada perfil y probé los cálculos con los CSV de la galería.

### Rol 3 · Visualización, código e informe

TODO

### Rol 4 · IA y presentación

TODO

### Rol 5 · Aplicación y despliegue

TODO

## Fuentes de los datos

El código de este repositorio usa la licencia MIT (archivo `LICENSE`). Cada dataset conserva su propia licencia.

| Archivo | Fuente (Kaggle) | Autor | Licencia | Descargado | Cambios |
|---|---|---|---|---|---|
| `data/supermarket_sales.csv` | [faresashraf1001/supermarket-sales](https://www.kaggle.com/datasets/faresashraf1001/supermarket-sales), copia de [aungpyaeap/supermarket-sales](https://www.kaggle.com/datasets/aungpyaeap/supermarket-sales) | faresashraf1001 | Apache 2.0 (`data/LICENSE-supermarket-sales.txt`) | 26/11/2026 | Renombrado desde `SuperMarket Analysis.csv` |
| `data/clima_delhi.csv` | [sumanthvrao/daily-climate-time-series-data](https://www.kaggle.com/datasets/sumanthvrao/daily-climate-time-series-data) (archivo de entrenamiento) | sumanthvrao | CC0: Public Domain | 26/11/2026 | Renombrado desde `DailyDelhiClimateTrain.csv` |
| `data/student_performance.csv` | [lainguyn123/student-performance-factors](https://www.kaggle.com/datasets/lainguyn123/student-performance-factors) | lainguyn123 | CC0: Public Domain | 26/11/2026 | Renombrado desde `StudentPerformanceFactors.csv` |
| `data/supermarket_sales_con_errores.csv` | Generado con `data/crear_dataset_con_errores.py` a partir de `supermarket_sales.csv` | Equipo Py:Zero | Apache 2.0 (obra derivada) | — | Errores insertados a propósito (sección 6.1 del documento) |

Los datos se usan sin modificar su contenido. Los errores de origen (por ejemplo, presiones imposibles en el clima de Delhi o notas mayores a 100 en el dataset estudiantil) se conservan y la app los reporta en «Salud de los datos».

## Decisiones

Formato: fecha · decisión · motivo · quién decidió

26/11/2026 · El dataset de supermercado viene de la copia `faresashraf1001/supermarket-sales` (Apache 2.0) · No se pudo confirmar la licencia del original; la copia incluye su licencia y está documentada en `data/` y en «Fuentes de los datos» · Noel

01/12/2026 · La columna de monto del supermercado es `Sales` (no `Total`); sucursales Alex, Cairo y Giza · El archivo descargado usa esos nombres; se actualizan roles, pruebas y el script del dataset con errores · Noel

01/12/2026 · El dataset con errores se guarda en `data/supermarket_sales_con_errores.csv` (no en `data/muestras/`) · Coincide con la estructura de la sección 9 y con `DEMOS` · Noel

01/12/2026 · `diagnosticar` numera las filas con el índice original (desde 0); `limpiar` conserva ese índice · Así los números del reporte siguen apuntando a la fila correcta después de limpiar · Noel y el grupo

01/12/2026 · Una columna de texto es identificador solo si tiene más de 50 valores distintos y al menos 95 % únicos · Evita que una columna pequeña (por ejemplo 10 países) se clasifique como identificador · Noel (pendiente de confirmar en el grupo)

01/12/2026 · Una columna con solo horas (por ejemplo `Time`) se clasifica como texto, no como fecha · Pandas le asigna la fecha de hoy y confundiría al perfil temporal · Noel (pendiente de confirmar en el grupo)

01/12/2026 · Texto con 90 % o más de valores numéricos se clasifica como numérica y se convierte al limpiar · Mismo umbral que las fechas; los valores que no se convierten quedan vacíos y se registran · Noel (pendiente de confirmar en el grupo)

01/12/2026 · En los filtros, una lista de categorías vacía significa «sin filtro» en esa columna · Evita que el usuario quede con cero filas por quitar todas las opciones · Noel (pendiente de confirmar en el grupo)

01/12/2026 · En el registro de limpieza, las acciones que afectan filas completas usan `(todas)` como columna · Mantiene el formato de la sección 10 con las 4 claves · Noel

TODO Grace: total libertad de cambio
