
import csv
import math
from pathlib import Path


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
