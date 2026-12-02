# Power BI Desktop con Python

El reporte reutiliza las métricas y predicciones de la evaluación histórica 2023 → 2024 que también muestra Streamlit. Power Query ejecuta el módulo Python del proyecto y valida las huellas SHA-256 antes de importar los resultados.

## Generar y abrir el reporte

1. Instala el proyecto y reproduce la [evaluación histórica](../README.md#machine-learning).
2. Desde la raíz del repositorio, ejecuta:

   ```powershell
   & .\.venv\Scripts\python.exe -X utf8 -m scripts.preparar_powerbi
   ```

3. Abre `entrega/powerbi/v2/SIAGIE Python.pbip` en Power BI Desktop. Mantén junto a él las carpetas `SIAGIE Python.Report` y `SIAGIE Python.SemanticModel` generadas por el comando.
4. En **Archivo → Opciones y configuración → Opciones → Creación de scripts de Python**, selecciona un Python 3.12 con `pandas`, `pyarrow` y `matplotlib`. Si usas el entorno virtual, elige **Otros** y selecciona la carpeta `.venv\Scripts` que contiene `python.exe`.
5. En **Inicio**, pulsa **Actualizar**. Si Power BI pide aprobar la ejecución, revisa ambas consultas y confirma **Ejecutar**. Verás 3 filas de métricas globales y 311 568 filas de predicción, una por servicio y método.
6. Guarda el proyecto. Para una copia con datos importados, usa **Archivo → Guardar como → Archivo de Power BI (.pbix)**. Al trasladar el repositorio a otra carpeta o máquina, vuelve a generar el PBIP para configurar el origen con su ruta local. Conserva una copia de tus personalizaciones antes de regenerar.

## Explorar las páginas

- **Resumen de la prueba.** Compara MAE, RMSE, R² y WAPE sobre el mismo conjunto de 103 856 servicios por método. Los indicadores globales corresponden a la prueba completa.
- **Errores por nivel.** Filtra por gestión para recalcular las medidas DAX. El MAE promedia el error absoluto en alumnos. El sesgo promedia el error firmado. El WAPE divide la suma de errores absolutos por la suma de matrícula observada del corte.
- **Explorar servicios.** Selecciona un código-anexo para activar el gráfico comparativo. El caso `0001506-000` registró 6 alumnos en 2024. Persistencia estimó 5,00, HistGradientBoosting 5,20 y Ridge 4,76. El error se calcula como la estimación menos la matrícula observada.

[Resumen](../evidence/capturas/11_power_bi_resumen.png) · [Errores por nivel](../evidence/capturas/12_power_bi_errores_nivel.png) · [Detalle por servicio](../evidence/capturas/13_power_bi_servicio.png)

## Ver el origen Python

Abre **Inicio → Transformar datos → Métricas globales → paso Python** y pulsa el engranaje del paso. La consulta muestra `Python.Execute` y la llamada a `scripts.preparar_powerbi.cargar_tabla`. La consulta **Predicciones** usa el mismo conector para leer el Parquet verificado. [Código del generador](../scripts/preparar_powerbi.py) · [Documentación del conector](https://learn.microsoft.com/es-es/power-bi/connect-data/desktop-python-scripts)
