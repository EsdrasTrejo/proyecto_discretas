
from almacen import Almacen
from pedidos import cargar_pedidos
from robot import Robot
from pathlib import Path
from validacion import Validador
from dijkstra import dijkstra
from exportacion import Exportador



def probar_actualizaciones(almacen):

    origen = "#v28"
    destino = "#v36"

    print("\nPRUEBA DE ACTUALIZACION DINAMICA")
    print("=" * 45)

    # Ruta original
    costo1, ruta1 = dijkstra(
        almacen.grafo,
        origen,
        destino
    )

    print("\nESTADO ORIGINAL")

    print("Ruta:", " -> ".join(ruta1))
    print(f"Costo: {costo1:.2f} m")

    # Bloquear nodo
    almacen.bloquear_nodo("#v32")

    costo2, ruta2 = dijkstra(
        almacen.grafo,
        origen,
        destino
    )

    print("\nESTADO MODIFICADO")

    print("Nodo bloqueado: #v32")

    if ruta2:

        print("Nueva ruta:", " -> ".join(ruta2))
        print(f"Nuevo costo: {costo2:.2f} m")

    else:

        print("No existe una ruta alternativa")

    # Validar el resultado actualizado
    validador = Validador(almacen)

    validacion = validador.validar_tramo(
        origen,
        destino,
        costo2,
        ruta2
    )

    print(
        "Validacion NetworkX:",
        validacion["correcto"]
    )

    # Mostrar las modificaciones
    almacen.mostrar_actualizaciones()

    # Restaurar configuracion inicial
    almacen.restablecer_almacen()

    costo3, ruta3 = dijkstra(
        almacen.grafo,
        origen,
        destino
    )

    print("\nESTADO RESTAURADO")

    print("Ruta:", " -> ".join(ruta3))
    print(f"Costo: {costo3:.2f} m")

def main():

    print("================================")
    print("     SISTEMA LOGIMAT - AMR")
    print("================================")
    print("Cantidad de robots: 1")

    base = Path(__file__).resolve().parent

    # Crear el almacen
    almacen = Almacen()

    almacen.cargar_nodos(
        base / "datos_v2" / "nodos.csv"
    )

    almacen.cargar_conexiones(
        base / "datos_v2" / "conexiones.csv"
    )

    almacen.construir_grafo()
    almacen.guardar_estado_original()

    almacen.mostrar_informacion()

    # Cargar los pedidos
    pedidos = cargar_pedidos(
        base / "datos_v2" / "pedidos.csv"
    )

    print(f"\nTotal de pedidos cargados: {len(pedidos)}")

    # Crear el robot
    robot = Robot(
        identificador="AMR-01",
        almacen=almacen,
        posicion_inicial="#v28"
    )

    print("\nROBOT INICIALIZADO")
    print("-" * 45)

    print(f"Identificador: {robot.identificador}")
    print(f"Posicion inicial: {robot.posicion_actual}")
    print(f"Estado: {robot.estado}")

    # Procesar todos los pedidos
    resultados = robot.procesar_pedidos(pedidos)

    # Mostrar los resultados
    for resultado in resultados:

        print("\n" + "=" * 45)

        print(f"PEDIDO {resultado['pedido']}")

        print("=" * 45)

        print(f"Posicion anterior: {resultado['inicio']}")
        print(f"Recogida: {resultado['origen']}")
        print(f"Entrega: {resultado['destino']}")

        if resultado["estado"] == "COMPLETADO":

            print("\nTRAMO 1: HACIA RECOGIDA")

            print(" -> ".join(
                resultado["ruta_recogida"]
            ))

            print(
                f"Distancia: "
                f"{resultado['costo_recogida']:.2f} m"
            )

            print("\nTRAMO 2: HACIA ENTREGA")

            print(" -> ".join(
                resultado["ruta_entrega"]
            ))

            print(
                f"Distancia: "
                f"{resultado['costo_entrega']:.2f} m"
            )

            print("\nRUTA COMPLETA")

            print(" -> ".join(
                resultado["ruta_completa"]
            ))

            print(
                f"\nDistancia total: "
                f"{resultado['costo_total']:.2f} m"
            )

        else:

            print("No existe una ruta completa.")

            print("El robot conserva su posicion.")

        print(
            f"Tiempo de calculo: "
            f"{resultado['tiempo'] * 1000:.4f} ms"
        )

        print(f"Estado: {resultado['estado']}")

    # Mostrar resumen general
    robot.mostrar_resumen()

    # VALIDACION CON NETWORKX

    print("\nVALIDACION CON NETWORKX")
    print("=" * 45)

    validador = Validador(almacen)

    validaciones = validador.validar_pedidos(
        resultados
    )

    for validacion in validaciones:

        print(f"\nPedido {validacion['pedido']}")

        tramo1 = validacion["tramo1"]
        tramo2 = validacion["tramo2"]

        print("\nTramo 1: Hacia recogida")

        print(
            f"Dijkstra propio: "
            f"{tramo1['costo_propio']:.2f}"
        )

        print(
            f"NetworkX: "
            f"{tramo1['costo_networkx']:.2f}"
        )

        print(
            f"Diferencia: "
            f"{tramo1['diferencia']:.10f}"
        )

        print("\nTramo 2: Hacia entrega")

        print(
            f"Dijkstra propio: "
            f"{tramo2['costo_propio']:.2f}"
        )

        print(
            f"NetworkX: "
            f"{tramo2['costo_networkx']:.2f}"
        )

        print(
            f"Diferencia: "
            f"{tramo2['diferencia']:.10f}"
        )

        if validacion["correcto"]:
            print("Resultado: CORRECTO")

        else:
            print("Resultado: INCORRECTO")

    correctos = sum(
        v["correcto"]
        for v in validaciones
    )

    total = len(validaciones)

    print("\nRESUMEN DE VALIDACION")
    print("=" * 45)

    print(f"Pedidos evaluados: {total}")
    print(f"Pedidos correctos: {correctos}")
    print(f"Pedidos incorrectos: {total - correctos}")

    if total > 0:

        porcentaje = correctos / total * 100

        print(f"Coincidencia: {porcentaje:.2f}%")


    print("\nPRUEBA EXHAUSTIVA DEL ALGORITMO")
    print("=" * 45)

    prueba = validador.validar_todos_los_pares()

    print(f"Pares evaluados: {prueba['total']}")

    print(f"Resultados correctos: {prueba['correctos']}")

    print(f"Resultados incorrectos: {prueba['incorrectos']}")

    if prueba["total"] > 0:

        porcentaje = (
            prueba["correctos"]
            / prueba["total"] * 100
        )

        print(f"Exactitud: {porcentaje:.2f}%")

    if prueba["errores"]:

        print("\nPrimeros errores detectados:")

        for error in prueba["errores"][:5]:

            print(error)

    probar_actualizaciones(almacen)

    print("\nACTUALIZACIONES DESDE CSV")
    print("=" * 45)

    cambios = almacen.cargar_actualizaciones(
        base / "datos" / "actualizaciones.csv"
    )

    for cambio in cambios:

        print(
            f"Instruccion: {cambio['instruccion']} | "
            f"{cambio['operacion']} | "
            f"{cambio['estado']}"
        )

        if cambio["mensaje"]:

            print(
                f"Mensaje: {cambio['mensaje']}"
            )

    almacen.mostrar_informacion()

    almacen.mostrar_actualizaciones()


    print("\nEXPORTACION DE RESULTADOS")
    print("=" * 45)

    exportador = Exportador(
        base / "resultados"
    )

    archivo_pedidos = exportador.exportar_pedidos(
        resultados,
        validaciones
    )

    archivo_resumen = exportador.exportar_resumen(
        robot,
        validaciones
    )

    print(f"Pedidos guardados en: {archivo_pedidos}")

    print(f"Resumen guardado en: {archivo_resumen}")

    archivo_red = exportador.exportar_actualizaciones(
        almacen
    )

    print(f"Historial guardado en: {archivo_red}")

if __name__ == "__main__":
    main()
