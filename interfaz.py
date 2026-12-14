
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
    QMessageBox
)

from almacen import Almacen
from robot import Robot
from pedidos import cargar_pedidos


# ==========================================
# VISTA GRAFICA DEL ALMACEN
# ==========================================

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

            x, y = self.almacen.obtener_posicion(
                nodo
            )

            disponible = self.almacen.disponibilidad[
                nodo
            ]

            if disponible:
                color = QColor("#16a34a")
                estado = "HABILITADO"

            else:
                color = QColor("#dc2626")
                estado = "BLOQUEADO"

            circulo = self.escena.addEllipse(
                x - radio,
                y - radio,
                radio * 2,
                radio * 2,
                borde,
                QBrush(color)
            )

            circulo.setZValue(2)

            fila, columna = (
                self.almacen.obtener_coordenadas(
                    nodo
                )
            )

            circulo.setToolTip(
                f"Vertice: {nodo}\n"
                f"Estado: {estado}\n"
                f"Fila: {fila}\n"
                f"Columna: {columna}\n"
                f"Posicion: ({x}, {y})"
            )

            self.items_nodos[nodo] = circulo

            # Etiqueta del vertice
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

            self.items_etiquetas[nodo] = etiqueta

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
