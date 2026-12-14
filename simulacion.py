
import math

from time import perf_counter

from PySide6.QtCore import QObject, QTimer, Signal


class ControladorSimulacion(QObject):

    # Señales hacia la interfaz
    posicion_actualizada = Signal(float, float, float)

    estado_pedido = Signal(int, str)

    ruta_calculada = Signal(object)

    pedido_finalizado = Signal(object)

    simulacion_finalizada = Signal()

    def __init__(self, robot):

        super().__init__()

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

        self.estado_pedido.emit(
            self.indice,
            "PLANIFICANDO"
        )

        resultado = self.robot.planificar_pedido(
            self.indice + 1,
            origen,
            destino
        )

        self.resultado_actual = resultado

        # Mostrar las rutas planificadas
        self.ruta_calculada.emit(resultado)

        # Pedido imposible: no mover el robot
        if resultado["estado"] == "SIN_RUTA":

            self.finalizar_pedido_actual()

            return

        # Iniciar recorrido hacia recogida
        self.preparar_tramo(1)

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

        # Si no existe pedido actual,
        # preparar el siguiente.
        if self.resultado_actual is None:

            self.preparar_pedido()

            return

        # Caso de origen y destino iguales,
        # o tramo que ya termino.
        if self.indice_arista >= len(self.ruta_actual) - 1:

            self.terminar_tramo()

            return

        # Vertices de la conexion actual
        origen = self.ruta_actual[
            self.indice_arista
        ]

        destino = self.ruta_actual[
            self.indice_arista + 1
        ]

        # Coordenadas graficas
        x1, y1 = self.almacen.obtener_posicion(
            origen
        )

        x2, y2 = self.almacen.obtener_posicion(
            destino
        )

        # Distancia de la conexion en metros
        peso = self.almacen.grafo[origen][destino]

        # Tiempo real transcurrido
        ahora = perf_counter()

        dt = ahora - self.ultimo_tiempo

        self.ultimo_tiempo = ahora

        # Limitar saltos ante retrasos de la interfaz
        dt = min(dt, 0.1)

        # Avance proporcional sobre la arista
        incremento = (
            self.velocidad * dt / peso
        )

        self.avance_arista += incremento

        t = min(self.avance_arista, 1.0)

        # Interpolacion lineal
        x = x1 + (x2 - x1) * t

        y = y1 + (y2 - y1) * t

        # Orientacion del robot
        angulo = math.degrees(
            math.atan2(
                y2 - y1,
                x2 - x1
            )
        )

        # Actualizar posicion grafica
        self.posicion_actualizada.emit(
            x, y, angulo
        )

        # Comprobar llegada al siguiente vertice
        if t >= 1.0:

            self.robot.posicion_actual = destino

            self.indice_arista += 1

            self.avance_arista = 0.0

            # Actualizar informacion logica
            self.estado_pedido.emit(
                self.indice,
                self.robot.estado
            )

            # Comprobar si termino el tramo
            if self.indice_arista >= len(self.ruta_actual) - 1:

                self.terminar_tramo()

    # ======================================
    # TRANSICIONES DE ESTADO
    # ======================================

    def terminar_tramo(self):

        if self.tramo == 1:

            # Producto recogido.
            # Comenzar recorrido de entrega.
            self.preparar_tramo(2)

        else:

            # Producto entregado.
            self.finalizar_pedido_actual()

    def finalizar_pedido_actual(self):

        resultado = self.robot.finalizar_pedido(
            self.resultado_actual
        )

        self.resultado_actual = None

        self.ruta_actual = []

        self.indice_arista = 0
        self.avance_arista = 0.0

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
