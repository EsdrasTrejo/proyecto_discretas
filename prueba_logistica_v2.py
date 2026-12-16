
import math

from pathlib import Path

from almacen import Almacen
from robot import Robot
from pedidos import cargar_pedidos


def main():

    base = Path(__file__).resolve().parent

    datos = base / "datos_v2"

    almacen = Almacen()

    almacen.cargar_nodos(
        datos / "nodos.csv"
    )

    almacen.cargar_conexiones(
        datos / "conexiones.csv"
    )

    robot = Robot(
        almacen=almacen,
        posicion_inicial="#v28",
        identificador="AMR-01"
    )

    pedidos = cargar_pedidos(
        datos / "pedidos_prueba_logistica.csv"
    )

    print("=" * 50)
    print("PRUEBAS LOGISTICAS - LOGIMAT 2.0")
    print("=" * 50)

    esperados = [
        "COMPLETADO",
        "COMPLETADO",
        "PEDIDO_INVALIDO",
        "PEDIDO_INVALIDO",
        "PEDIDO_INVALIDO",
        "PEDIDO_INVALIDO",
        "COMPLETADO",
        "COMPLETADO",
        "PEDIDO_INVALIDO",
        "COMPLETADO"
    ]

    assert len(pedidos) == len(esperados)

    for numero, pedido in enumerate(
            pedidos, start=1):

        origen, destino = pedido

        posicion_anterior = robot.posicion_actual

        distancia_anterior = robot.distancia_acumulada

        resultado = robot.procesar_pedido(
            numero,
            origen,
            destino
        )

        estado = resultado["estado"]

        print(
            f"Pedido {numero}: "
            f"{origen} -> {destino} | "
            f"{estado}"
        )

        assert estado == esperados[numero - 1]

        if estado == "PEDIDO_INVALIDO":

            assert robot.posicion_actual == posicion_anterior

            assert (
                robot.distancia_acumulada
                == distancia_anterior
            )

            assert resultado["tiempo"] == 0.0

            assert math.isinf(
                resultado["costo_total"]
            )

            print(
                f"  Motivo: {resultado['motivo']}"
            )

        elif estado == "COMPLETADO":

            assert robot.posicion_actual == destino

    assert robot.pedidos_completados == 5

    assert robot.pedidos_invalidos == 5

    assert robot.pedidos_fallidos == 5

    # ======================================
    # PEDIDO VALIDO PERO SIN RUTA
    # ======================================

    almacen.bloquear_nodo("#v16")

    resultado = robot.procesar_pedido(
        11,
        "#v145",
        "#v16"
    )

    assert resultado["estado"] == "SIN_RUTA"

    almacen.habilitar_nodo("#v16")

    print("\nPRUEBA DE NODO BLOQUEADO: CORRECTA")

    print("\nTODAS LAS PRUEBAS CORRECTAS")


if __name__ == "__main__":
    main()
