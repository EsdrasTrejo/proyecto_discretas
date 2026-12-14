
import sys

from pathlib import Path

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
    QMenu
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

        self.crear_interfaz()

        self.cargar_plano()

        self.dibujar_conexiones()
        self.dibujar_vertices()
        self.dibujar_robot()

        self.actualizar_informacion()

        self.aplicar_estilos()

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

        # Encabezado
        titulo = QLabel("LOGIMAT")

        titulo.setObjectName("titulo")

        subtitulo = QLabel(
            "Sistema de navegacion autonoma AMR"
        )

        layout_principal.addWidget(titulo)
        layout_principal.addWidget(subtitulo)

        # Area central
        layout_central = QHBoxLayout()

        layout_principal.addLayout(
            layout_central,
            stretch=1
        )

        # Escena y vista
        self.escena = QGraphicsScene()

        self.vista = VistaAlmacen(
            self.escena
        )

        layout_central.addWidget(
            self.vista,
            stretch=1
        )

        # Panel lateral
        panel = self.crear_panel_lateral()

        layout_central.addWidget(panel)

    # ======================================
    # PANEL LATERAL
    # ======================================

    def crear_panel_lateral(self):

        panel = QFrame()

        panel.setObjectName("panel")

        panel.setFixedWidth(270)

        layout = QVBoxLayout(panel)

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

        layout.addWidget(self.lbl_vertices)
        layout.addWidget(self.lbl_habilitados)
        layout.addWidget(self.lbl_bloqueados)
        layout.addWidget(self.lbl_conexiones)
        layout.addWidget(self.lbl_version)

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
            nodo == self.robot.posicion_actual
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


    def cambiar_estado_vertice(self, nodo, habilitar):

        try:

            if habilitar:

                cambio = self.almacen.habilitar_nodo(
                    nodo
                )

                mensaje = f"Vertice {nodo} habilitado"

            else:

                if nodo == self.robot.posicion_actual:

                    raise ValueError(
                        "No se puede bloquear el "
                        "vertice ocupado por el robot"
                    )

                cambio = self.almacen.bloquear_nodo(
                    nodo
                )

                mensaje = f"Vertice {nodo} bloqueado"

            if cambio:

                self.actualizar_vertice(nodo)

                self.actualizar_conexiones()

                self.actualizar_informacion()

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




    # ======================================
    # DIBUJAR ROBOT
    # ======================================

    def dibujar_robot(self):

        ancho = 24
        alto = 18

        self.item_robot = self.escena.addRect(
            -ancho / 2,
            -alto / 2,
            ancho,
            alto,
            QPen(QColor("#1e3a8a")),
            QBrush(QColor("#2563eb"))
        )

        self.item_robot.setZValue(4)

        self.item_robot.setToolTip(
            self.robot.identificador
        )

        self.actualizar_posicion_robot()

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

        self.lbl_estado.setText(
            f"Estado: {self.robot.estado}"
        )

        self.lbl_distancia.setText(
            f"Distancia: "
            f"{self.robot.distancia_acumulada:.2f} m"
        )

        procesados = (
            self.robot.pedidos_completados
            + self.robot.pedidos_fallidos
        )

        self.lbl_pedidos.setText(
            f"Pedidos: {procesados}/{len(self.pedidos)}"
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
                padding: 10px;
                color: white;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #1d4ed8;
            }

            QCheckBox {
                spacing: 8px;
                padding: 5px;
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
