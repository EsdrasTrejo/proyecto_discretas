
import math

from analisis import AnalizadorEstadistico


def main():

    historial = [
        {
            "pedido": 1,
            "estado": "COMPLETADO",
            "costo_planificado": 100.0,
            "costo_total": 120.0,
            "tiempo": 0.0003,
            "replanificaciones": 1
        },
        {
            "pedido": 2,
            "estado": "COMPLETADO",
            "costo_planificado": 80.0,
            "costo_total": 80.0,
            "tiempo": 0.0002,
            "replanificaciones": 0
        },
        {
            "pedido": 3,
            "estado": "SIN_RUTA",
            "costo_total": math.inf,
            "tiempo": 0.0001,
            "replanificaciones": 0
        }
    ]

    validaciones = [
        {"correcto": True},
        {"correcto": True},
        {"correcto": True}
    ]

    resumen = AnalizadorEstadistico.calcular(
        historial,
        validaciones,
        3
    )

    for clave, valor in resumen.items():

        print(f"{clave}: {valor}")

    # Comprobaciones matematicas
    assert resumen["procesados"] == 3

    assert resumen["completados"] == 2

    assert resumen["fallidos"] == 1

    assert resumen["exactitud"] == 100

    assert resumen["distancia_total"] == 200

    assert resumen["distancia_planificada"] == 180

    assert resumen["replanificaciones"] == 1

    assert math.isclose(
        resumen["tiempo_total_ms"],
        0.6
    )

    assert math.isclose(
        resumen["tasa_exito"],
        2 / 3 * 100
    )

    assert math.isclose(
        resumen["variacion_distancia"],
        20 / 180 * 100
    )

    print("\nTODAS LAS PRUEBAS CORRECTAS")


if __name__ == "__main__":
    main()
