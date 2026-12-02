"""Genera el proyecto local de Power BI para la prueba histórica de matrícula."""

import argparse
import json

import pandas as pd

from scripts.powerbi_informe import EJEMPLO, ESQUEMAS, generar_informe, medidas
from src.ml.artefactos import (
    MANIFIESTO, METRICAS, MODELOS, ROOT, directorio_ejecucion, leer_json, sha256_archivo,
)


NOMBRE = "SIAGIE Python"
SALIDA = ROOT / "entrega" / "powerbi" / "v2"
METRICAS_COLUMNAS = {
    "modelo": ("Modelo", "string"), "n": ("Servicios", "int64"),
    "mae": ("MAE", "double"), "rmse": ("RMSE", "double"),
    "r2": ("R²", "double"), "wape": ("WAPE (%)", "double"),
}
DETALLE_COLUMNAS = {
    "servicio": ("Servicio (código-anexo)", "string"), "modelo": ("Modelo", "string"),
    "nivel_t": ("Nivel SIAGIE", "string"), "gestion_t": ("Gestión", "string"),
    "matricula_t": ("Matrícula 2023", "int64"), "real": ("Observada 2024", "int64"),
    "predicho": ("Estimada 2024", "double"), "error": ("Error en alumnos", "double"),
}
TABLAS = {"Métricas globales": METRICAS_COLUMNAS, "Predicciones": DETALLE_COLUMNAS}


def _ejecucion():
    carpeta = directorio_ejecucion(leer_json(MANIFIESTO))
    resumen = leer_json(carpeta / "resumen.json")
    prueba = resumen["particiones"]["prueba"]
    if (prueba["anio_t"], prueba["anio_t1"]) != (2023, 2024):
        raise ValueError("El reporte requiere la prueba histórica 2023 → 2024.")
    return carpeta, resumen


def cargar_tabla(tabla):
    """Entrada del conector Python de Power BI. Devuelve un DataFrame verificable."""
    columnas = TABLAS[tabla]
    carpeta, resumen = _ejecucion()
    nombre = "metricas_prueba.csv" if tabla == "Métricas globales" else "predicciones.parquet"
    ruta = carpeta / nombre
    if sha256_archivo(ruta) != resumen["artefactos_sha256"][nombre]:
        raise ValueError(f"La huella de {nombre} difiere de la ejecución registrada.")

    if tabla == "Métricas globales":
        datos = pd.read_csv(ruta, usecols=["modelo", *METRICAS])
    else:
        datos = pd.read_parquet(ruta, columns=["cod_mod", "anexo", *list(columnas)[1:]])
        datos["servicio"] = datos.cod_mod + "-" + datos.anexo

    cantidades = datos.modelo.value_counts().to_dict()
    esperado = 1 if tabla == "Métricas globales" else resumen["particiones"]["prueba"]["pares"]
    if cantidades != dict.fromkeys(MODELOS, esperado):
        raise ValueError(f"Cobertura inesperada en {tabla}.")
    datos["modelo"] = datos.modelo.map(MODELOS)
    return datos[list(columnas)].rename(columns={clave: valor[0] for clave, valor in columnas.items()})


def _guardar(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _m_texto(texto):
    contenido = texto.replace("#(", "#(#)(").replace('"', '""').replace("\n", "#(lf)")
    return f'"{contenido}"'


def _consulta_python(tabla):
    # ascii() mantiene las rutas y etiquetas portables entre las codificaciones del host Python.
    codigo = "\n".join([
        "import sys",
        f"sys.path.insert(0, {ascii(str(ROOT))})",
        "from scripts.preparar_powerbi import cargar_tabla",
        f"resultado = cargar_tabla({ascii(tabla)})",
    ])
    return [
        "let",
        f"    Python = Python.Execute({_m_texto(codigo)}),",
        '    Resultado = Python{[Name="resultado"]}[Value],',
    ]


def _modelo(carpeta):
    tipos_m = {"string": "type text", "int64": "Int64.Type", "double": "type number"}
    formatos = {
        "int64": "#,0", "double": "#,0.00", "R²": "0.0000",
    }
    tablas = []
    for tabla, campos in TABLAS.items():
        columnas = []
        tipos = []
        for nombre, tipo in campos.values():
            columna = {"name": nombre, "sourceColumn": nombre, "dataType": tipo, "summarizeBy": "none"}
            if tipo in formatos:
                columna["formatString"] = formatos.get(nombre, formatos[tipo])
            columnas.append(columna)
            tipos.append("{" + _m_texto(nombre) + ", " + tipos_m[tipo] + "}")
        expresion = [
            *_consulta_python(tabla),
            "    Tipos = Table.TransformColumnTypes(Resultado, {" + ", ".join(tipos) + "})",
            "in",
            "    Tipos",
        ]
        tablas.append({
            "name": tabla, "columns": columnas, "partitions": [{
                "name": tabla, "mode": "import", "source": {"type": "m", "expression": expresion},
            }],
        })
    for tabla in tablas:
        tabla["measures"] = medidas(tabla["name"])
    nivel = "'Predicciones'[Nivel SIAGIE]"
    tablas[1]["columns"].append({
        "type": "calculated", "name": "Nivel educativo", "dataType": "string", "summarizeBy": "none",
        "expression": (
            f'SWITCH({nivel}, "A1", "Inicial · Cuna", "A2", "Inicial · Jardín", '
            '"A3", "Inicial · Cuna-Jardín", "A5", "Inicial no escolarizado", '
            f'"B0", "Primaria", "F0", "Secundaria", {nivel})'
        ),
    })
    _guardar(carpeta / "definition.pbism", {
        "$schema": f"{ESQUEMAS}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {"qnaEnabled": False},
    })
    _guardar(carpeta / "model.bim", {
        "name": NOMBRE, "compatibilityLevel": 1567, "model": {
            "culture": "es-PE", "sourceQueryCulture": "es-PE", "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "annotations": [{"name": "PBI_QueryOrder", "value": json.dumps(list(TABLAS), ensure_ascii=False)}],
            "tables": tablas,
        },
    })


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    _, resumen = _ejecucion()
    ejemplo = None
    for tabla in TABLAS:
        datos = cargar_tabla(tabla)
        print(f"{tabla}: {len(datos):,} filas verificadas".replace(",", " "))
        if tabla == "Predicciones" and datos["Servicio (código-anexo)"].eq(EJEMPLO).any():
            ejemplo = EJEMPLO
    _modelo(SALIDA / f"{NOMBRE}.SemanticModel")
    generar_informe(SALIDA / f"{NOMBRE}.Report", NOMBRE, resumen, ejemplo, _guardar)
    ruta = SALIDA / f"{NOMBRE}.pbip"
    _guardar(ruta, {
        "$schema": f"{ESQUEMAS}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NOMBRE}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })
    print(ruta)


if __name__ == "__main__":
    main()
