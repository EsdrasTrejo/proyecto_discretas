
import math
from statistics import mean, median


class AnalizadorEstadistico:

    @staticmethod
    def calcular(historial, validaciones, total_pedidos):

        procesados = len(historial)

        completados = [
            r for r in historial
            if r["estado"] == "COMPLETADO"
        ]

        fallidos = [
            r for r in historial
            if r["estado"] in (
                "SIN_RUTA",
                "PEDIDO_INVALIDO"
            )
        ]

        cantidad_completados = len(completados)
        cantidad_fallidos = len(fallidos)

        # Tasa de exito operativo
        tasa_exito = (
            cantidad_completados / procesados * 100
            if procesados else None
        )

        # Exactitud de los resultados
        evaluados = len(validaciones)

        correctos = sum(
            bool(v["correcto"])
            for v in validaciones
        )

        exactitud = (
            correctos / evaluados * 100
            if evaluados else None
        )

        # Distancia ejecutada
        distancia_total = sum(
            r["costo_total"]
            for r in completados
        )

        distancia_promedio = (
            distancia_total / cantidad_completados
            if cantidad_completados else 0.0
        )

        # Comparar solo pedidos completados
        # con planificacion inicial finita
        comparables = [
            r for r in completados
            if math.isfinite(
                r.get("costo_planificado",
                      r["costo_total"])
            )
        ]

        distancia_planificada = sum(
            r.get("costo_planificado",
                  r["costo_total"])
            for r in comparables
        )

        distancia_comparable = sum(
            r["costo_total"]
            for r in comparables
        )

        diferencia_distancia = (
            distancia_comparable
            - distancia_planificada
        )

        variacion = (
            diferencia_distancia
            / distancia_planificada * 100
            if distancia_planificada > 0
            else None
        )

        # Tiempos en milisegundos
        tiempos = [
            r["tiempo"] * 1000
            for r in historial
        ]

        tiempo_total = sum(tiempos)

        tiempo_promedio = (
            mean(tiempos) if tiempos else 0.0
        )

        tiempo_mediano = (
            median(tiempos) if tiempos else 0.0
        )

        tiempo_minimo = (
            min(tiempos) if tiempos else 0.0
        )

        tiempo_maximo = (
            max(tiempos) if tiempos else 0.0
        )

        # Replanificaciones
        replanificaciones = sum(
            r.get("replanificaciones", 0)
            for r in historial
        )

        pedidos_replanificados = sum(
            r.get("replanificaciones", 0) > 0
            for r in historial
        )

        # Validacion individual de planes
        planes = [
            plan
            for resultado in historial
            for plan in resultado.get(
                "validaciones_plan", []
            )
        ]

        planes_correctos = sum(
            bool(plan["correcto"])
            for plan in planes
        )

        exactitud_planes = (
            planes_correctos / len(planes) * 100
            if planes else None
        )

        return {
            "total_pedidos": total_pedidos,
            "procesados": procesados,
            "completados": cantidad_completados,
            "fallidos": cantidad_fallidos,
            "sin_finalizar": total_pedidos - procesados,

            "tasa_exito": tasa_exito,

            "evaluados": evaluados,
            "correctos": correctos,
            "incorrectos": evaluados - correctos,
            "exactitud": exactitud,

            "distancia_total": distancia_total,
            "distancia_promedio": distancia_promedio,
            "distancia_planificada": distancia_planificada,
            "diferencia_distancia": diferencia_distancia,
            "variacion_distancia": variacion,

            "tiempo_total_ms": tiempo_total,
            "tiempo_promedio_ms": tiempo_promedio,
            "tiempo_mediano_ms": tiempo_mediano,
            "tiempo_minimo_ms": tiempo_minimo,
            "tiempo_maximo_ms": tiempo_maximo,

            "replanificaciones": replanificaciones,
            "pedidos_replanificados": pedidos_replanificados,

            "planes_evaluados": len(planes),
            "planes_correctos": planes_correctos,
            "exactitud_planes": exactitud_planes
        }
