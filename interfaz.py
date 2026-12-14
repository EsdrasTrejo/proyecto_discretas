
import sys
import math

from pathlib import Path
from simulacion import ControladorSimulacion
from validacion import Validador

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QBrush,
    QPen,
    QPixmap,
    QPainter,
    QFont
)

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QFrame,
    QCheckBox,
    QPushButton,
    QMessageBox,
    QGraphicsEllipseItem,
    QMenu,
    QFileDialog,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QProgressBar,
    QAbstractItemView,
    QTabWidget,
    QScrollArea,
    QSizePolicy, QSlider,QGraphicsRectItem
)

from almacen import Almacen
from robot import Robot
from pedidos import cargar_pedidos


# ==========================================
# VISTA GRAFICA DEL ALMACEN
# ==========================================

class VerticeGrafico(QGraphicsEllipseItem):

    def __init__(self, nodo, x, y, radio, ventana):

        super().__init__(
            -radio,
            -radio,
            radio * 2,
            radio * 2
        )

        self.nodo = nodo
        self.ventana = ventana

        self.setPos(x, y)

        self.setZValue(2)

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setAcceptedMouseButtons(
            Qt.MouseButton.RightButton
        )

    def contextMenuEvent(self, event):

        self.ventana.mostrar_menu_vertice(
            self.nodo,
            event.screenPos()
        )

        event.accept()

class VistaAlmacen(QGraphicsView):

    def __init__(self, escena):
        super().__init__(escena)

        self.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        self.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )

        self.setDragMode(
            QGraphicsView.DragMode.ScrollHandDrag
        )

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )

        self.setBackgroundBrush(
            QBrush(QColor("#e2e8f0"))
        )

    def ajustar_plano(self):

        self.fitInView(
            self.scene().sceneRect(),
            Qt.AspectRatioMode.KeepAspectRatio
        )

    def resizeEvent(self, event):

        super().resizeEvent(event)

        self.ajustar_plano()

    def wheelEvent(self, event):

        if event.angleDelta().y() > 0:
            factor = 1.15
        else:
            factor = 1 / 1.15

        self.scale(factor, factor)

        event.accept()


# ==========================================
# VENTANA PRINCIPAL
# ==========================================

class VentanaPrincipal(QMainWindow):

    def __init__(self, almacen, robot,
                 pedidos, ruta_plano):

        super().__init__()

        self.almacen = almacen
        self.robot = robot
        self.pedidos = pedidos
        self.ruta_plano = ruta_plano
        # Gestion de pedidos
        self.archivo_pedidos = (
            Path(__file__).resolve().parent
            / "datos"
            / "pedidos.csv"
        )

        self.indice_pedido_actual = 0

        self.estados_pedidos = [
            "PENDIENTE"
            for _ in self.pedidos
        ]

        self.simulacion_activa = False

        self.validaciones = []

        # Elementos graficos
        self.items_nodos = {}
        self.items_etiquetas = {}
        self.items_conexiones = []

        self.item_robot = None

        self.setWindowTitle(
            "LogiMat - Simulador AMR"
        )

        self.resize(1450, 900)
        self.setMinimumSize(950, 650)
        # Controlador de simulacion
        self.controlador = ControladorSimulacion(
            self.robot
        )

        # Elementos graficos de las rutas
        self.items_ruta = []

        # Validador de resultados
        self.validador = Validador(
            self.almacen
        )

        self.crear_interfaz()

        self.cargar_plano()

        self.dibujar_conexiones()
        self.dibujar_vertices()
        self.dibujar_robot()

        self.llenar_tabla_pedidos()

        self.actualizar_informacion()

        self.aplicar_estilos()
        self.conectar_simulacion()

        self.actualizar_botones_simulacion()

        self.statusBar().showMessage(
            "Sistema preparado"
        )

    # ======================================
    # ORGANIZACION DE LA INTERFAZ
    # ======================================


    def crear_interfaz(self):

        contenedor = QWidget()

        self.setCentralWidget(contenedor)

        layout_principal = QVBoxLayout(contenedor)

        layout_principal.setContentsMargins(
            12, 10, 12, 10
        )

        layout_principal.setSpacing(10)

        # Encabezado permanente
        titulo = QLabel("LOGIMAT")
        titulo.setObjectName("titulo")

        subtitulo = QLabel(
            "Sistema de navegacion autonoma AMR"
        )

        layout_principal.addWidget(titulo)
        layout_principal.addWidget(subtitulo)

        # Sistema de pestañas
        self.pestanas = QTabWidget()

        self.pestanas.setDocumentMode(True)

        self.pestanas.setMovable(False)

        layout_principal.addWidget(
            self.pestanas,
            stretch=1
        )

        # Crear paginas
        self.pagina_almacen = (
            self.crear_pagina_almacen()
        )

        self.pagina_pedidos = (
            self.crear_panel_pedidos()
        )

        self.pagina_estadisticas = (
            self.crear_pagina_estadisticas()
        )

        self.pagina_red = (
            self.crear_pagina_red()
        )

        # Incorporar paginas a las pestañas
        self.pestanas.addTab(
            self.pagina_almacen,
            "Almacen"
        )

        self.pestanas.addTab(
            self.pagina_pedidos,
            "Pedidos"
        )

        self.pestanas.addTab(
            self.pagina_estadisticas,
            "Estadisticas"
        )

        self.pestanas.addTab(
            self.pagina_red,
            "Administracion de red"
        )

        # Detectar cambio de pestaña
        self.pestanas.currentChanged.connect(
            self.cambiar_pestana
        )


    # ======================================
    # PANEL LATERAL
    # ======================================

    def crear_panel_lateral(self):

        panel = QFrame()

        panel.setObjectName("panel")


        layout = QVBoxLayout(panel)
        layout.setContentsMargins(
            15, 15, 15, 15
        )

        layout.setSpacing(8)

        layout.setSizeConstraint(
            QVBoxLayout.SizeConstraint.SetMinimumSize
        )

        titulo = QLabel("PANEL DE CONTROL")

        titulo.setObjectName("titulo_panel")

        layout.addWidget(titulo)

        # Informacion del almacen
        layout.addWidget(
            QLabel("ESTADO DEL ALMACEN")
        )

        self.lbl_vertices = QLabel()
        self.lbl_habilitados = QLabel()
        self.lbl_bloqueados = QLabel()
        self.lbl_conexiones = QLabel()
        self.lbl_version = QLabel()
        self.lbl_replanificaciones = QLabel(
            "Recalculos: 0"
        )

        layout.addWidget(self.lbl_vertices)
        layout.addWidget(self.lbl_habilitados)
        layout.addWidget(self.lbl_bloqueados)
        layout.addWidget(self.lbl_conexiones)
        layout.addWidget(self.lbl_version)
        layout.addWidget(
            self.lbl_replanificaciones
        )

        layout.addSpacing(20)

        # Informacion del robot
        layout.addWidget(
            QLabel("INFORMACION DEL ROBOT")
        )

        self.lbl_robot = QLabel()
        self.lbl_posicion = QLabel()
        self.lbl_estado = QLabel()
        self.lbl_distancia = QLabel()
        self.lbl_pedidos = QLabel()

        layout.addWidget(self.lbl_robot)
        layout.addWidget(self.lbl_posicion)
        layout.addWidget(self.lbl_estado)
        layout.addWidget(self.lbl_distancia)
        layout.addWidget(self.lbl_pedidos)

        layout.addSpacing(20)

        # Controles visuales
        layout.addWidget(
            QLabel("VISUALIZACION")
        )

        self.chk_conexiones = QCheckBox(
            "Mostrar conexiones"
        )

        self.chk_conexiones.setChecked(True)

        self.chk_conexiones.toggled.connect(
            self.mostrar_conexiones
        )

        self.chk_etiquetas = QCheckBox(
            "Mostrar identificadores"
        )

        self.chk_etiquetas.setChecked(True)

        self.chk_etiquetas.toggled.connect(
            self.mostrar_etiquetas
        )

        layout.addWidget(self.chk_conexiones)
        layout.addWidget(self.chk_etiquetas)

        # Boton para ajustar el plano
        boton_ajustar = QPushButton(
            "Ajustar plano"
        )

        boton_ajustar.clicked.connect(
            self.vista.ajustar_plano
        )

        layout.addWidget(boton_ajustar)
        boton_restablecer = QPushButton(
            "Restablecer almacen"
        )

        boton_restablecer.clicked.connect(
            self.restablecer_red
        )

        layout.addWidget(boton_restablecer)

        # Leyenda
        layout.addSpacing(20)

        layout.addWidget(
            QLabel("LEYENDA")
        )

        verde = QLabel("● Nodo habilitado")
        verde.setStyleSheet("color: #4ade80;")

        rojo = QLabel("● Nodo bloqueado")
        rojo.setStyleSheet("color: #f87171;")

        azul = QLabel("■ Robot AMR")
        azul.setStyleSheet("color: #60a5fa;")

        layout.addWidget(verde)
        layout.addWidget(rojo)
        layout.addWidget(azul)

        layout.addStretch()

        return panel

    # ======================================
    # CARGAR IMAGEN DEL PLANO
    # ======================================

    def cargar_plano(self):

        imagen = QPixmap(
            str(self.ruta_plano)
        )

        if imagen.isNull():

            raise FileNotFoundError(
                f"No se pudo cargar: {self.ruta_plano}"
            )

        if imagen.width() != 1152 or imagen.height() != 864:

            raise ValueError(
                "El plano debe tener una resolucion "
                "de 1152 x 864 pixeles"
            )

        self.fondo = self.escena.addPixmap(
            imagen
        )

        self.fondo.setZValue(0)

        self.escena.setSceneRect(
            self.fondo.boundingRect()
        )

    # ======================================
    # DIBUJAR CONEXIONES
    # ======================================

    def dibujar_conexiones(self):

        lapiz = QPen(
            QColor(37, 99, 235, 150)
        )

        lapiz.setWidthF(2.0)

        dibujadas = set()

        for origen, vecinos in self.almacen.grafo.items():

            for destino, peso in vecinos.items():

                arista = tuple(
                    sorted((origen, destino))
                )

                if arista in dibujadas:
                    continue

                dibujadas.add(arista)

                x1, y1 = self.almacen.obtener_posicion(
                    origen
                )

                x2, y2 = self.almacen.obtener_posicion(
                    destino
                )

                linea = self.escena.addLine(
                    x1, y1,
                    x2, y2,
                    lapiz
                )

                linea.setZValue(1)

                linea.setToolTip(
                    f"{origen} <-> {destino}\n"
                    f"Peso: {peso:.2f} m"
                )

                self.items_conexiones.append(
                    linea
                )

    # ======================================
    # DIBUJAR VERTICES
    # ======================================


    def dibujar_vertices(self):

        radio = 9

        borde = QPen(QColor("#ffffff"))
        borde.setWidthF(1.5)

        fuente = QFont("Arial", 9)
        fuente.setBold(True)

        for nodo in sorted(
            self.almacen.vertices,
            key=lambda n: int(n[2:])
        ):

            x, y = self.almacen.obtener_posicion(nodo)

            # Crear vertice interactivo
            circulo = VerticeGrafico(
                nodo,
                x,
                y,
                radio,
                self
            )

            circulo.setPen(borde)

            # Agregar el circulo a la escena
            self.escena.addItem(circulo)

            # Guardar referencia
            self.items_nodos[nodo] = circulo

            # Actualizar color e informacion
            self.actualizar_vertice(nodo)

            # Crear etiqueta
            etiqueta = self.escena.addSimpleText(
                nodo,
                fuente
            )

            etiqueta.setBrush(
                QBrush(QColor("#111827"))
            )

            etiqueta.setPos(
                x + radio + 3,
                y - 17
            )

            etiqueta.setZValue(3)

            etiqueta.setAcceptedMouseButtons(
                Qt.MouseButton.NoButton
            )

            etiqueta.setVisible(
                self.chk_etiquetas.isChecked()
            )

            self.items_etiquetas[nodo] = etiqueta


    def mostrar_menu_vertice(self, nodo, posicion):

        menu = QMenu(self)

        disponible = self.almacen.disponibilidad[nodo]

        permanente = (
            nodo in self.almacen.bloqueados_fijos
        )

        ocupado = (
            nodo in self.controlador.nodos_reservados()
        )
        # Encabezado del menu
        titulo = menu.addAction(
            f"Vertice: {nodo}"
        )

        titulo.setEnabled(False)

        menu.addSeparator()

        # Opciones
        accion_bloquear = menu.addAction(
            "Bloquear vertice"
        )

        accion_habilitar = menu.addAction(
            "Habilitar vertice"
        )

        accion_consultar = menu.addAction(
            "Consultar informacion"
        )

        # Restricciones de las operaciones
        accion_bloquear.setEnabled(
            disponible and not ocupado
        )

        accion_habilitar.setEnabled(
            not disponible and not permanente
        )

        # Mostrar menu
        seleccion = menu.exec(posicion)

        if seleccion == accion_bloquear:

            self.cambiar_estado_vertice(
                nodo,
                False
            )

        elif seleccion == accion_habilitar:

            self.cambiar_estado_vertice(
                nodo,
                True
            )

        elif seleccion == accion_consultar:

            self.consultar_vertice(nodo)



    def cambiar_estado_vertice(
            self, nodo, habilitar):

        try:

            if habilitar:

                cambio = (
                    self.almacen.habilitar_nodo(nodo)
                )

                mensaje = (
                    f"Vertice {nodo} habilitado"
                )

            else:

                # Proteger la posicion y conexion
                # actualmente ocupadas
                reservados = (
                    self.controlador.nodos_reservados()
                )

                if nodo in reservados:

                    raise ValueError(
                        f"No se puede bloquear {nodo}. "
                        "El vertice esta reservado "
                        "por el robot."
                    )

                cambio = (
                    self.almacen.bloquear_nodo(nodo)
                )

                mensaje = (
                    f"Vertice {nodo} bloqueado"
                )

            if cambio:

                self.actualizar_vertice(nodo)

                self.actualizar_conexiones()

                self.actualizar_informacion()

                if self.controlador.activo:

                    # Evitar mostrar una ruta antigua
                    # como si todavia fuera valida
                    self.limpiar_rutas()

                    mensaje += (
                        " | Replanificacion pendiente"
                    )

                self.statusBar().showMessage(
                    mensaje
                )

        except ValueError as error:

            QMessageBox.warning(
                self,
                "Operacion no permitida",
                str(error)
            )

    def actualizar_conexiones(self):

        # Eliminar conexiones graficas anteriores
        for linea in self.items_conexiones:

            self.escena.removeItem(linea)

        # Limpiar referencias
        self.items_conexiones.clear()

        # Dibujar conexiones del grafo actualizado
        self.dibujar_conexiones()

        # Conservar preferencia de visualizacion
        self.mostrar_conexiones(
            self.chk_conexiones.isChecked()
        )


    def consultar_vertice(self, nodo):

        fila, columna = (
            self.almacen.obtener_coordenadas(nodo)
        )

        x, y = self.almacen.obtener_posicion(nodo)

        disponible = self.almacen.disponibilidad[nodo]

        if disponible:
            estado = "HABILITADO"

        elif nodo in self.almacen.bloqueados_fijos:
            estado = "BLOQUEO PERMANENTE"

        else:
            estado = "BLOQUEO TEMPORAL"

        vecinos = self.almacen.grafo.get(
            nodo,
            {}
        )

        informacion = (
            f"Vertice: {nodo}\n"
            f"Estado: {estado}\n\n"
            f"Fila: {fila}\n"
            f"Columna: {columna}\n"
            f"Coordenadas: ({x}, {y})\n\n"
            f"Conexiones activas: {len(vecinos)}\n"
        )

        if vecinos:

            informacion += "\nVECINOS Y PESOS\n"

            for vecino, peso in vecinos.items():

                informacion += (
                    f"{vecino}: {peso:.2f} m\n"
                )

        else:

            informacion += (
                "\nNo existen conexiones transitables."
            )

        QMessageBox.information(
            self,
            "Informacion del vertice",
            informacion
        )



    def restablecer_red(self):

        respuesta = QMessageBox.question(
            self,
            "Restablecer almacen",
            "Desea recuperar la configuracion "
            "original de la red?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if respuesta != QMessageBox.StandardButton.Yes:
            return

        try:

            # Recuperar configuracion original
            self.almacen.restablecer_almacen()

            # Actualizar todos los vertices
            for nodo in self.almacen.vertices:

                self.actualizar_vertice(nodo)

            # Actualizar conexiones
            self.actualizar_conexiones()

            # Actualizar panel
            self.actualizar_informacion()

            self.statusBar().showMessage(
                "Configuracion original restaurada"
            )

        except ValueError as error:

            QMessageBox.warning(
                self,
                "Error",
                str(error)
            )





    def actualizar_vertice(self, nodo):

        circulo = self.items_nodos[nodo]

        disponible = self.almacen.disponibilidad[nodo]

        x, y = self.almacen.obtener_posicion(nodo)

        fila, columna = (
            self.almacen.obtener_coordenadas(nodo)
        )

        if disponible:

            color = QColor("#16a34a")
            estado = "HABILITADO"

        elif nodo in self.almacen.bloqueados_fijos:

            color = QColor("#dc2626")
            estado = "BLOQUEO PERMANENTE"

        else:

            color = QColor("#dc2626")
            estado = "BLOQUEO TEMPORAL"

        circulo.setBrush(
            QBrush(color)
        )

        circulo.setToolTip(
            f"Vertice: {nodo}\n"
            f"Estado: {estado}\n"
            f"Fila: {fila}\n"
            f"Columna: {columna}\n"
            f"Posicion: ({x}, {y})"
        )


    def crear_panel_pedidos(self):

        panel = QFrame()
        panel.setObjectName("panel_pedidos")

        layout = QVBoxLayout(panel)

        # Encabezado
        encabezado = QHBoxLayout()

        titulo = QLabel("GESTION DE PEDIDOS")
        titulo.setObjectName("titulo_panel")

        self.lbl_archivo_pedidos = QLabel(
            self.archivo_pedidos.name
        )

        self.btn_cargar_pedidos = QPushButton(
            "Cargar CSV"
        )

        self.btn_cargar_pedidos.clicked.connect(
            self.seleccionar_archivo_pedidos
        )

        encabezado.addWidget(titulo)
        encabezado.addStretch()
        encabezado.addWidget(self.lbl_archivo_pedidos)
        encabezado.addWidget(self.btn_cargar_pedidos)

        layout.addLayout(encabezado)

        # Indicadores
        indicadores = QHBoxLayout()

        self.lbl_total_pedidos = QLabel()
        self.lbl_pendientes = QLabel()
        self.lbl_completados = QLabel()
        self.lbl_fallidos = QLabel()

        self.lbl_pendientes.setStyleSheet(
            "color: #fbbf24;"
        )

        self.lbl_completados.setStyleSheet(
            "color: #4ade80;"
        )

        self.lbl_fallidos.setStyleSheet(
            "color: #f87171;"
        )

        indicadores.addWidget(self.lbl_total_pedidos)
        indicadores.addWidget(self.lbl_pendientes)
        indicadores.addWidget(self.lbl_completados)
        indicadores.addWidget(self.lbl_fallidos)

        layout.addLayout(indicadores)

        # Tabla de pedidos
        self.tabla_pedidos = QTableWidget()

        self.tabla_pedidos.setColumnCount(6)

        self.tabla_pedidos.setHorizontalHeaderLabels([
            "Pedido",
            "Recogida",
            "Entrega",
            "Estado",
            "Costo (m)",
            "Tiempo (ms)"
        ])

        self.tabla_pedidos.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tabla_pedidos.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.tabla_pedidos.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.tabla_pedidos.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.tabla_pedidos.verticalHeader().setVisible(
            False
        )

        self.tabla_pedidos.setAlternatingRowColors(
            True
        )

        self.tabla_pedidos.setMinimumHeight(180)

        self.tabla_pedidos.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        layout.addWidget(
            self.tabla_pedidos,
            stretch=1
        )

        # Barra de progreso
        self.barra_progreso = QProgressBar()

        self.barra_progreso.setRange(0, 100)
        self.barra_progreso.setValue(0)

        self.barra_progreso.setFormat(
            "Progreso: %p%"
        )

        layout.addWidget(self.barra_progreso)

        return panel



    def llenar_tabla_pedidos(self):

        self.tabla_pedidos.clearContents()

        total = len(self.pedidos)

        self.tabla_pedidos.setRowCount(total)

        for indice, pedido in enumerate(self.pedidos):

            origen, destino = pedido

            valores = [
                str(indice + 1),
                origen,
                destino,
                self.estados_pedidos[indice],
                "-",
                "-"
            ]

            for columna, valor in enumerate(valores):

                item = QTableWidgetItem(valor)

                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                self.tabla_pedidos.setItem(
                    indice,
                    columna,
                    item
                )

            self.actualizar_estado_pedido(
                indice,
                self.estados_pedidos[indice]
            )

        self.actualizar_indicadores_pedidos()


    def actualizar_estado_pedido(self, indice, estado):

        if not 0 <= indice < len(self.pedidos):
            raise IndexError("Indice de pedido invalido")

        colores = {
            "PENDIENTE": "#fbbf24",
            "PLANIFICANDO": "#c084fc",
            "RECOGIENDO": "#60a5fa",
            "ENTREGANDO": "#fb923c",
            "COMPLETADO": "#4ade80",
            "SIN_RUTA": "#f87171",
            "ESPERANDO_RUTA": "#cbd5e1"
        }

        if estado not in colores:
            raise ValueError(
                f"Estado de pedido desconocido: {estado}"
            )

        self.estados_pedidos[indice] = estado

        item = QTableWidgetItem(estado)

        item.setTextAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        item.setForeground(
            QBrush(QColor(colores[estado]))
        )

        fuente = item.font()
        fuente.setBold(True)
        item.setFont(fuente)

        self.tabla_pedidos.setItem(
            indice,
            3,
            item
        )


    def actualizar_indicadores_pedidos(self):

        total = len(self.pedidos)

        pendientes = self.estados_pedidos.count(
            "PENDIENTE"
        )

        completados = self.estados_pedidos.count(
            "COMPLETADO"
        )

        fallidos = self.estados_pedidos.count(
            "SIN_RUTA"
        )

        procesados = completados + fallidos

        self.lbl_total_pedidos.setText(
            f"Total: {total}"
        )

        self.lbl_pendientes.setText(
            f"Pendientes: {pendientes}"
        )

        self.lbl_completados.setText(
            f"Completados: {completados}"
        )

        self.lbl_fallidos.setText(
            f"Fallidos: {fallidos}"
        )

        if total > 0:

            progreso = int(
                procesados / total * 100
            )

        else:

            progreso = 0

        self.barra_progreso.setValue(
            progreso
        )


    def seleccionar_archivo_pedidos(self):

        # Evitar modificaciones durante la simulacion
        if self.simulacion_activa:

            QMessageBox.warning(
                self,
                "Simulacion activa",
                "No se pueden cambiar los pedidos "
                "durante la simulacion."
            )

            return

        ruta, filtro = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo de pedidos",
            str(self.archivo_pedidos.parent),
            "Archivos CSV (*.csv)"
        )

        # El usuario cancelo la seleccion
        if not ruta:
            return

        try:

            nuevos_pedidos = cargar_pedidos(ruta)

            if not nuevos_pedidos:

                raise ValueError(
                    "El archivo no contiene pedidos."
                )

            # Validar campos vacios
            for numero, pedido in enumerate(
                nuevos_pedidos, start=1
            ):

                origen, destino = pedido

                if not origen or not destino:

                    raise ValueError(
                        f"Pedido {numero} incompleto."
                    )

            # Confirmar reemplazo de resultados
            if self.robot.historial:

                respuesta = QMessageBox.question(
                    self,
                    "Cargar nuevos pedidos",
                    "Se reiniciara el robot y se "
                    "perderan los resultados en memoria. "
                    "Desea continuar?",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )

                if respuesta != QMessageBox.StandardButton.Yes:
                    return

            # Reiniciar estado operativo
            self.robot.reiniciar()

            # Reemplazar lista de pedidos
            self.pedidos = nuevos_pedidos

            self.archivo_pedidos = Path(ruta)

            self.indice_pedido_actual = 0

            self.estados_pedidos = [
                "PENDIENTE"
                for _ in self.pedidos
            ]

            self.validaciones.clear()

            # Actualizar elementos graficos
            self.lbl_archivo_pedidos.setText(
                self.archivo_pedidos.name
            )

            self.llenar_tabla_pedidos()

            self.actualizar_posicion_robot()

            self.actualizar_informacion()
            self.limpiar_rutas()

            self.item_robot.setRotation(0)

            self.item_robot.setBrush(
                QBrush(QColor("#2563eb"))
            )

            self.item_carga.setVisible(False)

            self.actualizar_botones_simulacion()

            self.statusBar().showMessage(
                f"{len(self.pedidos)} pedidos cargados "
                "correctamente"
            )

        except (OSError, ValueError) as error:

            QMessageBox.critical(
                self,
                "Error al cargar pedidos",
                str(error)
            )

    def registrar_resultado_pedido(self, resultado):

        indice = resultado["pedido"] - 1

        self.actualizar_estado_pedido(
            indice,
            resultado["estado"]
        )

        # Mostrar costo
        if resultado["estado"] == "COMPLETADO":

            texto_costo = (
                f"{resultado['costo_total']:.2f}"
            )

        else:

            texto_costo = "INF"

        item_costo = QTableWidgetItem(
            texto_costo
        )

        item_costo.setTextAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.tabla_pedidos.setItem(
            indice,
            4,
            item_costo
        )

        # Convertir segundos a milisegundos
        tiempo_ms = resultado["tiempo"] * 1000

        item_tiempo = QTableWidgetItem(
            f"{tiempo_ms:.4f}"
        )

        item_tiempo.setTextAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.tabla_pedidos.setItem(
            indice,
            5,
            item_tiempo
        )

        self.actualizar_indicadores_pedidos()

        self.actualizar_informacion()

        self.tabla_pedidos.selectRow(indice)

        self.tabla_pedidos.scrollToItem(
            self.tabla_pedidos.item(indice, 0)
        )


    def crear_pagina_red(self):

        pagina = QWidget()

        layout = QVBoxLayout(pagina)

        layout.setContentsMargins(
            20, 20, 20, 20
        )

        titulo = QLabel(
            "ADMINISTRACION DE RED"
        )

        titulo.setObjectName("titulo_panel")

        descripcion = QLabel(
            "Gestion de actualizaciones, "
            "disponibilidad de vertices, "
            "conexiones y pesos del grafo."
        )

        descripcion.setWordWrap(True)

        layout.addWidget(titulo)

        layout.addWidget(descripcion)

        boton_restablecer = QPushButton(
            "Restablecer almacen"
        )

        boton_restablecer.clicked.connect(
            self.restablecer_red
        )

        layout.addWidget(boton_restablecer)

        layout.addStretch()

        return pagina


    def cambiar_pestana(self, indice):

        pagina = self.pestanas.widget(indice)

        if pagina == self.pagina_almacen:

            self.vista.ajustar_plano()

            self.actualizar_informacion()

        elif pagina == self.pagina_pedidos:

            self.actualizar_indicadores_pedidos()

        nombre = self.pestanas.tabText(indice)

        self.statusBar().showMessage(
            f"Seccion actual: {nombre}"
        )




    def crear_pagina_almacen(self):

        pagina = QWidget()

        layout_pagina = QVBoxLayout(pagina)

        layout_pagina.setContentsMargins(
            5, 5, 5, 5
        )

        layout_pagina.setSpacing(8)

        layout = QHBoxLayout()

        layout_pagina.addLayout(
            layout,
            stretch=1
        )

        layout.setContentsMargins(
            5, 5, 5, 5
        )

        layout.setSpacing(10)

        # Escena grafica
        self.escena = QGraphicsScene(self)

        # Vista del plano
        self.vista = VistaAlmacen(
            self.escena
        )

        self.vista.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        self.vista.setMinimumSize(
            400, 300
        )

        layout.addWidget(
            self.vista,
            stretch=1
        )

        # Panel lateral existente
        panel = self.crear_panel_lateral()

        # Permitir desplazamiento vertical
        scroll_panel = QScrollArea()

        scroll_panel.setObjectName(
            "scroll_panel"
        )

        scroll_panel.setWidgetResizable(True)

        scroll_panel.setFrameShape(
            QFrame.Shape.NoFrame
        )

        scroll_panel.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        scroll_panel.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        scroll_panel.setFixedWidth(300)

        scroll_panel.setWidget(panel)

        layout.addWidget(scroll_panel)

        controles = self.crear_controles_simulacion()

        layout_pagina.addWidget(controles)

        return pagina


    def conectar_simulacion(self):

        self.controlador.posicion_actualizada.connect(
            self.mover_robot_grafico
        )

        self.controlador.estado_pedido.connect(
            self.actualizar_estado_simulacion
        )

        self.controlador.ruta_calculada.connect(
            self.dibujar_rutas_pedido
        )

        self.controlador.pedido_finalizado.connect(
            self.recibir_resultado_simulacion
        )

        self.controlador.simulacion_finalizada.connect(
            self.terminar_simulacion
        )
        self.controlador.replanificacion_realizada.connect(
            self.mostrar_replanificacion
        )

        self.controlador.espera_ruta.connect(
            self.mostrar_espera_ruta
        )



    def mostrar_replanificacion(self, registro):

        self.actualizar_informacion()

        cantidad = (
            self.controlador.total_replanificaciones
        )

        if registro["existe_ruta"]:

            mensaje = (
                f"Ruta recalculada desde "
                f"{registro['posicion']} | "
                f"Version {registro['version_nueva']} | "
                f"Recalculos: {cantidad}"
            )

        else:

            mensaje = (
                "Sin ruta alternativa | "
                f"Recalculos: {cantidad}"
            )

        self.statusBar().showMessage(
            mensaje
        )


    def validar_resultado_dinamico(self, resultado):

        planes = resultado["validaciones_plan"]

        planes1 = [
            v for v in planes
            if v["tramo"] == 1
        ]

        planes2 = [
            v for v in planes
            if v["tramo"] == 2
        ]

        correcto1 = (
            bool(planes1)
            and all(v["correcto"] for v in planes1)
        )

        correcto2 = (
            bool(planes2)
            and all(v["correcto"] for v in planes2)
        )

        if resultado["estado"] == "COMPLETADO":

            ruta1 = resultado["ruta_recogida"]
            ruta2 = resultado["ruta_entrega"]

            aristas = resultado["aristas_recorridas"]

            # Comprobar los extremos de cada tramo
            extremos_correctos = (
                bool(ruta1)
                and bool(ruta2)
                and ruta1[0] == resultado["inicio"]
                and ruta1[-1] == resultado["origen"]
                and ruta2[0] == resultado["origen"]
                and ruta2[-1] == resultado["destino"]
            )

            # Reconstruir pares de vertices
            pares1 = list(zip(ruta1, ruta1[1:]))
            pares2 = list(zip(ruta2, ruta2[1:]))

            ejecutadas1 = [
                (a["origen"], a["destino"])
                for a in aristas
                if a["tramo"] == 1
            ]

            ejecutadas2 = [
                (a["origen"], a["destino"])
                for a in aristas
                if a["tramo"] == 2
            ]

            continuidad_correcta = (
                pares1 == ejecutadas1
                and pares2 == ejecutadas2
            )

            # Comprobar costos ejecutados
            costo1 = sum(
                a["peso"] for a in aristas
                if a["tramo"] == 1
            )

            costo2 = sum(
                a["peso"] for a in aristas
                if a["tramo"] == 2
            )

            costos_correctos = (
                math.isclose(
                    costo1,
                    resultado["costo_recogida"],
                    rel_tol=1e-9,
                    abs_tol=1e-9
                )
                and math.isclose(
                    costo2,
                    resultado["costo_entrega"],
                    rel_tol=1e-9,
                    abs_tol=1e-9
                )
                and math.isclose(
                    costo1 + costo2,
                    resultado["costo_total"],
                    rel_tol=1e-9,
                    abs_tol=1e-9
                )
            )

            recorrido_correcto = (
                extremos_correctos
                and continuidad_correcta
                and costos_correctos
                and resultado["ruta_completa"]
                == ruta1 + ruta2[1:]
                and self.robot.posicion_actual
                == resultado["destino"]
            )

        else:

            # Pedido inicialmente imposible
            existe_ruta = (
                bool(planes1)
                and bool(planes2)
                and bool(planes1[-1]["ruta_networkx"])
                and bool(planes2[-1]["ruta_networkx"])
            )

            recorrido_correcto = (
                resultado["estado"] == "SIN_RUTA"
                and not existe_ruta
                and not resultado["aristas_recorridas"]
                and not resultado["ruta_completa"]
                and resultado["costo_total"] == math.inf
                and self.robot.posicion_actual
                == resultado["inicio"]
            )

        return {
            "pedido": resultado["pedido"],

            "tramo1": {
                "correcto": correcto1
            },

            "tramo2": {
                "correcto": correcto2
            },

            "correcto": (
                correcto1
                and correcto2
                and recorrido_correcto
            ),

            "planes_evaluados": len(planes),

            "replanificaciones": (
                resultado["replanificaciones"]
            )
        }


    def mostrar_espera_ruta(self, mensaje):

        self.limpiar_rutas()

        self.actualizar_informacion()

        self.actualizar_botones_simulacion()

        self.statusBar().showMessage(
            mensaje
        )




    def limpiar_rutas(self):

        for item in self.items_ruta:

            self.escena.removeItem(item)

        self.items_ruta.clear()


    def dibujar_tramo(self, ruta, color, discontinuo=False):

        lapiz = QPen(QColor(color))

        lapiz.setWidthF(5.0)

        lapiz.setCapStyle(
            Qt.PenCapStyle.RoundCap
        )

        if discontinuo:

            lapiz.setStyle(
                Qt.PenStyle.DashLine
            )

        for origen, destino in zip(
                ruta, ruta[1:]):

            x1, y1 = self.almacen.obtener_posicion(
                origen
            )

            x2, y2 = self.almacen.obtener_posicion(
                destino
            )

            linea = self.escena.addLine(
                x1, y1,
                x2, y2,
                lapiz
            )

            linea.setZValue(1.5)

            linea.setAcceptedMouseButtons(
                Qt.MouseButton.NoButton
            )

            self.items_ruta.append(linea)


    def dibujar_rutas_pedido(self, resultado):

        self.limpiar_rutas()

        if resultado["estado"] == "SIN_RUTA":

            self.statusBar().showMessage(
                "El pedido no tiene una ruta completa"
            )

            return

        self.dibujar_tramo(
            resultado["ruta_recogida"],
            "#2563eb"
        )

        self.dibujar_tramo(
            resultado["ruta_entrega"],
            "#d97706",
            discontinuo=True
        )







    def crear_controles_simulacion(self):

        panel = QFrame()

        panel.setObjectName("panel_simulacion")

        layout = QHBoxLayout(panel)

        layout.setContentsMargins(
            10, 8, 10, 8
        )

        layout.setSpacing(10)

        # Botones principales
        self.btn_iniciar = QPushButton("Iniciar")

        self.btn_pausar = QPushButton("Pausar")

        self.btn_continuar = QPushButton("Continuar")

        self.btn_reiniciar = QPushButton("Reiniciar")

        self.btn_iniciar.clicked.connect(
            self.iniciar_simulacion
        )

        self.btn_pausar.clicked.connect(
            self.pausar_simulacion
        )

        self.btn_continuar.clicked.connect(
            self.continuar_simulacion
        )

        self.btn_reiniciar.clicked.connect(
            self.reiniciar_simulacion
        )

        layout.addWidget(self.btn_iniciar)
        layout.addWidget(self.btn_pausar)
        layout.addWidget(self.btn_continuar)
        layout.addWidget(self.btn_reiniciar)

        layout.addSpacing(15)

        # Control de velocidad
        layout.addWidget(
            QLabel("Velocidad:")
        )

        self.slider_velocidad = QSlider(
            Qt.Orientation.Horizontal
        )

        self.slider_velocidad.setRange(1, 30)

        self.slider_velocidad.setValue(8)

        self.lbl_velocidad = QLabel("8 m/s")

        self.slider_velocidad.valueChanged.connect(
            self.cambiar_velocidad_simulacion
        )

        layout.addWidget(
            self.slider_velocidad,
            stretch=1
        )

        layout.addWidget(self.lbl_velocidad)

        return panel



    def crear_pagina_estadisticas(self):

        pagina = QWidget()

        layout = QVBoxLayout(pagina)

        layout.setContentsMargins(
            20, 20, 20, 20
        )

        titulo = QLabel(
            "ESTADISTICAS DE SIMULACION"
        )

        titulo.setObjectName("titulo_panel")

        descripcion = QLabel(
            "En este apartado se mostraran las "
            "estadisticas de rendimiento, "
            "validaciones y resultados del robot."
        )

        descripcion.setWordWrap(True)

        layout.addWidget(titulo)

        layout.addWidget(descripcion)

        layout.addStretch()

        return pagina


    # ======================================
    # DIBUJAR ROBOT
    # ======================================


    def dibujar_robot(self):

        # Cuerpo del robot
        self.item_robot = self.escena.addRect(
            -14,
            -10,
            28,
            20,
            QPen(QColor("#1e3a8a")),
            QBrush(QColor("#2563eb"))
        )

        self.item_robot.setZValue(5)

        self.item_robot.setToolTip(
            self.robot.identificador
        )

        self.item_robot.setAcceptedMouseButtons(
            Qt.MouseButton.NoButton
        )

        # Ruedas del robot
        posiciones_ruedas = [
            (-11, -13),
            (4, -13),
            (-11, 10),
            (4, 10)
        ]

        for x, y in posiciones_ruedas:

            rueda = QGraphicsRectItem(
                x, y,
                7, 3,
                self.item_robot
            )

            rueda.setPen(
                QPen(Qt.PenStyle.NoPen)
            )

            rueda.setBrush(
                QBrush(QColor("#334155"))
            )

            rueda.setAcceptedMouseButtons(
                Qt.MouseButton.NoButton
            )

        # Representacion de la carga
        self.item_carga = QGraphicsRectItem(
            -7, -7,
            14, 14,
            self.item_robot
        )

        self.item_carga.setPen(
            QPen(QColor("#92400e"))
        )

        self.item_carga.setBrush(
            QBrush(QColor("#e7c69b"))
        )

        self.item_carga.setAcceptedMouseButtons(
            Qt.MouseButton.NoButton
        )

        self.item_carga.setVisible(False)

        # Indicador frontal del robot
        frontal = QGraphicsRectItem(
            12, -4,
            5, 8,
            self.item_robot
        )

        frontal.setBrush(
            QBrush(QColor("#e2e8f0"))
        )

        frontal.setPen(
            QPen(Qt.PenStyle.NoPen)
        )

        frontal.setAcceptedMouseButtons(
            Qt.MouseButton.NoButton
        )

        self.actualizar_posicion_robot()

    def mover_robot_grafico(self, x, y, angulo):

        self.item_robot.setPos(x, y)

        self.item_robot.setRotation(angulo)

        distancia = (
            self.controlador.obtener_distancia_actual()
        )

        self.lbl_distancia.setText(
            f"Distancia: {distancia:.2f} m"
        )



    def actualizar_estado_simulacion(
            self, indice, estado):

        self.indice_pedido_actual = indice

        self.actualizar_estado_pedido(
            indice,
            estado
        )

        # El tramo 2 significa que ya recogio
        # el producto, incluso si esta esperando
        con_carga = (
            self.controlador.tramo == 2
            and self.controlador.resultado_actual
            is not None
        )

        if estado == "ESPERANDO_RUTA":

            color = QColor("#64748b")

        elif estado == "PLANIFICANDO":

            color = QColor("#9333ea")

        elif con_carga:

            color = QColor("#d97706")

        else:

            color = QColor("#2563eb")

        self.item_robot.setBrush(
            QBrush(color)
        )

        self.item_carga.setVisible(
            con_carga
        )

        self.actualizar_informacion()

        self.actualizar_indicadores_pedidos()



    def iniciar_simulacion(self):

        try:

            if self.controlador.activo:
                return

            if not self.pedidos:

                raise ValueError(
                    "No existen pedidos cargados"
                )

            # Actualizar grafo de referencia
            self.validador.construir_grafo_networkx()

            # Comenzar simulacion
            self.controlador.iniciar(
                self.pedidos
            )

            self.simulacion_activa = True

            self.actualizar_botones_simulacion()

            self.statusBar().showMessage(
                "Simulacion en ejecucion"
            )

        except ValueError as error:

            QMessageBox.warning(
                self,
                "No se pudo iniciar",
                str(error)
            )


    def pausar_simulacion(self):

        self.controlador.pausar()

        self.actualizar_botones_simulacion()

        self.lbl_estado.setText(
            "Estado: PAUSADO"
        )

        self.statusBar().showMessage(
            "Simulacion pausada"
        )

    def continuar_simulacion(self):

        self.controlador.continuar()

        self.actualizar_informacion()

        self.actualizar_botones_simulacion()

        self.statusBar().showMessage(
            "Simulacion reanudada"
        )


    def actualizar_botones_simulacion(self):

        activo = self.controlador.activo

        pausado = self.controlador.pausado

        hay_resultados = bool(
            self.robot.historial
        )

        self.btn_iniciar.setEnabled(
            not activo
            and not hay_resultados
            and bool(self.pedidos)
        )

        self.btn_pausar.setEnabled(
            activo and not pausado
        )

        self.btn_continuar.setEnabled(
            activo and pausado
        )

        self.btn_reiniciar.setEnabled(
            activo or hay_resultados
        )

        self.btn_cargar_pedidos.setEnabled(
            not activo
        )


    def reiniciar_simulacion(self):

        try:

            self.controlador.reiniciar()

            self.simulacion_activa = False

            self.indice_pedido_actual = 0

            self.validaciones.clear()

            self.estados_pedidos = [
                "PENDIENTE"
                for _ in self.pedidos
            ]

            self.limpiar_rutas()

            self.llenar_tabla_pedidos()

            self.actualizar_posicion_robot()

            self.item_robot.setRotation(0)

            self.item_robot.setBrush(
                QBrush(QColor("#2563eb"))
            )

            self.item_carga.setVisible(False)

            self.actualizar_informacion()

            self.actualizar_botones_simulacion()

            self.statusBar().showMessage(
                "Simulacion reiniciada"
            )

        except ValueError as error:

            QMessageBox.warning(
                self,
                "No se pudo reiniciar",
                str(error)
            )

    def cambiar_velocidad_simulacion(self, valor):

        self.controlador.cambiar_velocidad(
            valor
        )

        self.lbl_velocidad.setText(
            f"{valor} m/s"
        )

    def recibir_resultado_simulacion(self, resultado):

        # Validacion independiente
        validacion = (
            self.validar_resultado_dinamico(
                resultado
            )
        )

        self.validaciones.append(validacion)

        # Actualizar tabla y estadisticas
        self.registrar_resultado_pedido(
            resultado
        )

        # Robot nuevamente disponible
        self.item_robot.setBrush(
            QBrush(QColor("#2563eb"))
        )

        self.item_carga.setVisible(False)

        self.indice_pedido_actual = resultado["pedido"]

        self.limpiar_rutas()

        if validacion["correcto"]:

            mensaje = "Validacion correcta"

        else:

            mensaje = "Discrepancia con NetworkX"

        self.statusBar().showMessage(
            f"Pedido {resultado['pedido']} | "
            f"{resultado['estado']} | {mensaje}"
        )


    def terminar_simulacion(self):

        self.simulacion_activa = False

        self.limpiar_rutas()

        self.actualizar_informacion()

        self.actualizar_indicadores_pedidos()

        self.actualizar_botones_simulacion()

        correctos = sum(
            v["correcto"]
            for v in self.validaciones
        )

        total = len(self.validaciones)

        exactitud = (
            correctos / total * 100
            if total > 0 else 0
        )

        mensaje = (
            f"Simulacion finalizada\n\n"
            f"Pedidos procesados: {len(self.pedidos)}\n"
            f"Completados: {self.robot.pedidos_completados}\n"
            f"Fallidos: {self.robot.pedidos_fallidos}\n\n"
            f"Distancia: "
            f"{self.robot.distancia_acumulada:.2f} m\n"
            f"Validacion NetworkX: {exactitud:.2f}%"
        )

        self.statusBar().showMessage(
            "Simulacion finalizada"
        )

        QMessageBox.information(
            self,
            "Resultados de simulacion",
            mensaje
        )









    def actualizar_posicion_robot(self):

        x, y = self.almacen.obtener_posicion(
            self.robot.posicion_actual
        )

        self.item_robot.setPos(x, y)

    # ======================================
    # CONTROLES VISUALES
    # ======================================

    def mostrar_conexiones(self, visible):

        for linea in self.items_conexiones:

            linea.setVisible(visible)

    def mostrar_etiquetas(self, visible):

        for etiqueta in self.items_etiquetas.values():

            etiqueta.setVisible(visible)

    # ======================================
    # ACTUALIZAR PANEL DE INFORMACION
    # ======================================

    def actualizar_informacion(self):

        total = len(self.almacen.vertices)

        habilitados = sum(
            self.almacen.disponibilidad.values()
        )

        bloqueados = total - habilitados

        conexiones = sum(
            len(vecinos)
            for vecinos in self.almacen.grafo.values()
        ) // 2

        self.lbl_vertices.setText(
            f"Vertices totales: {total}"
        )

        self.lbl_habilitados.setText(
            f"Habilitados: {habilitados}"
        )

        self.lbl_bloqueados.setText(
            f"Bloqueados: {bloqueados}"
        )

        self.lbl_conexiones.setText(
            f"Conexiones: {conexiones}"
        )

        self.lbl_version.setText(
            f"Version de red: {self.almacen.version_red}"
        )

        self.lbl_robot.setText(
            f"Robot: {self.robot.identificador}"
        )

        self.lbl_posicion.setText(
            f"Posicion: {self.robot.posicion_actual}"
        )

        estado = (
            "PAUSADO"
            if self.controlador.pausado
            else self.robot.estado
        )

        self.lbl_estado.setText(
            f"Estado: {estado}"
        )

        distancia = (
            self.controlador.obtener_distancia_actual()
        )

        self.lbl_distancia.setText(
            f"Distancia: {distancia:.2f} m"
        )

        procesados = (
            self.robot.pedidos_completados
            + self.robot.pedidos_fallidos
        )

        self.lbl_pedidos.setText(
            f"Pedidos: {procesados}/{len(self.pedidos)}"
        )
        self.lbl_replanificaciones.setText(
            f"Recalculos: "
            f"{self.controlador.total_replanificaciones}"
        )

    # ======================================
    # ESTILOS GRAFICOS
    # ======================================

    def aplicar_estilos(self):

        self.setStyleSheet("""
            QMainWindow {
                background-color: #111827;
            }

            QWidget {
                color: #e2e8f0;
                font-family: Arial;
                font-size: 13px;
            }

            QLabel#titulo {
                color: #60a5fa;
                font-size: 32px;
                font-weight: bold;
            }

            QLabel#titulo_panel {
                font-size: 17px;
                font-weight: bold;
                color: #60a5fa;
            }

            QFrame#panel {
                background-color: #1e293b;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton {
                background-color: #2563eb;
                border: none;
                border-radius: 6px;
                padding: 8px 12px;
                min-height: 24px;
                color: white;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #1d4ed8;
            }

            QPushButton:disabled {
                background-color: #334155;
                color: #64748b;
            }

            QCheckBox {
                spacing: 8px;
                padding: 4px;
                min-height: 22px;
            }



            QGraphicsView {
                border: 1px solid #475569;
                border-radius: 5px;
            }

            QStatusBar {
                background-color: #1e293b;
            }
            QMenu {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid #475569;
                padding: 6px;
            }

            QMenu::item {
                padding: 9px 24px;
                border-radius: 4px;
            }

            QMenu::item:selected {
                background-color: #2563eb;
                color: white;
            }

            QMenu::item:disabled {
                color: #64748b;
            }

            QMenu::separator {
                height: 1px;
                background-color: #475569;
                margin: 5px 8px;
            }

            QPushButton:disabled {
                background-color: #334155;
                color: #64748b;
            }
            
            QFrame#panel_pedidos {
                background-color: #1e293b;
                border-radius: 8px;
                padding: 5px;
            }

            QTableWidget {
                background-color: #0f172a;
                alternate-background-color: #182235;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 5px;
                gridline-color: #334155;
                selection-background-color: #1e40af;
                selection-color: white;
            }

            QTableWidget::item {
                padding: 6px;
            }

            QHeaderView::section {
                background-color: #334155;
                color: #e2e8f0;
                border: none;
                padding: 8px;
                font-weight: bold;
            }

            QProgressBar {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 5px;
                color: white;
                text-align: center;
                min-height: 20px;
            }

            QProgressBar::chunk {
                background-color: #16a34a;
                border-radius: 4px;
            }

            QScrollBar:vertical {
                background-color: #0f172a;
                width: 12px;
            }

            QScrollBar::handle:vertical {
                 background-color: #475569;
                 border-radius: 5px;
                 min-height: 25px;
            }

            QScrollBar::handle:vertical:hover {
                 background-color: #64748b;
            }
            
            QTabWidget::pane {
                border: 1px solid #334155;
                border-radius: 6px;
                background-color: #111827;
                top: -1px;
            }

            QTabBar::tab {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 12px 24px;
                min-width: 110px;
                min-height: 22px;
                margin-right: 4px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                font-weight: bold;
            }
            
            QTabBar::tab:selected {
                background-color: #2563eb;
                color: white;
            }

            QTabBar::tab:hover:!selected {
                background-color: #334155;
                color: #ffffff;
            }
            
            QScrollArea#scroll_panel {
                background-color: #1e293b;
                border: none;
                border-radius: 8px;
            }
            
            QFrame#panel_simulacion {
                background-color: #1e293b;
                border-radius: 8px;
            }
            
            QSlider::groove:horizontal {
                background: #334155;
                height: 6px;
                border-radius: 3px;
            }
            
            QSlider::sub-page:horizontal {
                background: #2563eb;
                border-radius: 3px;
            }
            
            QSlider::handle:horizontal {
                background: #60a5fa;
                width: 16px;
                margin: -5px 0;
                border-radius: 8px;
            }
            
            QSlider::handle:horizontal:hover {
                background: #93c5fd;
            }


        """)


# ==========================================
# INICIAR APLICACION
# ==========================================

def iniciar_interfaz():

    app = QApplication(sys.argv)

    base = Path(__file__).resolve().parent

    try:

        # Cargar almacen
        almacen = Almacen(8, 9)

        almacen.cargar_nodos(
            base / "datos" / "nodos.csv"
        )

        almacen.cargar_conexiones(
            base / "datos" / "conexiones.csv"
        )

        almacen.construir_grafo()

        almacen.guardar_estado_original()

        # Cargar N pedidos
        pedidos = cargar_pedidos(
            base / "datos" / "pedidos.csv"
        )

        # Crear robot
        robot = Robot(
            identificador="AMR-01",
            almacen=almacen,
            posicion_inicial="#v28"
        )

        # Crear ventana
        ventana = VentanaPrincipal(
            almacen,
            robot,
            pedidos,
            base / "recursos" / "plano.png"
        )

    except Exception as error:

        QMessageBox.critical(
            None,
            "Error de inicializacion",
            str(error)
        )

        return 1

    ventana.show()

    ventana.vista.ajustar_plano()

    return app.exec()


if __name__ == "__main__":

    sys.exit(iniciar_interfaz())
