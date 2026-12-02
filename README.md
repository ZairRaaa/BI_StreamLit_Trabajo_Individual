<div align="center">

# SIAGIE Intelligence

**Inteligencia de Negocios para analizar la matrícula escolar del Perú · 2021–2024**

![Python 3.12](https://img.shields.io/badge/Python-3.12-306998?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Python%20en%20Power%20Query-F2C811?logo=powerbi&logoColor=172B3A)
![Datos MINEDU](https://img.shields.io/badge/Datos-MINEDU%20%7C%20SIAGIE-087B68)

[Instalación](#instalación) · [Resultados](#resultados-de-la-prueba-2024) · [Power BI](#power-bi-desktop) · [Arquitectura](#arquitectura)

</div>

![Resumen ejecutivo de SIAGIE Intelligence en Streamlit](evidence/capturas/01_resumen_ejecutivo.png)

Proyecto individual del curso de Inteligencia de Negocios de la **Universidad Nacional del Centro del Perú (UNCP)**. Explora los datos abiertos del SIAGIE, consulta la trayectoria de servicios educativos y evalúa cuánto se aproxima cada método a la matrícula observada al año siguiente.

## Qué puedes explorar

| En Streamlit | En Power BI Desktop |
| --- | --- |
| Matrícula y trayectoria 2021–2024, tasas de aprobación, retiro y atraso, filtros por periodo, nivel y gestión. | Resumen de la prueba 2024 con indicadores, protocolo temporal y comparación de los tres métodos. |
| Búsqueda de servicios por nombre, código o anexo, historial y descarga de resultados filtrados. | Comparación de errores por nivel y gestión, con MAE, sesgo medio y WAPE. |
| Evaluación predictiva con detalle por servicio y distribución de errores. | Matrícula observada y estimada por servicio y modelo. Power Query carga los resultados con `Python.Execute`. |

| Evaluación en Streamlit | Resumen en Power BI |
| --- | --- |
| [![Evaluación global de matrícula en Streamlit](evidence/capturas/05_ml_evaluacion_global.jpg)](evidence/capturas/05_ml_evaluacion_global.jpg) | [![Resumen de la prueba en Power BI](evidence/capturas/11_power_bi_resumen.png)](evidence/capturas/11_power_bi_resumen.png) |

## Instalación

Usa **Windows, PowerShell, Git y Python 3.12 de 64 bits**. La configuración inicial usa los CSV reales y una caché local de SQLite. Una instalación con datos y caché requiere aproximadamente 1 GB, además del entorno virtual.

```powershell
git clone https://github.com/ZairRaaa/BI_StreamLit_Trabajo_Individual.git
cd BI_StreamLit_Trabajo_Individual
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -X utf8 -m scripts.descargar_fuentes
& .\.venv\Scripts\python.exe -m streamlit run app.py
```

Abre [Streamlit en tu navegador](http://127.0.0.1:8501). La primera consulta construye la caché a partir de los CSV y después la reutiliza. La página **ML · Predicciones** muestra la evaluación una vez ejecutado el entrenamiento.

<details>
<summary>Origen de datos y opciones de descarga</summary>

MINEDU publica cuatro CSV bajo la licencia **Open Data Commons Attribution**. El descargador comprueba el tamaño y la huella SHA-256 de cada archivo y guarda los originales en `contexto/`. Los cuatro archivos ocupan alrededor de 241 MB descomprimidos. [Datos abiertos del SIAGIE](https://www.datosabiertos.gob.pe/dataset/matriculaci%C3%B3n-y-trayectoria-estudiantil-2021-2024) · [Paquete verificado de datos](https://github.com/ZairRaaa/siagie-intelligence/releases/tag/v1.0.0) · [Licencia de los datos](https://opendatacommons.org/licenses/by/1-0/)

```powershell
& .\.venv\Scripts\python.exe -X utf8 -m scripts.descargar_fuentes --portal
& .\.venv\Scripts\python.exe -X utf8 -m scripts.verificar_origen --origen csv
```

También puedes usar una copia del paquete con `-m scripts.descargar_fuentes --zip <ruta-del-zip>`.

</details>

## Machine Learning

Cada observación representa un servicio educativo identificado por código modular y anexo. El entrenamiento inicial usa 2021 → 2022, la selección usa 2022 → 2023 y la prueba reservada usa **2023 → 2024**. Se reproduce a partir de los CSV verificados y de la referencia conciliada con SQL Server.

```powershell
& .\.venv\Scripts\python.exe -X utf8 -m scripts.preparar_panel_ml --solo-csv
& .\.venv\Scripts\python.exe -X utf8 -m scripts.entrenar_matricula
& .\.venv\Scripts\python.exe -X utf8 -m scripts.verificar_ejecucion_ml
```

### Resultados de la prueba 2024

Los tres métodos se evaluaron sobre los mismos **103 856 servicios**, con una cobertura del **98,25 %** de los servicios observados en 2023.

| Método | MAE en alumnos ↓ | RMSE en alumnos ↓ | WAPE ↓ |
| --- | ---: | ---: | ---: |
| **Persistencia** | **6,95** | **13,95** | **8,89 %** |
| Ridge | 7,44 | 14,17 | 9,52 % |
| HistGradientBoosting | 8,33 | 26,18 | 10,65 % |

La línea base de persistencia repite la matrícula del año anterior. Logró el menor MAE global y en cinco de los seis niveles. En **Inicial no escolarizado**, HistGradientBoosting obtuvo un MAE de **1,92** frente a **1,99** de Persistencia, sobre 16 630 servicios por método. Los resultados describen el desempeño en la prueba histórica. [Métricas globales verificadas](results/referencia_ml/metricas_prueba.csv) · [Métricas por segmento](results/referencia_ml/metricas_segmentos.csv)

## Power BI Desktop

Tras reproducir la evaluación, genera el proyecto editable en tu equipo:

```powershell
& .\.venv\Scripts\python.exe -X utf8 -m scripts.preparar_powerbi
```

Abre `entrega/powerbi/v2/SIAGIE Python.pbip` con **Power BI Desktop**, selecciona Python 3.12 con las dependencias del proyecto en **Creación de scripts de Python** y pulsa **Actualizar**. Power Query declara `Python.Execute` para las consultas de métricas y predicciones. Una vez cargado, puedes guardar el reporte como PBIX. [Guía de Power BI](docs/POWER_BI.md)

| Errores por nivel | Exploración de un servicio |
| --- | --- |
| [![MAE por nivel educativo y gestión](evidence/capturas/12_power_bi_errores_nivel.png)](evidence/capturas/12_power_bi_errores_nivel.png) | [![Matrícula observada y estimada para un servicio](evidence/capturas/13_power_bi_servicio.png)](evidence/capturas/13_power_bi_servicio.png) |

**Caso de demostración.** Busca `0001506-000` en Power BI o en **ML · Predicciones** de Streamlit. El servicio registró 5 alumnos en 2023 y 6 en 2024. Persistencia estimó 5, con un error firmado de −1 alumno.

## Arquitectura

```mermaid
flowchart LR
    A[CSV SIAGIE de MINEDU] -->|Verificación SHA-256| B[Caché analítica SQLite]
    B --> C[Dashboard Streamlit y Plotly]
    D[DW_SIAGIE · SQL Server] -->|Consultas de lectura| C
    B --> E[Panel por servicio y evaluación en Python]
    E --> F[Métricas CSV y predicciones Parquet]
    F --> C
    F -->|Python.Execute| G[Reporte Power BI]
```

El DW conserva el trabajo dimensional anterior basado en HEFESTO. En el dashboard, la matrícula equivale al total de estudiantes registrado. Las tasas se calculan dividiendo las sumas de los conteos por la matrícula de la selección.

<details>
<summary>SQL Server y asistente GPT opcionales</summary>

- **SQL Server.** Copia `.env.example` a `.env`, configura la instancia y selecciona **DW_SIAGIE · SQL Server** en Streamlit. Usa el controlador ODBC y una cuenta con permisos de lectura. La configuración predeterminada cifra la conexión y valida el certificado. Puedes comprobar el acceso con `-m scripts.verificar_origen --origen sql`.
- **Asistente GPT.** Configura `OPENAI_API_KEY` en `.env` si quieres generar interpretaciones de agregados. La API requiere saldo para responder. Conserva la clave en tu configuración local.

</details>

## Verificar el proyecto

```powershell
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m pytest -q
```

Las pruebas cubren indicadores, filtros y exportaciones, particiones temporales, evaluación de modelos y salidas del asistente. [Trayectoria y disponibilidad de datos](evidence/capturas/02_trayectoria_y_disponibilidad.jpg) · [Detalle y residuos en Streamlit](evidence/capturas/06_ml_predicciones_y_residuos.jpg)
