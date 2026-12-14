
import csv
import json
import math

from pathlib import Path
from datetime import datetime



class ExportadorSimulacion:

    def __init__(self, directorio):

        base = Path(directorio)

        fecha = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        self.directorio = (
            base / f"simulacion_{fecha}"
        )

        self.directorio.mkdir(
            parents=True,
            exist_ok=False
        )

    # ======================================
    # FUNCIONES AUXILIARES
    # ======================================

    @staticmethod
    def convertir_valor(valor):

        if valor is None:
            return ""

        if isinstance(valor, bool):
            return int(valor)

        if isinstance(valor, float):

            if math.isinf(valor):
                return "INF" if valor > 0 else "-INF"

            if math.isnan(valor):
                return ""

            return format(valor, ".12g")

        if isinstance(valor, (dict, list, tuple)):

            return json.dumps(
                valor,
                ensure_ascii=False,
                default=str
            )

        return valor

    @staticmethod
    def convertir_ruta(ruta):

        return " -> ".join(ruta or [])

    def escribir_csv(
            self, nombre, campos, registros):

        archivo = self.directorio / nombre

        with open(
            archivo,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            escritor = csv.DictWriter(
                file,
                fieldnames=campos,
                delimiter=";"
            )

            escritor.writeheader()

            for registro in registros:

                fila = {
                    campo: self.convertir_valor(
                        registro.get(campo)
                    )
                    for campo in campos
                }

                escritor.writerow(fila)

        return archivo

    # ======================================
    # RESUMEN GENERAL
    # ======================================

    def exportar_resumen(self, resumen):

        registros = [
            {
                "indicador": clave,
                "valor": valor
            }
            for clave, valor in resumen.items()
        ]

        return self.escribir_csv(
            "resumen_simulacion.csv",
            ["indicador", "valor"],
            registros
        )

    # ======================================
    # RESULTADOS INDIVIDUALES
    # ======================================

    def exportar_pedidos(self, historial):

        campos = [
            "pedido",
            "inicio",
            "origen",
            "destino",
            "estado",
            "ruta_recogida",
            "ruta_entrega",
            "ruta_completa",
            "costo_planificado",
            "costo_recogida",
            "costo_entrega",
            "costo_total",
            "tiempo_ms",
            "version_red",
            "version_final",
            "replanificaciones"
        ]

        registros = []

        for resultado in historial:

            fila = resultado.copy()

            for clave in (
                "ruta_recogida",
                "ruta_entrega",
                "ruta_completa"
            ):

                fila[clave] = self.convertir_ruta(
                    resultado.get(clave, [])
                )

            fila["tiempo_ms"] = (
                resultado["tiempo"] * 1000
            )

            registros.append(fila)

        return self.escribir_csv(
            "resultados_pedidos.csv",
            campos,
            registros
        )

    # ======================================
    # REPLANIFICACIONES
    # ======================================

    def exportar_replanificaciones(
            self, historial):

        registros = []

        for resultado in historial:

            for evento in resultado.get(
                "historial_replanificaciones", []
            ):

                fila = evento.copy()

                fila["pedido"] = resultado["pedido"]

                fila["tiempo_ms"] = (
                    evento["tiempo"] * 1000
                )

                fila["ruta_recogida"] = (
                    self.convertir_ruta(
                        evento.get("ruta_recogida", [])
                    )
                )

                fila["ruta_entrega"] = (
                    self.convertir_ruta(
                        evento.get("ruta_entrega", [])
                    )
                )

                registros.append(fila)

        campos = [
            "pedido",
            "version_anterior",
            "version_nueva",
            "posicion",
            "tramo",
            "existe_ruta",
            "ruta_recogida",
            "ruta_entrega",
            "tiempo_ms"
        ]

        return self.escribir_csv(
            "replanificaciones.csv",
            campos,
            registros
        )

    # ======================================
    # VALIDACIONES DE PEDIDOS
    # ======================================

    def exportar_validaciones(
            self, validaciones):

        registros = []

        for validacion in validaciones:

            registros.append({
                "pedido": validacion["pedido"],

                "tramo1_correcto":
                    validacion.get(
                        "tramo1", {}
                    ).get("correcto"),

                "tramo2_correcto":
                    validacion.get(
                        "tramo2", {}
                    ).get("correcto"),

                "correcto":
                    validacion["correcto"],

                "planes_evaluados":
                    validacion.get("planes_evaluados"),

                "replanificaciones":
                    validacion.get("replanificaciones")
            })

        return self.escribir_csv(
            "validaciones.csv",
            [
                "pedido",
                "tramo1_correcto",
                "tramo2_correcto",
                "correcto",
                "planes_evaluados",
                "replanificaciones"
            ],
            registros
        )

    # ======================================
    # VALIDACIONES POR PLANIFICACION
    # ======================================

    def exportar_validaciones_planes(
            self, historial):

        registros = []

        for resultado in historial:

            for indice, plan in enumerate(
                resultado.get(
                    "validaciones_plan", []
                ),
                start=1
            ):

                fila = plan.copy()

                fila["pedido"] = resultado["pedido"]

                fila["numero_plan"] = indice

                registros.append(fila)

        campos = [
            "pedido",
            "numero_plan",
            "tramo",
            "version_red",
            "correcto"
        ]

        # Conservar las claves adicionales
        # de nuestra clase Validador
        adicionales = sorted({
            clave
            for registro in registros
            for clave in registro
            if clave not in campos
        })

        return self.escribir_csv(
            "validaciones_planes.csv",
            campos + adicionales,
            registros
        )

    # ======================================
    # CONEXIONES RECORRIDAS
    # ======================================

    def exportar_aristas_recorridas(
            self, historial):

        registros = []

        for resultado in historial:

            for indice, arista in enumerate(
                resultado.get(
                    "aristas_recorridas", []
                ),
                start=1
            ):

                fila = arista.copy()

                fila["pedido"] = resultado["pedido"]

                fila["secuencia"] = indice

                registros.append(fila)

        return self.escribir_csv(
            "aristas_recorridas.csv",
            [
                "pedido",
                "secuencia",
                "origen",
                "destino",
                "peso",
                "tramo",
                "version_red"
            ],
            registros
        )

    # ======================================
    # HISTORIAL DE RED
    # ======================================

    def exportar_historial_red(
            self, almacen):

        historial = (
            almacen.historial_actualizaciones
        )

        campos = [
            "version",
            "operacion",
            "nodo1",
            "nodo2",
            "peso"
        ]

        adicionales = sorted({
            clave
            for registro in historial
            for clave in registro
            if clave not in campos
        })

        return self.escribir_csv(
            "historial_red.csv",
            campos + adicionales,
            historial
        )

    # ======================================
    # CONFIGURACION FINAL
    # ======================================

    def exportar_configuracion_red(
            self, almacen):

        registros = []

        for arista, datos in sorted(
            almacen.conexiones.items()
        ):

            origen, destino = arista

            transitable = (
                destino in almacen.grafo.get(
                    origen, {}
                )
            )

            registros.append({
                "origen": origen,
                "destino": destino,
                "peso": datos["peso"],
                "disponible": datos["disponible"],
                "transitable": transitable
            })

        return self.escribir_csv(
            "configuracion_red_final.csv",
            [
                "origen",
                "destino",
                "peso",
                "disponible",
                "transitable"
            ],
            registros
        )

    def exportar_nodos(self, almacen):

        registros = []

        for nodo in sorted(
            almacen.vertices,
            key=lambda n: int(n[2:])
        ):

            x, y = almacen.obtener_posicion(nodo)

            registros.append({
                "nodo": nodo,
                "disponible":
                    almacen.disponibilidad[nodo],
                "x": x,
                "y": y
            })

        return self.escribir_csv(
            "nodos_finales.csv",
            ["nodo", "disponible", "x", "y"],
            registros
        )

    def exportar_entrada(self, pedidos):

        archivo = (
            self.directorio / "pedidos_entrada.csv"
        )

        with open(
            archivo,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            escritor = csv.writer(
                file,
                delimiter=";"
            )

            escritor.writerows(pedidos)

        return archivo

    # ======================================
    # EXPORTACION COMPLETA
    # ======================================

    def exportar_todo(
            self, almacen, historial,
            validaciones, resumen, pedidos):

        self.exportar_resumen(resumen)

        self.exportar_pedidos(historial)

        self.exportar_replanificaciones(historial)

        self.exportar_validaciones(validaciones)

        self.exportar_validaciones_planes(historial)

        self.exportar_aristas_recorridas(historial)

        self.exportar_historial_red(almacen)

        self.exportar_configuracion_red(almacen)

        self.exportar_nodos(almacen)

        self.exportar_entrada(pedidos)

        return self.directorio


class Exportador:

    def __init__(self, directorio):

        self.directorio = Path(directorio)

        self.directorio.mkdir(
            parents=True,
            exist_ok=True
        )

    def formatear_ruta(self, ruta):

        return " -> ".join(ruta)

    def formatear_numero(self, valor, decimales=6):

        if not math.isfinite(valor):
            return "INF"

        return round(valor, decimales)

    def exportar_pedidos(self, resultados, validaciones):

        archivo = self.directorio / "resultados_pedidos.csv"

        validaciones_por_pedido = {
            v["pedido"]: v
            for v in validaciones
        }

        encabezados = [
            "pedido",
            "inicio",
            "origen",
            "destino",
            "ruta_recogida",
            "ruta_entrega",
            "ruta_completa",
            "costo_recogida",
            "costo_entrega",
            "costo_total",
            "tiempo_ms",
            "estado",
            "validacion_tramo1",
            "validacion_tramo2",
            "validacion_general",
            "version_red"
        ]

        with open(
            archivo,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            escritor = csv.DictWriter(
                file,
                fieldnames=encabezados,
                delimiter=";"
            )

            escritor.writeheader()

            for resultado in resultados:

                numero = resultado["pedido"]

                validacion = validaciones_por_pedido.get(
                    numero
                )

                if validacion is not None:

                    validacion1 = (
                        "CORRECTO"
                        if validacion["tramo1"]["correcto"]
                        else "INCORRECTO"
                    )

                    validacion2 = (
                        "CORRECTO"
                        if validacion["tramo2"]["correcto"]
                        else "INCORRECTO"
                    )

                    validacion_general = (
                        "CORRECTO"
                        if validacion["correcto"]
                        else "INCORRECTO"
                    )

                else:

                    validacion1 = "NO_VALIDADO"
                    validacion2 = "NO_VALIDADO"
                    validacion_general = "NO_VALIDADO"

                registro = {
                    "pedido": numero,
                    "inicio": resultado["inicio"],
                    "origen": resultado["origen"],
                    "destino": resultado["destino"],

                    "ruta_recogida": self.formatear_ruta(
                        resultado["ruta_recogida"]
                    ),

                    "ruta_entrega": self.formatear_ruta(
                        resultado["ruta_entrega"]
                    ),

                    "ruta_completa": self.formatear_ruta(
                        resultado["ruta_completa"]
                    ),

                    "costo_recogida": self.formatear_numero(
                        resultado["costo_recogida"]
                    ),

                    "costo_entrega": self.formatear_numero(
                        resultado["costo_entrega"]
                    ),

                    "costo_total": self.formatear_numero(
                        resultado["costo_total"]
                    ),

                    "tiempo_ms": round(
                        resultado["tiempo"] * 1000, 6
                    ),

                    "estado": resultado["estado"],

                    "validacion_tramo1": validacion1,
                    "validacion_tramo2": validacion2,
                    "validacion_general": validacion_general,

                    "version_red": resultado.get(
                        "version_red", "NO_REGISTRADA"
                    )
                }

                escritor.writerow(registro)

        return archivo

    def exportar_resumen(self, robot, validaciones):

        archivo = self.directorio / "resumen_simulacion.csv"

        total = (
            robot.pedidos_completados
            + robot.pedidos_fallidos
        )

        total_validaciones = len(validaciones)

        correctos = sum(
            v["correcto"]
            for v in validaciones
        )

        tasa_exito = (
            robot.pedidos_completados / total * 100
            if total > 0 else ""
        )

        exactitud = (
            correctos / total_validaciones * 100
            if total_validaciones > 0 else ""
        )

        tiempo_ms = robot.tiempo_acumulado * 1000

        tiempo_promedio = (
            tiempo_ms / total
            if total > 0 else ""
        )

        distancia_promedio = (
            robot.distancia_acumulada
            / robot.pedidos_completados
            if robot.pedidos_completados > 0
            else ""
        )

        registro = {
            "robot": robot.identificador,

            "posicion_inicial": robot.posicion_inicial,
            "posicion_final": robot.posicion_actual,

            "pedidos_procesados": total,
            "pedidos_completados": robot.pedidos_completados,
            "pedidos_fallidos": robot.pedidos_fallidos,

            "distancia_total_m": round(
                robot.distancia_acumulada, 6
            ),

            "distancia_promedio_m": (
                round(distancia_promedio, 6)
                if distancia_promedio != "" else ""
            ),

            "tiempo_total_ms": round(tiempo_ms, 6),

            "tiempo_promedio_ms": (
                round(tiempo_promedio, 6)
                if tiempo_promedio != "" else ""
            ),

            "tasa_exito_pct": (
                round(tasa_exito, 2)
                if tasa_exito != "" else ""
            ),

            "pedidos_validados": total_validaciones,

            "validaciones_correctas": correctos,

            "discrepancias": (
                total_validaciones - correctos
            ),

            "exactitud_pct": (
                round(exactitud, 2)
                if exactitud != "" else ""
            )
        }

        with open(
            archivo,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            escritor = csv.DictWriter(
                file,
                fieldnames=list(registro.keys()),
                delimiter=";"
            )

            escritor.writeheader()
            escritor.writerow(registro)

        return archivo

    def exportar_actualizaciones(self, almacen):

        archivo = self.directorio / "historial_red.csv"

        encabezados = [
            "version",
            "operacion",
            "nodo1",
            "nodo2",
            "peso"
        ]

        with open(
            archivo,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            escritor = csv.DictWriter(
                file,
                fieldnames=encabezados,
                delimiter=";"
            )

            escritor.writeheader()

            for registro in almacen.historial_actualizaciones:

                escritor.writerow(registro)

        return archivo
