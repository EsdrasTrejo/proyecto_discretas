
import math

from time import perf_counter
from dijkstra import dijkstra
from validacion import Validador

from PySide6.QtCore import QObject, QTimer, Signal


class ControladorSimulacion(QObject):

    # Señales hacia la interfaz
    posicion_actualizada = Signal(float, float, float)

    estado_pedido = Signal(int, str)

    ruta_calculada = Signal(object)

    pedido_finalizado = Signal(object)

    simulacion_finalizada = Signal()
    replanificacion_realizada = Signal(object)

    espera_ruta = Signal(str)

    def __init__(self, robot):

        super().__init__()
        # Control de versiones
        self.version_planificada = -1

        # Estado de espera
        self.esperando_ruta = False

        # Recorridos realmente ejecutados
        self.recorrido_recogida = []
        self.recorrido_entrega = []

        self.distancia_recogida = 0.0
        self.distancia_entrega = 0.0

        # Registro de conexiones recorridas
        self.aristas_recorridas = []

        # Validaciones de cada planificacion
        self.validaciones_plan = []

        # Historial dinamico
        self.historial_replanificaciones = []

        self.total_replanificaciones = 0

        self.robot = robot
        self.almacen = robot.almacen

        self.pedidos = []
        self.indice = 0

        self.resultado_actual = None

        self.ruta_actual = []

        self.indice_arista = 0
        self.avance_arista = 0.0

        self.tramo = 1

        # Metros por segundo simulados
        self.velocidad = 8.0

        self.activo = False
        self.pausado = False

        self.ultimo_tiempo = 0.0

        # Temporizador de animacion
        self.temporizador = QTimer(self)

        self.temporizador.setInterval(20)

        self.temporizador.timeout.connect(
            self.actualizar_movimiento
        )

    # ======================================
    # CONTROL DE SIMULACION
    # ======================================


    def nodos_reservados(self):

        reservados = {
            self.robot.posicion_actual
        }

        if not self.activo:
            return reservados

        if self.resultado_actual is None:
            return reservados

        if self.avance_arista <= 0:
            return reservados

        if self.indice_arista < len(self.ruta_actual) - 1:

            origen = self.ruta_actual[
                self.indice_arista
            ]

            destino = self.ruta_actual[
                self.indice_arista + 1
            ]

            reservados.add(origen)
            reservados.add(destino)

        return reservados

    def en_movimiento_entre_nodos(self):

        return (
            self.resultado_actual is not None
            and 0 < self.avance_arista < 1
        )


    def validar_plan(
            self, origen, destino,
            costo, ruta, tramo):

        # Representacion independiente de la red
        # en el instante de la planificacion
        validador = Validador(self.almacen)

        validacion = validador.validar_tramo(
            origen,
            destino,
            costo,
            ruta
        )

        validacion["version_red"] = (
            self.almacen.version_red
        )

        validacion["tramo"] = tramo

        self.validaciones_plan.append(
            validacion
        )

        return validacion


    def iniciar(self, pedidos):

        if self.activo:
            return

        if not pedidos:
            raise ValueError("No existen pedidos")

        if self.robot.historial:
            raise ValueError(
                "Reinicia la simulacion antes "
                "de comenzar nuevamente"
            )

        self.pedidos = list(pedidos)
        self.total_replanificaciones = 0

        self.indice = 0

        self.activo = True
        self.pausado = False

        self.resultado_actual = None

        self.ultimo_tiempo = perf_counter()

        self.temporizador.start()

    def pausar(self):

        if not self.activo:
            return

        self.pausado = True

        self.temporizador.stop()

    def continuar(self):

        if not self.activo or not self.pausado:
            return

        self.pausado = False

        self.ultimo_tiempo = perf_counter()

        self.temporizador.start()

    def reiniciar(self):

        # Validar que el robot pueda regresar
        # a su posicion inicial.
        if self.robot.posicion_inicial not in self.almacen.grafo:

            raise ValueError(
                "La posicion inicial esta bloqueada"
            )

        self.temporizador.stop()

        self.activo = False
        self.pausado = False

        self.pedidos = []
        self.indice = 0

        self.resultado_actual = None
        self.ruta_actual = []

        self.indice_arista = 0
        self.avance_arista = 0.0

        self.tramo = 1

        self.version_planificada = -1

        self.esperando_ruta = False

        self.recorrido_recogida = []
        self.recorrido_entrega = []

        self.distancia_recogida = 0.0
        self.distancia_entrega = 0.0

        self.aristas_recorridas = []
        self.validaciones_plan = []

        self.historial_replanificaciones = []

        self.total_replanificaciones = 0

        self.robot.reiniciar()

    def cambiar_velocidad(self, velocidad):

        velocidad = float(velocidad)

        if not math.isfinite(velocidad) or velocidad <= 0:

            raise ValueError("Velocidad invalida")

        self.velocidad = velocidad

    # ======================================
    # PLANIFICACION DE PEDIDOS
    # ======================================



    def preparar_pedido(self):

        if self.indice >= len(self.pedidos):

            self.terminar_simulacion()
            return

        origen, destino = self.pedidos[self.indice]

        # Reiniciar informacion del pedido
        self.recorrido_recogida = [
            self.robot.posicion_actual
        ]

        self.recorrido_entrega = []

        self.distancia_recogida = 0.0
        self.distancia_entrega = 0.0

        self.aristas_recorridas = []
        self.validaciones_plan = []

        self.historial_replanificaciones = []

        self.esperando_ruta = False
        self.tramo = 1

        self.version_planificada = (
            self.almacen.version_red
        )

        # Planificacion mediante la clase Robot
        resultado = self.robot.planificar_pedido(
            self.indice + 1,
            origen,
            destino
        )

        self.resultado_actual = resultado

        self.estado_pedido.emit(
            self.indice,
            "PLANIFICANDO"
        )

        resultado["costo_planificado"] = (
            resultado["costo_total"]
        )

        # ======================================
        # PEDIDO LOGISTICAMENTE INVALIDO
        # ======================================

        if resultado["estado"] == "PEDIDO_INVALIDO":

            self.ruta_calculada.emit(resultado)

            self.finalizar_pedido_actual()

            return

        # ======================================
        # VALIDACION MATEMATICA
        # ======================================

        self.validar_plan(
            resultado["inicio"],
            origen,
            resultado["costo_recogida"],
            resultado["ruta_recogida"],
            1
        )

        self.validar_plan(
            origen,
            destino,
            resultado["costo_entrega"],
            resultado["ruta_entrega"],
            2
        )

        self.ruta_calculada.emit(resultado)

        # Pedido valido pero sin ruta disponible
        if resultado["estado"] == "SIN_RUTA":

            self.finalizar_pedido_actual()

            return

        # Iniciar movimiento hacia recogida
        self.preparar_tramo(1)



    def recalcular_ruta(self):

        if self.resultado_actual is None:
            return

        if self.en_movimiento_entre_nodos():
            return

        resultado = self.resultado_actual

        posicion = self.robot.posicion_actual

        origen = resultado["origen"]
        destino = resultado["destino"]

        version_anterior = self.version_planificada

        self.version_planificada = (
            self.almacen.version_red
        )

        # Medir exclusivamente el tiempo de Dijkstra
        inicio = perf_counter()

        if self.tramo == 1:

            # Todavia no ha recogido el producto
            costo1, ruta1 = dijkstra(
                self.almacen.grafo,
                posicion,
                origen
            )

            costo2, ruta2 = dijkstra(
                self.almacen.grafo,
                origen,
                destino
            )

        else:

            # El producto ya esta a bordo
            costo1 = 0.0
            ruta1 = []

            costo2, ruta2 = dijkstra(
                self.almacen.grafo,
                posicion,
                destino
            )

        tiempo = perf_counter() - inicio

        resultado["tiempo"] += tiempo

        # Validar las nuevas planificaciones
        if self.tramo == 1:

            self.validar_plan(
                posicion,
                origen,
                costo1,
                ruta1,
                1
            )

            self.validar_plan(
                origen,
                destino,
                costo2,
                ruta2,
                2
            )

            existe_ruta = (
                bool(ruta1) and bool(ruta2)
            )

        else:

            self.validar_plan(
                posicion,
                destino,
                costo2,
                ruta2,
                2
            )

            existe_ruta = bool(ruta2)

        self.total_replanificaciones += 1

        registro = {
            "pedido": resultado["pedido"],
            "version_anterior": version_anterior,
            "version_nueva": self.version_planificada,
            "posicion": posicion,
            "tramo": self.tramo,
            "ruta_recogida": ruta1.copy(),
            "ruta_entrega": ruta2.copy(),
            "tiempo": tiempo,
            "existe_ruta": existe_ruta
        }

        self.historial_replanificaciones.append(
            registro
        )

        self.indice_arista = 0
        self.avance_arista = 0.0

        # No existe ruta alternativa
        if not existe_ruta:

            self.esperando_ruta = True

            self.ruta_actual = []

            self.robot.estado = "ESPERANDO_RUTA"

            self.estado_pedido.emit(
                self.indice,
                "ESPERANDO_RUTA"
            )

            self.espera_ruta.emit(
                "Robot detenido: no existe ruta alternativa"
            )

            self.replanificacion_realizada.emit(
                registro
            )

            self.ultimo_tiempo = perf_counter()

            return

        # Existe una ruta alternativa
        self.esperando_ruta = False

        if self.tramo == 1:

            resultado["ruta_recogida"] = ruta1

            resultado["ruta_entrega"] = ruta2

        else:

            resultado["ruta_entrega"] = ruta2

        # Datos visuales de las rutas pendientes
        rutas_pendientes = {
            "estado": "PLANIFICADO",
            "ruta_recogida": ruta1,
            "ruta_entrega": ruta2
        }

        self.ruta_calculada.emit(
            rutas_pendientes
        )

        # Reiniciar el tramo desde el nodo alcanzado
        self.preparar_tramo(self.tramo)

        self.replanificacion_realizada.emit(
            registro
        )


    def arista_reservada(self):

        if not self.activo:
            return None

        if self.resultado_actual is None:
            return None

        if not self.en_movimiento_entre_nodos():
            return None

        if self.indice_arista >= len(self.ruta_actual) - 1:
            return None

        origen = self.ruta_actual[
            self.indice_arista
        ]

        destino = self.ruta_actual[
            self.indice_arista + 1
        ]

        return tuple(
            sorted((origen, destino))
        )

    def conexion_reservada(self, origen, destino):

        arista = tuple(
            sorted((origen, destino))
        )

        return arista == self.arista_reservada()



    def obtener_distancia_actual(self):

        distancia = self.robot.distancia_acumulada

        if self.resultado_actual is None:
            return distancia

        distancia += self.distancia_recogida
        distancia += self.distancia_entrega

        if (
            self.avance_arista > 0
            and self.indice_arista
            < len(self.ruta_actual) - 1
        ):

            origen = self.ruta_actual[
                self.indice_arista
            ]

            destino = self.ruta_actual[
                self.indice_arista + 1
            ]

            peso = self.almacen.grafo.get(
                origen, {}
            ).get(destino)

            if peso is not None:

                distancia += (
                    peso * min(
                        self.avance_arista,
                        1.0
                    )
                )

        return distancia



    def preparar_tramo(self, tramo):

        self.tramo = tramo

        self.indice_arista = 0
        self.avance_arista = 0.0

        if tramo == 1:

            self.ruta_actual = (
                self.resultado_actual["ruta_recogida"]
            )

            estado = "RECOGIENDO"

        else:

            self.ruta_actual = (
                self.resultado_actual["ruta_entrega"]
            )

            estado = "ENTREGANDO"

        self.robot.estado = estado

        self.estado_pedido.emit(
            self.indice,
            estado
        )

        self.ultimo_tiempo = perf_counter()

    # ======================================
    # ANIMACION
    # ======================================


    def actualizar_movimiento(self):

        if not self.activo or self.pausado:
            return

        # Preparar el siguiente pedido
        if self.resultado_actual is None:

            self.preparar_pedido()
            return

        # Detectar modificaciones de la red
        red_modificada = (
            self.almacen.version_red
            != self.version_planificada
        )

        # Replanificar exclusivamente desde
        # un vertice alcanzado
        if (
            red_modificada
            and not self.en_movimiento_entre_nodos()
        ):

            self.recalcular_ruta()
            return

        # Si no existe ruta, esperar otra
        # modificacion del grafo
        if self.esperando_ruta:
            return

        # Comprobar finalizacion del tramo
        if self.indice_arista >= len(
            self.ruta_actual
        ) - 1:

            self.terminar_tramo()
            return

        origen = self.ruta_actual[
            self.indice_arista
        ]

        destino = self.ruta_actual[
            self.indice_arista + 1
        ]

        # Comprobacion defensiva
        vecinos = self.almacen.grafo.get(
            origen, {}
        )

        if destino not in vecinos:

            # Una modificacion externa ha eliminado
            # una conexion que debia estar reservada
            if self.en_movimiento_entre_nodos():

                self.pausar()

                self.espera_ruta.emit(
                    "Error: se modifico una "
                    "conexion reservada. "
                    "Reinicia la simulacion."
                )

                return

            self.recalcular_ruta()
            return

        peso = vecinos[destino]

        # Coordenadas del plano
        x1, y1 = self.almacen.obtener_posicion(
            origen
        )

        x2, y2 = self.almacen.obtener_posicion(
            destino
        )

        # Tiempo transcurrido
        ahora = perf_counter()

        dt = ahora - self.ultimo_tiempo

        self.ultimo_tiempo = ahora

        dt = min(dt, 0.1)

        # Avance de la conexion
        self.avance_arista += (
            self.velocidad * dt / peso
        )

        t = min(self.avance_arista, 1.0)

        # Interpolacion lineal
        x = x1 + (x2 - x1) * t

        y = y1 + (y2 - y1) * t

        angulo = math.degrees(
            math.atan2(
                y2 - y1,
                x2 - x1
            )
        )

        # Animar robot
        self.posicion_actualizada.emit(
            x, y, angulo
        )

        if t >= 1.0:

            # El robot ha alcanzado otro vertice
            self.robot.posicion_actual = destino

            # Registrar movimiento ejecutado
            self.registrar_arista_recorrida(
                origen,
                destino,
                peso
            )

            self.indice_arista += 1
            self.avance_arista = 0.0

            self.estado_pedido.emit(
                self.indice,
                self.robot.estado
            )

            # Si llegamos al objetivo,
            # completar la fase correspondiente
            if self.indice_arista >= len(
                self.ruta_actual
            ) - 1:

                self.terminar_tramo()
                return

            # Si la red cambio durante el movimiento,
            # ahora estamos en una posicion segura
            if (
                self.almacen.version_red
                != self.version_planificada
            ):

                self.recalcular_ruta()


    # ======================================
    # TRANSICIONES DE ESTADO
    # ======================================

    def terminar_tramo(self):

        if self.tramo == 1:

            # El robot acaba de recoger el producto
            self.recorrido_entrega = [
                self.robot.posicion_actual
            ]

            self.preparar_tramo(2)

        else:

            self.finalizar_pedido_actual()



    def registrar_arista_recorrida(
            self, origen, destino, peso):

        registro = {
            "origen": origen,
            "destino": destino,
            "peso": peso,
            "tramo": self.tramo,
            "version_red": self.almacen.version_red
        }

        self.aristas_recorridas.append(registro)

        if self.tramo == 1:

            self.recorrido_recogida.append(
                destino
            )

            self.distancia_recogida += peso

        else:

            self.recorrido_entrega.append(
                destino
            )

            self.distancia_entrega += peso



    def finalizar_pedido_actual(self):

        resultado = self.resultado_actual

        if resultado["estado"] == "PLANIFICADO":

            # Registrar recorridos reales
            resultado["ruta_recogida"] = (
                self.recorrido_recogida.copy()
            )

            resultado["ruta_entrega"] = (
                self.recorrido_entrega.copy()
            )

            resultado["ruta_completa"] = (
                self.recorrido_recogida
                + self.recorrido_entrega[1:]
            )

            # Registrar distancias ejecutadas
            resultado["costo_recogida"] = (
                self.distancia_recogida
            )

            resultado["costo_entrega"] = (
                self.distancia_entrega
            )

            resultado["costo_total"] = (
                self.distancia_recogida
                + self.distancia_entrega
            )

        # Informacion adicional del pedido
        resultado["version_final"] = (
            self.almacen.version_red
        )

        resultado["replanificaciones"] = len(
            self.historial_replanificaciones
        )

        resultado["historial_replanificaciones"] = (
            self.historial_replanificaciones.copy()
        )

        resultado["aristas_recorridas"] = (
            self.aristas_recorridas.copy()
        )

        resultado["validaciones_plan"] = (
            self.validaciones_plan.copy()
        )

        # Finalizar utilizando la clase Robot
        resultado = self.robot.finalizar_pedido(
            resultado
        )

        self.resultado_actual = None

        self.ruta_actual = []

        self.indice_arista = 0
        self.avance_arista = 0.0

        self.esperando_ruta = False

        self.indice += 1

        self.pedido_finalizado.emit(resultado)

        self.ultimo_tiempo = perf_counter()

        if self.indice >= len(self.pedidos):

            self.terminar_simulacion()


    def terminar_simulacion(self):

        self.temporizador.stop()

        self.activo = False
        self.pausado = False

        self.robot.estado = "DISPONIBLE"

        self.simulacion_finalizada.emit()
