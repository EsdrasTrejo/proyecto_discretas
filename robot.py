
from dijkstra import dijkstra
from time import perf_counter
import math


class Robot:

    def __init__(self, identificador, almacen,
                 posicion_inicial="#v28"):

        if posicion_inicial not in almacen.grafo:
            raise ValueError(
                "La posicion inicial no es transitable"
            )

        self.identificador = identificador
        self.almacen = almacen

        self.posicion_inicial = posicion_inicial
        self.posicion_actual = posicion_inicial

        self.estado = "DISPONIBLE"

        self.distancia_acumulada = 0.0
        self.tiempo_acumulado = 0.0

        self.pedidos_completados = 0
        self.pedidos_fallidos = 0

        self.historial = []

    def procesar_pedido(self, numero, origen, destino):

        posicion_anterior = self.posicion_actual

        self.estado = "PLANIFICANDO"

        inicio = perf_counter()

        # Tramo 1: posicion actual a recogida
        costo1, ruta1 = dijkstra(
            self.almacen.grafo,
            posicion_anterior,
            origen
        )

        # Tramo 2: recogida a entrega
        costo2, ruta2 = dijkstra(
            self.almacen.grafo,
            origen,
            destino
        )

        fin = perf_counter()

        tiempo = fin - inicio

        self.tiempo_acumulado += tiempo

        # Comprobar si ambos tramos son posibles
        if not ruta1 or not ruta2:

            self.estado = "SIN_RUTA"

            self.pedidos_fallidos += 1

            resultado = {
                "pedido": numero,
                "inicio": posicion_anterior,
                "origen": origen,
                "destino": destino,
                "ruta_recogida": ruta1,
                "ruta_entrega": ruta2,
                "ruta_completa": [],
                "costo_recogida": costo1,
                "costo_entrega": costo2,
                "costo_total": math.inf,
                "tiempo": tiempo,
                "estado": "SIN_RUTA"
            }

            self.historial.append(resultado)

            self.estado = "DISPONIBLE"

            return resultado

        # Unir ambos tramos
        ruta_completa = ruta1 + ruta2[1:]

        costo_total = costo1 + costo2

        # Simular desplazamiento a recogida
        self.estado = "RECOGIENDO"

        for nodo in ruta1:
            self.posicion_actual = nodo

        # Simular desplazamiento a entrega
        self.estado = "ENTREGANDO"

        for nodo in ruta2[1:]:
            self.posicion_actual = nodo

        # Actualizar estadisticas
        self.distancia_acumulada += costo_total

        self.pedidos_completados += 1

        # Registrar resultado
        resultado = {
            "pedido": numero,
            "inicio": posicion_anterior,
            "origen": origen,
            "destino": destino,
            "ruta_recogida": ruta1,
            "ruta_entrega": ruta2,
            "ruta_completa": ruta_completa,
            "costo_recogida": costo1,
            "costo_entrega": costo2,
            "costo_total": costo_total,
            "tiempo": tiempo,
            "estado": "COMPLETADO"
        }

        self.historial.append(resultado)

        self.estado = "DISPONIBLE"

        return resultado

    def procesar_pedidos(self, pedidos):

        resultados = []

        for numero, pedido in enumerate(
                pedidos, start=len(self.historial) + 1):

            origen, destino = pedido

            resultado = self.procesar_pedido(
                numero,
                origen,
                destino
            )

            resultados.append(resultado)

        return resultados

    def mostrar_resumen(self):

        total = (
            self.pedidos_completados
            + self.pedidos_fallidos
        )

        print("\nRESUMEN DEL ROBOT")
        print("-" * 45)

        print(f"Identificador: {self.identificador}")
        print(f"Posicion inicial: {self.posicion_inicial}")
        print(f"Posicion final: {self.posicion_actual}")
        print(f"Estado actual: {self.estado}")

        print(f"Pedidos procesados: {total}")
        print(f"Pedidos completados: {self.pedidos_completados}")
        print(f"Pedidos fallidos: {self.pedidos_fallidos}")

        print(
            f"Distancia acumulada: "
            f"{self.distancia_acumulada:.2f} m"
        )

        print(
            f"Tiempo de calculo: "
            f"{self.tiempo_acumulado * 1000:.4f} ms"
        )

        if total > 0:

            porcentaje = (
                self.pedidos_completados
                / total * 100
            )

            print(f"Tasa de exito: {porcentaje:.2f}%")

    def reiniciar(self):

        if self.posicion_inicial not in self.almacen.grafo:
            raise ValueError(
                "La posicion inicial esta bloqueada"
            )

        self.posicion_actual = self.posicion_inicial

        self.estado = "DISPONIBLE"

        self.distancia_acumulada = 0.0
        self.tiempo_acumulado = 0.0

        self.pedidos_completados = 0
        self.pedidos_fallidos = 0

        self.historial.clear()
