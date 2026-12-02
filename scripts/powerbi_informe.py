"""Definición del reporte nativo de Power BI y de sus medidas DAX."""

ESQUEMAS = "https://developer.microsoft.com/json-schemas/fabric"
INFORME = f"{ESQUEMAS}/item/report/definition"
GLOBAL = "Métricas globales"
PRED = "Predicciones"
SERVICIO = "Servicio (código-anexo)"
EJEMPLO = "0001506-000"
TINTA, FONDO, BLANCO = "#102D43", "#EDF3F6", "#FFFFFF"
PRIMARIO, SECUNDARIO, TERCERO = "#007C78", "#3D65A0", "#B06125"


def medidas(tabla):
    m = f"'{GLOBAL}'"
    p = f"'{PRED}'"
    error = f"{p}[Error en alumnos]"
    por_modelo = f"HASONEVALUE({p}[Modelo])"
    por_servicio = f"HASONEVALUE({p}[{SERVICIO}])"
    if tabla == GLOBAL:
        definiciones = [
            ("MAE global", f"SELECTEDVALUE({m}[MAE])", "0.00"),
            ("Servicios evaluados", f"MAX({m}[Servicios])", "#,0"),
            ("MAE de Persistencia", f'CALCULATE(MAX({m}[MAE]), {m}[Modelo] = "Persistencia")', "0.00"),
            ("WAPE de Persistencia", f'CALCULATE(MAX({m}[WAPE (%)]), {m}[Modelo] = "Persistencia") / 100', "0.00%"),
        ]
    else:
        definiciones = [
            ("Servicios del corte", f"DISTINCTCOUNT({p}[{SERVICIO}])", "#,0"),
            ("MAE (alumnos)", f"IF({por_modelo}, AVERAGEX({p}, ABS({error})))", "0.00"),
            ("Sesgo medio", f"IF({por_modelo}, AVERAGE({error}))", "+0.00;-0.00;0.00"),
            ("WAPE del corte", f"IF({por_modelo}, DIVIDE(SUMX({p}, ABS({error})), SUM({p}[Observada 2024])))", "0.00%"),
            ("Observada", f"IF({por_servicio}, SELECTEDVALUE({p}[Observada 2024]))", "0"),
            ("Estimada", f"IF({por_servicio}, SELECTEDVALUE({p}[Estimada 2024]))", "0.00"),
        ]
    return [{"name": nombre, "expression": dax, "formatString": formato} for nombre, dax, formato in definiciones]


def _literal(valor):
    return {"expr": {"Literal": {"Value": valor}}}


def _texto(valor):
    return _literal("'" + valor.replace("'", "''") + "'")


def _color(valor):
    return {"solid": {"color": _texto(valor)}}


def _propiedades(**valores):
    return [{"properties": valores}]


def _campo(tabla, nombre, tipo="Column", etiqueta=None):
    proyeccion = {
        "field": {tipo: {"Expression": {"SourceRef": {"Entity": tabla}}, "Property": nombre}},
        "queryRef": f"{tabla}.{nombre}", "nativeQueryRef": nombre,
    }
    if etiqueta:
        proyeccion["displayName"] = etiqueta
    return proyeccion


def _parrafo(texto, tamano, color, negrita=False):
    estilo = {"fontSize": f"{tamano}pt", "color": color, "fontFamily": "Segoe UI"}
    if negrita:
        estilo["fontWeight"] = "bold"
    return {"textRuns": [{"value": texto, "textStyle": estilo}]}


def _pagina(guardar, base, nombre, titulo, bajada):
    raiz = base / nombre
    guardar(raiz / "page.json", {
        "$schema": f"{INFORME}/page/2.0.0/schema.json", "name": nombre,
        "displayName": titulo, "displayOption": "FitToPage", "width": 1280, "height": 720,
        "objects": {"background": _propiedades(color=_color(FONDO), transparency=_literal("0D"))},
    })
    orden = 0

    def visual(id_visual, caja, tipo, roles=None, titulo=None, objetos=None, fondo=BLANCO, ordenar=None):
        nonlocal orden
        x, y, ancho, alto = caja
        contenedor = {"background": _propiedades(
            show=_literal("true"), color=_color(fondo), transparency=_literal("0D"),
        )}
        if titulo:
            contenedor["title"] = _propiedades(
                show=_literal("true"), text=_texto(titulo), fontSize=_literal("16D"), fontColor=_color(TINTA),
            )
        definicion = {"visualType": tipo, "drillFilterOtherVisuals": True, "visualContainerObjects": contenedor}
        if roles:
            definicion["query"] = {"queryState": {rol: {"projections": campos} for rol, campos in roles.items()}}
        if ordenar:
            definicion["query"]["sortDefinition"] = {
                "sort": [{"field": ordenar["field"], "direction": "Ascending"}], "isDefaultSort": False,
            }
        if objetos:
            definicion["objects"] = objetos
        guardar(raiz / "visuals" / id_visual / "visual.json", {
            "$schema": f"{INFORME}/visualContainer/2.3.0/schema.json", "name": id_visual,
            "position": {"x": x, "y": y, "width": ancho, "height": alto, "z": orden, "tabOrder": orden},
            "visual": definicion,
        })
        orden += 1000

    visual("Encabezado", (20, 16, 1240, 98), "textbox", fondo=TINTA, objetos={
        "general": _propiedades(paragraphs=[
            _parrafo("SIAGIE / MATRÍCULA ESCOLAR", 10, "#92D9D1", True),
            _parrafo(titulo, 26, BLANCO, True),
            _parrafo(bajada, 12, "#DDEBF2"),
        ]),
    })
    return visual


def _nota(visual, nombre, caja, titulo, *parrafos):
    visual(nombre, caja, "textbox", objetos={"general": _propiedades(paragraphs=[
        _parrafo(titulo, 15, PRIMARIO, True), *[_parrafo(texto, 12, TINTA) for texto in parrafos],
    ])})


def _segmentador(visual, nombre, caja, columna, ejemplo=None):
    objetos = {
        "data": _propiedades(mode=_texto("Dropdown")),
        "header": _propiedades(show=_literal("true"), text=_texto(columna)),
    }
    if ejemplo:
        objetos["general"] = _propiedades(filter={"filter": {
            "Version": 2, "From": [{"Name": "p", "Entity": PRED, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": columna}}],
                "Values": [[{"Literal": {"Value": f"'{ejemplo}'"}}]],
            }}}],
        }})
    visual(nombre, caja, "slicer", {"Values": [_campo(PRED, columna)]}, objetos=objetos)


def generar_informe(carpeta, nombre, resumen, ejemplo, guardar):
    guardar(carpeta / "definition.pbir", {
        "$schema": f"{ESQUEMAS}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{nombre}.SemanticModel"}},
    })
    guardar(carpeta / "StaticResources" / "RegisteredResources" / "SIAGIE.json", {
        "name": "SIAGIE", "dataColors": [PRIMARIO, SECUNDARIO, TERCERO],
        "foreground": TINTA, "background": BLANCO, "tableAccent": PRIMARIO,
    })
    base = carpeta / "definition"
    guardar(base / "version.json", {"$schema": f"{INFORME}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    guardar(base / "report.json", {
        "$schema": f"{INFORME}/report/2.0.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY25SU10", "reportVersionAtImport": "5.37", "type": "SharedResources"},
            "customTheme": {"name": "SIAGIE", "reportVersionAtImport": "5.37", "type": "RegisteredResources"},
        },
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources", "items": [
                {"name": "CY25SU10", "path": "BaseThemes/CY25SU10.json", "type": "BaseTheme"},
            ]},
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [
                {"name": "SIAGIE", "path": "SIAGIE.json", "type": "CustomTheme"},
            ]},
        ],
    })
    paginas = base / "pages"
    guardar(paginas / "pages.json", {
        "$schema": f"{INFORME}/pagesMetadata/1.0.0/schema.json", "activePageName": "Resumen",
        "pageOrder": ["Resumen", "ErroresPorNivel", "ExplorarServicios"],
    })
    _resumen(guardar, paginas, resumen)
    _niveles(guardar, paginas)
    _servicios(guardar, paginas, ejemplo)


def _resumen(guardar, paginas, resumen):
    visual = _pagina(guardar, paginas, "Resumen", "Resumen de la prueba", "Predicción de matrícula por servicio · SIAGIE 2023 → 2024")
    for i, (id_visual, medida) in enumerate([
        ("ServiciosEvaluados", "Servicios evaluados"), ("MaePersistencia", "MAE de Persistencia"),
        ("WapePersistencia", "WAPE de Persistencia"),
    ]):
        visual(id_visual, (20 + i * 419, 127, 402, 111), "cardVisual", {"Data": [_campo(GLOBAL, medida, "Measure")]},
               objetos={
                   "value": [{"properties": {"fontSize": _literal("31D"), "labelDisplayUnits": _literal("1D")},
                              "selector": {"id": "default"}}],
                   "outline": [{"properties": {"show": _literal("false")}, "selector": {"id": "default"}}],
               })

    mae = _campo(GLOBAL, "MAE global", "Measure")
    visual("MaePorModelo", (20, 252, 678, 340), "barChart", {
        "Category": [_campo(GLOBAL, "Modelo")], "Y": [mae],
    }, "Error absoluto medio por modelo (alumnos)",
           objetos={"labels": _propiedades(show=_literal("true")), "categoryAxis": _propiedades(showAxisTitle=_literal("false"))},
           ordenar=mae)
    visual("MetricasGlobales", (712, 252, 548, 204), "tableEx", {
        "Values": [_campo(GLOBAL, clave) for clave in ("Modelo", "Servicios", "MAE", "RMSE", "R²", "WAPE (%)")],
    }, "Resultados sobre el mismo conjunto de prueba")
    elegido = resumen["elegido"]
    etiqueta = {"persistencia": "Persistencia", "ridge": "Ridge", "hgb": "HistGradientBoosting"}[elegido]
    _nota(visual, "Lectura", (712, 470, 548, 122), f"{etiqueta} se seleccionó en validación",
          "Persistencia repite la matrícula del año anterior.",
          "Un MAE más bajo indica menos error en alumnos.")
    cobertura = f"{resumen['particiones']['prueba']['cobertura_origen_pct']:.2f}".replace(".", ",")
    _nota(visual, "Protocolo", (20, 605, 1240, 100), "Cómo se evaluó",
          "Entrenamiento 2021 → 2022   ·   Validación 2022 → 2023   ·   Prueba reservada 2023 → 2024",
          f"Cobertura de la prueba: {cobertura} % de los servicios con registros en 2023, emparejados con 2024.")


def _niveles(guardar, paginas):
    visual = _pagina(guardar, paginas, "ErroresPorNivel", "Errores por nivel", "Compara el desempeño por nivel educativo y gestión · prueba 2024")
    _segmentador(visual, "FiltroGestion", (20, 126, 360, 75), "Gestión")
    _nota(visual, "Interpretacion", (394, 126, 866, 75), "Cómo leer los cortes",
          "El MAE expresa error en alumnos. Un sesgo positivo indica sobreestimación y uno negativo, subestimación.")
    visual("MaePorNivel", (20, 215, 609, 485), "clusteredBarChart", {
        "Category": [_campo(PRED, "Nivel educativo")], "Series": [_campo(PRED, "Modelo")],
        "Y": [_campo(PRED, "MAE (alumnos)", "Measure")], "Tooltips": [_campo(PRED, "Servicios del corte", "Measure")],
    }, "Error absoluto medio por nivel y modelo", objetos={"categoryAxis": _propiedades(showAxisTitle=_literal("false"))})
    visual("TablaPorNivel", (643, 215, 617, 485), "tableEx", {"Values": [
        _campo(PRED, "Nivel educativo"), _campo(PRED, "Modelo"), *[
            _campo(PRED, medida, "Measure", etiqueta) for medida, etiqueta in (
                ("Servicios del corte", "Servicios"), ("MAE (alumnos)", "MAE"),
                ("Sesgo medio", "Sesgo"), ("WAPE del corte", "WAPE"),
            )
        ],
    ]}, "Métricas y cobertura por nivel")


def _servicios(guardar, paginas, ejemplo):
    visual = _pagina(guardar, paginas, "ExplorarServicios", "Explorar servicios", "Consulta la matrícula real y las estimaciones de cada modelo · solo prueba 2024")
    _segmentador(visual, "FiltroServicio", (20, 127, 402, 76), SERVICIO, ejemplo)
    _segmentador(visual, "FiltroNivel", (439, 127, 402, 76), "Nivel educativo")
    _segmentador(visual, "FiltroModelo", (858, 127, 402, 76), "Modelo")
    visual("ComparacionServicio", (20, 217, 774, 270), "clusteredColumnChart", {
        "Category": [_campo(PRED, "Modelo")],
        "Y": [_campo(PRED, medida, "Measure") for medida in ("Observada", "Estimada")],
    }, "Matrícula observada y estimada por modelo", objetos={
        "labels": _propiedades(show=_literal("true")), "categoryAxis": _propiedades(showAxisTitle=_literal("false")),
    })
    _nota(visual, "Uso", (808, 217, 452, 270), "Cómo explorar",
          "Elige un solo código-anexo para activar el gráfico. El menú del selector permite buscar por código.",
          "La tabla muestra un registro por servicio y método. Borra la selección para recorrer los demás servicios.",
          "El error es la matrícula estimada menos la observada, en alumnos.")
    visual("DetalleServicios", (20, 501, 1240, 199), "tableEx", {"Values": [_campo(PRED, clave) for clave in (
        SERVICIO, "Modelo", "Nivel educativo", "Gestión", "Matrícula 2023", "Observada 2024", "Estimada 2024", "Error en alumnos",
    )]}, "Detalle por servicio y método")
