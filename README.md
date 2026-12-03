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

- Rol 3 · Visualización, código e informe: Adrian

- Rol 4 · IA y presentación: (nombre)

- Rol 5 · Aplicación y despliegue: (nombre)

## Aporte de cada rol

### Rol 1 · Datos, pruebas e integración

TODO

### Rol 2 · Análisis estadístico y perfiles

Mi parte en DataLizer fue desarrollar `analisis.py`, donde hice los cálculos para los tres perfiles. En el genérico resumí los datos con estadísticas, frecuencias y correlaciones y usé el método IQR para detectar valores atípicos. El temporal incluye la media móvil, los cambios porcentuales y la tendencia, y el comercial reúne el total de ventas, el ticket promedio y el análisis de Pareto para ver qué categorías concentran más ventas.

También hice la función `agrupar()` para que el módulo de gráficos pueda resumir los datos por fecha o categoría, preparé las especificaciones de gráficos de cada perfil y probé los cálculos con los CSV de la galería.

### Rol 3 · Visualización, código e informe

Mi parte en DataLizer fue desarrollar `graficos.py`. Implementé la validación de las especificaciones y los gráficos del catálogo, además de gráficos especiales para los perfiles comercial y temporal. Para agrupar los datos, conecté este módulo con `agrupar()` de `analisis.py`.

También preparé la generación de código Python para los gráficos y la creación del informe HTML con tablas y figuras. Durante la integración corregí el manejo de fechas, el conteo en gráficos de barras, las etiquetas de los diagramas de caja y la salida del informe.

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

01/12/2026 · `generar_informe` acepta cada figura sola o como par (título, figura) · Permite que la página Análisis ponga nombre a cada gráfico del informe · Adrián

02/12/2026 · Documento del proyecto actualizado a la v4 (visión, formulario, presentación y correcciones de datos de la v3) · Una sola fuente para todo el equipo · Noel

02/12/2026 · Formulario y pitch presentan la visión de producto (plataforma conectada, IAM, IA propia, freemium) y separan el MVP · Coherencia entre entregables · Propuesto por Noel, revisado por el equipo

02/12/2026 · La presentación la arman y presentan Noel, Adrián y Grace; Marcos se enfoca en el código de la IA y la configuración de los modelos · Equilibrar la carga y priorizar la IA en la ruta crítica · Equipo

02/12/2026 · El dataset estudiantil sí tiene vacíos (`Teacher_Quality`, `Parental_Education_Level` y `Distance_from_Home`) · Corrige el dato de la v3; la app los reporta en «Salud de los datos» · Noel

02/12/2026 · La carpeta del repositorio es `pyzero` (no `datalizer`) · Es el nombre real del repositorio creado por el profesor · Noel

02/12/2026 · `ia.py` reintenta una vez ante errores temporales de Gemini (429, 500 y 503), luego prueba el modelo de respaldo, y limita cada llamada a 30 segundos · Un fallo pasajero o una espera larga no deben dejar la app sin IA · Marcos

03/12/2026 · Se corrigen en `graficos.py` el código generado (sangría y dibujo duplicado), la conversión de fechas en texto antes de agrupar y la validación de barras con agregación sin columna Y · Errores verificados en la revisión de integración; el código del gráfico es la propuesta de valor principal (v4 §2.4) · Noel (revisión de integración, Rol 1)

03/12/2026 · Todo cambio entra a `main` por pull request aprobado por el Rol 1; nadie aprueba su propio PR · Hubo un commit directo a `main` y un PR autoaprobado · Noel (pendiente de confirmar en el grupo)

03/12/2026 · `cargar_archivo` detecta el separador del CSV con `csv.Sniffer` (coma, punto y coma, tabulador o barra) en lugar de `sep=None` · Más predecible con archivos pequeños; si no lo detecta, usa coma · Noel

03/12/2026 · Los archivos del núcleo separan sus secciones con `# N. …` (no con `# ---------- N. … ----------` de la sección 11) · Ya estaba así en el repositorio y es consistente dentro de cada archivo; cambiarlo solo agrega ruido · Noel

03/12/2026 · Si la licencia Apache 2.0 de la copia `faresashraf1001` no se puede respaldar, el dataset de supermercado se reemplaza por uno comercial con licencia CC0 · La copia podría no ser la fuente original · Noel

TODO Grace: total libertad de cambio
