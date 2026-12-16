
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
        self.pedidos_invalidos = 0

        self.historial = []


    def procesar_pedido(self, numero, origen, destino):

        resultado = self.planificar_pedido(
            numero,
            origen,
            destino
        )

        if resultado["estado"] == "PLANIFICADO":

            self.estado = "RECOGIENDO"

            for nodo in resultado["ruta_recogida"]:

                self.posicion_actual = nodo

            self.estado = "ENTREGANDO"

            for nodo in resultado["ruta_entrega"][1:]:

                self.posicion_actual = nodo

        return self.finalizar_pedido(resultado)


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



    def planificar_pedido(self, numero, origen, destino):

        posicion_anterior = self.posicion_actual

        self.estado = "PLANIFICANDO"

        # Estructura inicial del resultado
        resultado = {
            "pedido": numero,
            "inicio": posicion_anterior,
            "origen": origen,
            "destino": destino,

            "ruta_recogida": [],
            "ruta_entrega": [],
            "ruta_completa": [],

            "costo_recogida": math.inf,
            "costo_entrega": math.inf,
            "costo_total": math.inf,

            "tiempo": 0.0,
            "estado": "PLANIFICANDO",
            "version_red": self.almacen.version_red,

            "tipo_origen": self.almacen.tipos.get(origen),
            "tipo_destino": self.almacen.tipos.get(destino),

            "operacion": None,
            "motivo": "",
            "logisticamente_valido": False
        }

        # ======================================
        # VALIDACION LOGISTICA
        # ======================================

        try:

            self.almacen.validar_pedido(
                origen,
                destino
            )

        except ValueError as error:

            resultado["estado"] = "PEDIDO_INVALIDO"

            resultado["motivo"] = str(error)

            return resultado

        resultado["logisticamente_valido"] = True

        # Identificar la operacion
        if resultado["tipo_origen"] == "RECEPCION":

            resultado["operacion"] = "ALMACENAR"

        else:

            resultado["operacion"] = "DESPACHAR"

        # ======================================
        # PLANIFICACION MATEMATICA
        # ======================================

        inicio = perf_counter()

        costo1, ruta1 = dijkstra(
            self.almacen.grafo,
            posicion_anterior,
            origen
        )

        costo2, ruta2 = dijkstra(
            self.almacen.grafo,
            origen,
            destino
        )

        tiempo = perf_counter() - inicio

        existe_ruta = (
            bool(ruta1) and bool(ruta2)
        )

        resultado.update({
            "ruta_recogida": ruta1,
            "ruta_entrega": ruta2,

            "ruta_completa": (
                ruta1 + ruta2[1:]
                if existe_ruta else []
            ),

            "costo_recogida": costo1,
            "costo_entrega": costo2,

            "costo_total": (
                costo1 + costo2
                if existe_ruta else math.inf
            ),

            "tiempo": tiempo,

            "estado": (
                "PLANIFICADO"
                if existe_ruta else "SIN_RUTA"
            )
        })

        if not existe_ruta:

            resultado["motivo"] = (
                "No existe una ruta completa "
                "para ejecutar el pedido"
            )

        return resultado




    def finalizar_pedido(self, resultado):

        estado = resultado["estado"]

        if estado == "PLANIFICADO":

            if (
                self.posicion_actual
                != resultado["destino"]
            ):

                raise RuntimeError(
                    "El robot aun no ha llegado "
                    "al destino"
                )

            resultado["estado"] = "COMPLETADO"

            self.distancia_acumulada += (
                resultado["costo_total"]
            )

            self.pedidos_completados += 1

        elif estado == "SIN_RUTA":

            self.pedidos_fallidos += 1

        elif estado == "PEDIDO_INVALIDO":

            self.pedidos_fallidos += 1

            self.pedidos_invalidos += 1

        else:

            raise ValueError(
                "El pedido no puede finalizarse "
                "o ya fue registrado"
            )

        self.tiempo_acumulado += resultado["tiempo"]

        self.historial.append(resultado)

        self.estado = "DISPONIBLE"

        return resultado



