<a id="readme-top"></a>

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo_datalizer_horizontal_oscuro.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/logo_datalizer_horizontal_claro.png">
  <img src="assets/logo_datalizer_horizontal_claro.png" alt="DataLizer" width="420" />
</picture>

**Asistente de preparación y análisis de datasets con perfiles de dominio e IA**  
*Proyecto de Python · Samsung Innovation Campus 2026 · Equipo Py:Zero*

<p>
  <a href="https://pyzero.streamlit.app/">
    <img src="https://img.shields.io/badge/Probar_DataLizer-Streamlit-5145CE?style=for-the-badge&logo=streamlit&logoColor=white&labelColor=1F2350" alt="Probar DataLizer en Streamlit" />
  </a>
</p>

<p>
    <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-ffffff?style=for-the-badge&logo=python&logoColor=black" alt="Python" /></a>
    <a href="https://streamlit.io/"><img src="https://img.shields.io/badge/Streamlit-ffffff?style=for-the-badge&logo=streamlit&logoColor=black" alt="Streamlit" /></a>
    <a href="https://pandas.pydata.org/"><img src="https://img.shields.io/badge/Pandas-ffffff?style=for-the-badge&logo=pandas&logoColor=black" alt="Pandas" /></a>
    <a href="https://numpy.org/"><img src="https://img.shields.io/badge/NumPy-ffffff?style=for-the-badge&logo=numpy&logoColor=black" alt="NumPy" /></a>
    <a href="https://matplotlib.org/"><img src="https://img.shields.io/badge/Matplotlib-ffffff?style=for-the-badge&logo=python&logoColor=black" alt="Matplotlib" /></a>
    <a href="https://ai.google.dev/"><img src="https://img.shields.io/badge/Google_Gemini-ffffff?style=for-the-badge&logo=googlegemini&logoColor=black" alt="Google Gemini" /></a>
    <a href="https://docs.pytest.org/"><img src="https://img.shields.io/badge/Pytest-ffffff?style=for-the-badge&logo=pytest&logoColor=black" alt="Pytest" /></a>
  </p>
  <p>
    <a href="#qué-es-datalizer">¿Qué es DataLizer?</a> •
    <a href="#planteamiento">Planteamiento</a> •
    <a href="#objetivos">Objetivos</a> •
    <a href="#stack-tecnológico">Stack tecnológico</a> •
    <a href="#instalación">Instalación</a> •
    <a href="#uso">Uso</a> •
    <a href="#resultado">Resultado</a> •
    <a href="#equipo-pyzero">Equipo</a> •
    <a href="#fuentes-de-los-datos">Fuentes</a> •
    <a href="#decisiones">Decisiones</a>
  </p>

</div>

---

## ¿Qué es DataLizer?

**DataLizer** es una plataforma intuitiva de análisis de datos pensada para quienes no tienen conocimientos avanzados en programación o estadística. 

Desde una interfaz guiada, perfila y limpia los datos de forma automática y registrada, los analiza según su dominio y explica los hallazgos en lenguaje claro. Está diseñada para resolver las necesidades de dos perfiles principales:

- **Analistas junior:** Permite pasar paso a paso de un dataset crudo a un informe con conclusiones respaldadas por métricas reales, sin escribir código. Cada gráfico incluye una pestaña con el código reproducible en `pandas` y `Matplotlib` para que el analista aprenda buenas prácticas y pueda reutilizarlo en su trabajo.
- **Pymes:** Ayuda a dueños y equipos de negocio a responder preguntas clave sobre su operación (como qué productos concentran el 80% de sus ventas, qué días venden más o cómo evoluciona el negocio) sin contratar a un especialista ni invertir en software propietario costoso.

> **Visión de producto:** Este repositorio presenta el MVP funcional de la plataforma (carga de CSV/Excel, limpieza trazable, análisis por perfiles e informe HTML). A largo plazo, DataLizer se conectará directamente con los sistemas centrales de cada empresa (contabilidad, facturación, ventas e inventario) para centralizar y diagnosticar su información en un solo lugar.

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Vista previa


<div align="center">
  <img src="assets/pantalla_inicio.png" alt="Pantalla de inicio de DataLizer" width="85%" />
  <br />
  <sub><i>Galería de datasets de prueba y carga de archivos CSV/Excel en DataLizer.</i></sub>
</div>


<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Planteamiento

Analizar datos todavía exige saber programar o dominar herramientas complejas:

- **Tiempo perdido en limpieza:** Preparar y limpiar datos ocupa cerca del **38%** del tiempo de trabajo incluso entre profesionales (Anaconda, 2022), creando una curva empinada para analistas junior.
- **Barrera de costo y madurez en pymes:** Las herramientas comerciales de inteligencia de negocios cuestan entre **USD 14 y USD 75** por usuario al mes y exigen formación técnica. En Panamá, las mipymes representan el **92%** de la estructura empresarial (Ampyme), pero según el BID el **70%** de las empresas en América Latina y el Caribe está en una etapa inicial de madurez analítica y solo el **3%** integra modelos analíticos.
- **Principio de diseño *«Python calcula; la IA propone y explica»*:** Todos los cálculos y gráficos se ejecutan de forma determinista con Python (`pandas`, `NumPy` y `Matplotlib`). La IA (Gemini) únicamente sugiere el perfil de análisis y redacta explicaciones sobre métricas ya calculadas (sin recibir nunca el dataset completo), garantizando que la aplicación funcione al 100% incluso sin conexión a IA.

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Objetivos

**Objetivo general:** Construir y desplegar una aplicación web que demuestre el motor central de la plataforma: diagnosticar, limpiar, analizar y explicar un dataset tabular de forma guiada y transparente, logrando llegar al primer hallazgo verificable en **menos de 5 minutos**.

**Objetivos específicos:**
1. **Carga y diagnóstico:** Cargar datos en CSV o Excel y generar su ficha técnica y diagnóstico de calidad.
2. **Limpieza transparente:** Limpiar con reglas seguras que quedan registradas en historial, sin modificar nunca el archivo original.
3. **Exportación:** Filtrar y descargar los datos procesados en CSV y Excel.
4. **Análisis por perfiles:** Analizar los datos con tres perfiles de dominio (**Genérico**, **Temporal** y **Comercial**) usando estadística descriptiva, IQR, correlaciones, media móvil y Pareto.
5. **Visualización e informe:** Generar gráficos fijos y a pedido (con su código Python reproducible) y exportar un informe HTML autocontenido.

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Stack tecnológico

Principales tecnologías y librerías utilizadas para construir DataLizer:

<p>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.13-5145CE?style=for-the-badge&logo=python&logoColor=white&labelColor=1F2350" alt="Python 3.13" /></a>
  <a href="https://streamlit.io/"><img src="https://img.shields.io/badge/Streamlit-1.67.0-0D9488?style=for-the-badge&logo=streamlit&logoColor=white&labelColor=1F2350" alt="Streamlit 1.67.0" /></a>
  <a href="https://pandas.pydata.org/"><img src="https://img.shields.io/badge/Pandas-3.1.1-0D9488?style=for-the-badge&logo=pandas&logoColor=white&labelColor=1F2350" alt="Pandas 3.1.1" /></a>
  <a href="https://numpy.org/"><img src="https://img.shields.io/badge/NumPy-2.5.5-0D9488?style=for-the-badge&logo=numpy&logoColor=white&labelColor=1F2350" alt="NumPy 2.5.5" /></a>
  <a href="https://matplotlib.org/"><img src="https://img.shields.io/badge/Matplotlib-3.11.2-0D9488?style=for-the-badge&logo=python&logoColor=white&labelColor=1F2350" alt="Matplotlib 3.11.2" /></a>
  <a href="https://ai.google.dev/"><img src="https://img.shields.io/badge/google--genai-3.3.0-5145CE?style=for-the-badge&logo=googlegemini&logoColor=white&labelColor=1F2350" alt="google-genai 3.3.0" /></a>
  <a href="https://docs.pytest.org/"><img src="https://img.shields.io/badge/Pytest-9.2.0-212B45?style=for-the-badge&logo=pytest&logoColor=white&labelColor=1F2350" alt="Pytest 9.2.0" /></a>
</p>

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Instalación

1. **Clonar el repositorio y entrar al directorio:**

```powershell
git clone https://github.com/profesor003-fundesteam/pyzero.git
cd pyzero
```

2. **Crear y activar el entorno virtual desde PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. **Instalar dependencias:**

```powershell
pip install -r requirements.txt
```

4. **Iniciar la aplicación:**

```powershell
streamlit run streamlit_app.py
```

5. *(Opcional)* **Activar la IA:** pega tu clave de Gemini en la barra lateral de la app (campo «Clave API de Gemini»). La clave solo vive en tu sesión; sin clave, todo el flujo funciona en modo manual.

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Uso

1. **Inicio:** Elige uno de los 4 datasets de demostración de la galería o sube tu propio archivo `.csv` o `.xlsx`.
2. **Preparación:** Revisa la ficha técnica, los tipos detectados y la auditoría de calidad (nulos, duplicados y valores atípicos). Aplica reglas de limpieza registradas y descarga tu dataset limpio.
3. **Análisis:**
   - **Resumen y métricas:** Confirma el perfil (`Genérico`, `Temporal` o `Comercial`), asigna los roles de columnas y revisa KPIs y estadística descriptiva.
   - **Gráficos y asistente visual:** Explora los gráficos automáticos del perfil o crea visualizaciones a pedido (manual o en lenguaje natural) con su código Python listo para copiar.
   - **Conclusiones e Informe:** Genera una explicación narrativa de los hallazgos y descarga el informe HTML autocontenido.

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Resultado

- **Flujo completo sin código y visual adaptable:** Aplicación web funcional en tres etapas guiadas (**Inicio → Preparación → Análisis**) con tema claro y oscuro sincronizado en toda la interfaz, llevando a una pyme o analista junior desde datos crudos hasta conclusiones respaldadas por métricas reales.
- **Aprendizaje y auditabilidad:** Cada gráfico incluye el código `pandas`/`Matplotlib` que lo reproduce a partir del CSV limpio que se descarga en Preparación, y cada limpieza queda registrada sin alterar los datos originales.
- **Hoja de ruta:** Proyectada hacia integración directa con sistemas centrales de pymes (ventas, inventario, facturación), control de acceso por roles (IAM), perfil financiero dedicado y modelo freemium.

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Equipo Py:Zero

<table align="center">
  <tr>
    <td align="center" valign="top" width="20%">
      <a href="https://github.com/NoelRevotn"><img src="https://github.com/NoelRevotn.png?size=120" width="80" alt="Noel Echeverría" /><br /><b>Noel Echeverría</b></a><br />
      <sub>Rol 1 · Datos, pruebas e integración</sub>
    </td>
    <td align="center" valign="top" width="20%">
      <a href="https://github.com/desireemichelle"><img src="https://github.com/desireemichelle.png?size=120" width="80" alt="Desiree Luzardo" /><br /><b>Desiree Luzardo</b></a><br />
      <sub>Rol 2 · Análisis estadístico y perfiles</sub>
    </td>
    <td align="center" valign="top" width="20%">
      <a href="https://github.com/adrianelv15"><img src="https://github.com/adrianelv15.png?size=120" width="80" alt="Adrián Vallarino" /><br /><b>Adrián Vallarino</b></a><br />
      <sub>Rol 3 · Visualización, código e informe</sub>
    </td>
    <td align="center" valign="top" width="20%">
      <a href="https://github.com/marcostello2909-dot"><img src="https://github.com/marcostello2909-dot.png?size=120" width="80" alt="Marcos Tello" /><br /><b>Marcos Tello</b></a><br />
      <sub>Rol 4 · IA y presentación</sub>
    </td>
    <td align="center" valign="top" width="20%">
      <a href="https://github.com/gsolis-dev"><img src="https://github.com/gsolis-dev.png?size=120" width="80" alt="Grace Solís" /><br /><b>Grace Solís</b></a><br />
      <sub>Rol 5 · Aplicación y despliegue</sub>
    </td>
  </tr>
</table>

### Aporte de cada rol

<details>
<summary><b>Rol 1 · Datos, pruebas e integración — Noel Echeverría</b></summary>
<br />

- Desarrollo de `datos.py`: carga de CSV/Excel, detección automática de tipos, fichas técnicas, galería de demos (`DEMOS`), auditoría de calidad, reglas de limpieza trazables y exportación.
- Configuración de pruebas unitarias (`pytest`) e integración de ramas en el repositorio.
</details>

<details>
<summary><b>Rol 2 · Análisis estadístico y perfiles — Desiree Luzardo</b></summary>
<br />

Mi parte en DataLizer fue desarrollar `analisis.py`, donde hice los cálculos para los tres perfiles. En el genérico resumí los datos con estadísticas, frecuencias y correlaciones y usé el método IQR para detectar valores atípicos. El temporal incluye la media móvil, los cambios porcentuales y la tendencia, y el comercial reúne el total de ventas, el ticket promedio y el análisis de Pareto para ver qué categorías concentran más ventas.

También hice la función `agrupar()` para que el módulo de gráficos pueda resumir los datos por fecha o categoría, preparé las especificaciones de gráficos de cada perfil y probé los cálculos con los CSV de la galería.

</details>

<details>
<summary><b>Rol 3 · Visualización, código e informe — Adrián Vallarino</b></summary>
<br />

Mi parte en DataLizer fue desarrollar `graficos.py`. Implementé la validación de las especificaciones y los gráficos del catálogo, además de gráficos especiales para los perfiles comercial y temporal. Para agrupar los datos, conecté este módulo con `agrupar()` de `analisis.py`.

También preparé la generación de código Python para los gráficos y la creación del informe HTML con tablas y figuras. Durante la integración corregí el manejo de fechas, el conteo en gráficos de barras, las etiquetas de los diagramas de caja y la salida del informe.

</details>

<details>
<summary><b>Rol 4 · IA y presentación — Marcos Tello</b></summary>
<br />

- Desarrollo de `ia.py`: integración con Gemini para sugerir perfiles y roles desde metadatos, traducir pedidos en lenguaje natural a gráficos e interpretar métricas calculadas.
- Estructura y diseño de la presentación del proyecto.
</details>

<details>
<summary><b>Rol 5 · Aplicación y despliegue — Grace Solís</b></summary>
<br />

- Desarrollo de la interfaz multipágina en Streamlit (`streamlit_app.py`, `pages/1_Inicio.py`, `pages/2_Preparacion.py`, `pages/3_Analisis.py`), identidad visual, gestión de estado (`st.session_state`), integración de los módulos del backend en la UI, documentación en `README.md` y despliegue en Streamlit Community Cloud.
</details>

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Fuentes de los datos

El código de este repositorio usa la licencia MIT (archivo `LICENSE`). Cada dataset conserva su propia licencia.

| Archivo | Fuente (Kaggle) | Autor | Licencia | Descargado | Cambios |
|---|---|---|---|---|---|
| `data/supermarket_sales.csv` | [faresashraf1001/supermarket-sales](https://www.kaggle.com/datasets/faresashraf1001/supermarket-sales), copia de [aungpyaeap/supermarket-sales](https://www.kaggle.com/datasets/aungpyaeap/supermarket-sales) | faresashraf1001 | Apache 2.0 (`data/LICENSE-supermarket-sales.txt`) | 26/11/2026 | Renombrado desde `SuperMarket Analysis.csv` |
| `data/clima_delhi.csv` | [sumanthvrao/daily-climate-time-series-data](https://www.kaggle.com/datasets/sumanthvrao/daily-climate-time-series-data) (archivo de entrenamiento) | sumanthvrao | CC0: Public Domain | 26/11/2026 | Renombrado desde `DailyDelhiClimateTrain.csv` |
| `data/student_performance.csv` | [lainguyn123/student-performance-factors](https://www.kaggle.com/datasets/lainguyn123/student-performance-factors) | lainguyn123 | CC0: Public Domain | 26/11/2026 | Renombrado desde `StudentPerformanceFactors.csv` |
| `data/supermarket_sales_con_errores.csv` | Generado con `data/crear_dataset_con_errores.py` a partir de `supermarket_sales.csv` | Equipo Py:Zero | Apache 2.0 (obra derivada) | — | Errores insertados a propósito |

Los datos se usan sin modificar su contenido. Los errores de origen (por ejemplo, presiones imposibles en el clima de Delhi o notas mayores a 100 en el dataset estudiantil) se conservan y la app los reporta en «Salud de los datos».

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>

---

## Decisiones

Formato: `fecha · decisión · motivo · quién decidió`

- `26/11/2026` · Separar el backend en 3 módulos puros (`datos`, `analisis`, `graficos`) más `ia` desacoplada de Streamlit · Permitir pruebas unitarias sin interfaz y garantizar que la app funcione completa sin conexión a IA · Equipo Py:Zero
- `26/11/2026` · El dataset de supermercado viene de la copia `faresashraf1001/supermarket-sales` (Apache 2.0) · No se pudo confirmar la licencia del original; la copia incluye su licencia y está documentada en `data/` y en «Fuentes de los datos» · Noel
- `01/12/2026` · La columna de monto del supermercado es `Sales` (no `Total`); sucursales Alex, Cairo y Giza · El archivo descargado usa esos nombres; se actualizan roles, pruebas y el script del dataset con errores · Noel
- `01/12/2026` · El dataset con errores se guarda en `data/supermarket_sales_con_errores.csv` (no en `data/muestras/`) · Coincide con la estructura de la sección 9 y con `DEMOS` · Noel
- `01/12/2026` · `diagnosticar` numera las filas con el índice original (desde 0); `limpiar` conserva ese índice · Así los números del reporte siguen apuntando a la fila correcta después de limpiar · Noel y el grupo
- `01/12/2026` · Una columna de texto es identificador solo si tiene más de 50 valores distintos y al menos 95 % únicos · Evita que una columna pequeña (por ejemplo 10 países) se clasifique como identificador · Noel (pendiente de confirmar en el grupo)
- `01/12/2026` · Una columna con solo horas (por ejemplo `Time`) se clasifica como texto, no como fecha · Pandas le asigna la fecha de hoy y confundiría al perfil temporal · Noel (pendiente de confirmar en el grupo)
- `01/12/2026` · Texto con 90 % o más de valores numéricos se clasifica como numérica y se convierte al limpiar · Mismo umbral que las fechas; los valores que no se convierten quedan vacíos y se registran · Noel (pendiente de confirmar en el grupo)
- `01/12/2026` · En los filtros, una lista de categorías vacía significa «sin filtro» en esa columna · Evita que el usuario quede con cero filas por quitar todas las opciones · Noel (pendiente de confirmar en el grupo)
- `01/12/2026` · En el registro de limpieza, las acciones que afectan filas completas usan `(todas)` como columna · Mantiene el formato de la sección 10 con las 4 claves · Noel
- `01/12/2026` · `generar_informe` acepta cada figura sola o como par (título, figura) · Permite que la página Análisis ponga nombre a cada gráfico del informe · Adrián
- `02/12/2026` · Formulario y pitch presentan la visión de producto (plataforma conectada, IAM, IA propia, freemium) y separan el MVP · Coherencia entre entregables · Propuesto por Noel, revisado por el equipo
- `02/12/2026` · Documento del proyecto actualizado a la v4 (visión, formulario, presentación y correcciones de datos de la v3) · Una sola fuente para todo el equipo · Noel
- `02/12/2026` · La presentación la arman y presentan Noel, Adrián y Grace; Marcos se enfoca en el código de la IA y la configuración de los modelos · Equilibrar la carga y priorizar la IA en la ruta crítica · Equipo
- `02/12/2026` · El dataset estudiantil sí tiene vacíos (`Teacher_Quality`, `Parental_Education_Level` y `Distance_from_Home`) · Corrige el dato de la v3; la app los reporta en «Salud de los datos» · Noel
- `02/12/2026` · La carpeta del repositorio es `pyzero` (no `datalizer`) · Es el nombre real del repositorio creado por el profesor · Noel
- `02/12/2026` · `ia.py` reintenta una vez ante errores temporales de Gemini (429, 500 y 503), luego prueba el modelo de respaldo, y limita cada llamada a 30 segundos · Un fallo pasajero o una espera larga no deben dejar la app sin IA · Marcos
- `03/12/2026` · Consolidar las 5 vistas planificadas de análisis en 3 pestañas funcionales (*Resumen y métricas*, *Gráficos y asistente visual*, *Conclusiones e Informe*) · Mejorar la navegación y evitar sobrecarga visual sin omitir ningún componente técnico · Grace Solís
- `03/12/2026` · Se corrigen en `graficos.py` el código generado (sangría y dibujo duplicado), la conversión de fechas en texto antes de agrupar y la validación de barras con agregación sin columna Y · Errores verificados en la revisión de integración; el código del gráfico es la propuesta de valor principal (v4 §2.4) · Noel (revisión de integración, Rol 1)
- `03/12/2026` · Todo cambio entra a `main` por pull request aprobado por el Rol 1; nadie aprueba su propio PR · Hubo un commit directo a `main` y un PR autoaprobado · Noel (pendiente de confirmar en el grupo)
- `03/12/2026` · `cargar_archivo` detecta el separador del CSV con `csv.Sniffer` (coma, punto y coma, tabulador o barra) en lugar de `sep=None` · Más predecible con archivos pequeños; si no lo detecta, usa coma · Noel
- `03/12/2026` · Si la licencia Apache 2.0 de la copia `faresashraf1001` no se puede respaldar, el dataset de supermercado se reemplaza por uno comercial con licencia CC0 · La copia podría no ser la fuente original · Noel
- `03/12/2026` · Los archivos del núcleo separan sus secciones con `# N. …` (no con `# ---------- N. … ----------` de la sección 11) · Ya estaba así en el repositorio y es consistente dentro de cada archivo; cambiarlo solo agrega ruido · Noel
- `04/12/2026` · El código generado lee el CSV limpio descargado en Preparación (`limpio_<dataset>.csv`) y el de los gráficos especiales usa solo pandas y Matplotlib · Así reproduce exactamente lo que muestra la app, con limpieza y filtros · Noel (revisión de integración, Rol 1)
- `04/12/2026` · Los filtros de Preparación se conservan al ir y volver de Análisis (una columna a la vez) · Antes se perdían al volver y Análisis usaba todas las filas sin avisar · Noel
- `04/12/2026` · El informe HTML incluye hallazgos, supuestos y siguiente paso; la interpretación se descarta si cambian el perfil, los roles o los datos · El informe no debe mezclar conclusiones de otro análisis · Noel
- `04/12/2026` · Un rol solo acepta columnas de su tipo; si no hay ninguna, el perfil no aplica · Evita métricas sin sentido (por ejemplo, una fecha como categoría) · Noel
- `04/12/2026` · La clave de Gemini se valida con `ia.verificar_clave` (consulta el modelo, sin generar texto) · La validación anterior dependía de la confianza del modelo y gastaba cuota · Noel
- `04/12/2026` · Desplegar la aplicación en Streamlit Community Cloud (`https://pyzero.streamlit.app/`) y actualizar el `README.md` con el enlace y versiones del stack · Tener la app pública disponible para la entrega y documentar el entorno final · Grace y equipo
- `04/12/2026` · Implementar tema claro y oscuro sincronizado con variables CSS y persistente entre páginas · Mejorar legibilidad y comodidad visual · Grace
- `05/12/2026` · `graficos.py` recibe el modo `claro` u `oscuro`; Análisis traduce el tema activo (`light`/`dark`) antes de graficar · Los gráficos fallaban con «El modo debe ser 'claro' u 'oscuro'» · Noel (depuración final, Rol 1)
- `05/12/2026` · El interruptor propio es el único control de tema; el selector nativo de Streamlit se oculta y se sincroniza en segundo plano · Streamlit no vuelve a ejecutar la app al cambiar el tema desde su menú, así que ambos controles se desincronizaban · Noel
- `05/12/2026` · El interruptor de tema, la clave de Gemini y el idioma guardan su valor con `key`; el contexto del dataset usa `w_contexto` · Con `value=` o `index=` Streamlit recreaba el widget y se perdía uno de cada dos cambios · Noel
- `05/12/2026` · «Reiniciar análisis» borra la sesión salvo la clave, el idioma y el tema · Conserva lo que el usuario configuró sin reescribir el estado de widgets ya dibujados · Noel
- `05/12/2026` · La pestaña usa `favicon_datalizer`, la barra lateral el logo horizontal oscuro y el README el logo horizontal claro u oscuro según el tema de GitHub · El favicon cuadrado se lee mejor a 16 px y el encabezado de la barra (`--dl-hero`) es oscuro en ambos temas · Noel
- `05/12/2026` · El título de Inicio se mantiene como «¡Hello, Bienvenida/o a DataLizer!» · Preferencia del equipo · Equipo
- `05/12/2026` · El informe HTML conserva los gráficos con el tema activo al descargarlo · Refleja lo que el usuario vio y evita volver a dibujar las figuras · Noel
- `05/12/2026` · Se reemplazan `use_container_width` por `width="stretch"` y `.dt.dayofweek` por `.dt.day_of_week` · Ambas formas están obsoletas en Streamlit 1.67 y pandas 3.1 y llenaban los registros de advertencias · Noel

<p align="right">(<a href="#readme-top">volver arriba</a>)</p>