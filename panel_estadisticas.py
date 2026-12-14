
import math

from pathlib import Path

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QFrame,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QScrollArea
)

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg
)

from analisis import AnalizadorEstadistico


class PanelEstadisticas(QWidget):

    def __init__(self, ventana):

        super().__init__()

        self.ventana = ventana

        self.indicadores = {}

        self.resumen = {}

        self.crear_interfaz()

    # ======================================
    # CONSTRUIR PAGINA
    # ======================================

    def crear_interfaz(self):

        layout_principal = QVBoxLayout(self)

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setFrameShape(
            QFrame.Shape.NoFrame
        )

        contenido = QWidget()

        layout = QVBoxLayout(contenido)

        layout.setContentsMargins(
            15, 15, 15, 15
        )

        layout.setSpacing(12)

        scroll.setWidget(contenido)

        layout_principal.addWidget(scroll)

        titulo = QLabel(
            "ESTADISTICAS DE SIMULACION"
        )

        titulo.setObjectName("titulo_panel")

        layout.addWidget(titulo)

        self.lbl_archivo = QLabel()

        layout.addWidget(self.lbl_archivo)

        # ==================================
        # INDICADORES
        # ==================================

        grid = QGridLayout()

        datos = [
            ("procesados", "Pedidos procesados", "#ffffff"),
            ("tasa_exito", "Tasa de exito", "#4ade80"),
            ("exactitud", "Exactitud de resultados", "#60a5fa"),
            ("distancia_total", "Distancia recorrida", "#ffffff"),
            ("tiempo_total_ms", "Tiempo de Dijkstra", "#ffffff"),
            ("replanificaciones", "Replanificaciones", "#fbbf24"),
            ("tiempo_promedio_ms", "Tiempo promedio", "#ffffff"),
            ("variacion_distancia", "Variacion del recorrido", "#fb923c"),
            ("exactitud_planes", "Exactitud de planes", "#60a5fa")
        ]

        for indice, datos_tarjeta in enumerate(datos):

            clave, nombre, color = datos_tarjeta

            tarjeta = QFrame()

            tarjeta.setObjectName(
                "tarjeta_estadistica"
            )

            tarjeta_layout = QVBoxLayout(tarjeta)

            etiqueta = QLabel(nombre)

            valor = QLabel("--")

            valor.setStyleSheet(
                f"color: {color};"
                "font-size: 24px;"
                "font-weight: bold;"
            )

            tarjeta_layout.addWidget(etiqueta)
            tarjeta_layout.addWidget(valor)

            self.indicadores[clave] = valor

            grid.addWidget(
                tarjeta,
                indice // 3,
                indice % 3
            )

        layout.addLayout(grid)

        # ==================================
        # GRAFICAS
        # ==================================

        self.figura = Figure(
            figsize=(12, 9),
            facecolor="#111827",
            layout="constrained"
        )

        self.canvas = FigureCanvasQTAgg(
            self.figura
        )

        self.canvas.setMinimumHeight(750)

        layout.addWidget(self.canvas)

        self.lbl_detalle = QLabel()

        self.lbl_detalle.setWordWrap(True)

        layout.addWidget(self.lbl_detalle)

        # ==================================
        # BOTONES
        # ==================================

        botones = QHBoxLayout()

        self.btn_actualizar = QPushButton(
            "Actualizar estadisticas"
        )

        self.btn_exportar = QPushButton(
            "Exportar resultados CSV"
        )

        self.btn_exportar_graficas = QPushButton(
            "Exportar graficas PNG"
        )

        self.btn_actualizar.clicked.connect(
            self.actualizar
        )

        self.btn_exportar.clicked.connect(
            self.ventana.exportar_resultados_simulacion
        )

        self.btn_exportar_graficas.clicked.connect(
            self.exportar_graficas
        )

        botones.addWidget(self.btn_actualizar)
        botones.addWidget(self.btn_exportar)
        botones.addWidget(self.btn_exportar_graficas)

        layout.addLayout(botones)

    # ======================================
    # ACTUALIZAR ESTADISTICAS
    # ======================================

    def actualizar(self):

        historial = self.ventana.robot.historial

        validaciones = self.ventana.validaciones

        total = len(self.ventana.pedidos)

        self.resumen = AnalizadorEstadistico.calcular(
            historial,
            validaciones,
            total
        )

        e = self.resumen

        self.lbl_archivo.setText(
            f"Archivo: "
            f"{self.ventana.archivo_pedidos.name}"
        )

        def porcentaje(valor):

            return (
                f"{valor:.2f}%"
                if valor is not None
                else "Sin datos"
            )

        valores = {
            "procesados":
                f"{e['procesados']} / {total}",

            "tasa_exito":
                porcentaje(e["tasa_exito"]),

            "exactitud":
                porcentaje(e["exactitud"]),

            "distancia_total":
                f"{e['distancia_total']:.2f} m",

            "tiempo_total_ms":
                f"{e['tiempo_total_ms']:.4f} ms",

            "replanificaciones":
                str(e["replanificaciones"]),

            "tiempo_promedio_ms":
                f"{e['tiempo_promedio_ms']:.4f} ms",

            "variacion_distancia":
                porcentaje(e["variacion_distancia"]),

            "exactitud_planes":
                porcentaje(e["exactitud_planes"])
        }

        for clave, texto in valores.items():

            self.indicadores[clave].setText(texto)

        self.lbl_detalle.setText(
            f"Tiempo minimo: "
            f"{e['tiempo_minimo_ms']:.4f} ms | "
            f"Mediana: "
            f"{e['tiempo_mediano_ms']:.4f} ms | "
            f"Tiempo maximo: "
            f"{e['tiempo_maximo_ms']:.4f} ms\n"
            f"Planes evaluados: {e['planes_evaluados']} | "
            f"Planes correctos: {e['planes_correctos']}\n"
            "Estadisticas de pedidos finalizados."
        )

        self.dibujar_graficas(historial)

        # Solo exportar resultados de una
        # simulacion detenida o finalizada
        puede_exportar = (
            bool(historial)
            and not self.ventana.controlador.activo
        )

        self.btn_exportar.setEnabled(
            puede_exportar
        )

        self.btn_exportar_graficas.setEnabled(
            puede_exportar
        )

    # ======================================
    # ESTILO DE LAS GRAFICAS
    # ======================================

    def configurar_ejes(self, eje, titulo):

        eje.set_facecolor("#1e293b")

        eje.set_title(
            titulo,
            color="#e2e8f0",
            fontsize=11,
            pad=12
        )

        eje.tick_params(
            colors="#94a3b8",
            labelsize=8
        )

        eje.xaxis.label.set_color("#94a3b8")
        eje.yaxis.label.set_color("#94a3b8")

        for borde in eje.spines.values():

            borde.set_color("#475569")

        eje.set_axisbelow(True)

    def mostrar_sin_datos(self, eje):

        eje.text(
            0.5, 0.5,
            "Sin datos disponibles",
            transform=eje.transAxes,
            color="#94a3b8",
            ha="center",
            va="center"
        )

        eje.set_xticks([])
        eje.set_yticks([])

    # ======================================
    # CONSTRUIR GRAFICAS
    # ======================================

    def dibujar_graficas(self, historial):

        self.figura.clear()

        ejes = self.figura.subplots(2, 2)

        self.grafica_pedidos(ejes[0, 0])
        self.grafica_validacion(ejes[0, 1])

        self.grafica_distancias(
            ejes[1, 0], historial
        )

        self.grafica_tiempos(
            ejes[1, 1], historial
        )

        self.canvas.draw_idle()

    # ======================================
    # GRAFICA 1: PEDIDOS
    # ======================================

    def grafica_pedidos(self, eje):

        self.configurar_ejes(
            eje, "Distribucion de pedidos"
        )

        e = self.resumen

        cantidades = [
            e["completados"],
            e["fallidos"],
            e["sin_finalizar"]
        ]

        etiquetas = [
            "Completados",
            "Fallidos",
            "Sin finalizar"
        ]

        colores = [
            "#16a34a",
            "#dc2626",
            "#64748b"
        ]

        self.dibujar_anillo(
            eje,
            cantidades,
            etiquetas,
            colores
        )

    # ======================================
    # GRAFICA 2: VALIDACION
    # ======================================

    def grafica_validacion(self, eje):

        self.configurar_ejes(
            eje, "Validacion de planificaciones"
        )

        e = self.resumen

        cantidades = [
            e["planes_correctos"],
            e["planes_evaluados"]
            - e["planes_correctos"]
        ]

        self.dibujar_anillo(
            eje,
            cantidades,
            ["Correctos", "Incorrectos"],
            ["#2563eb", "#dc2626"]
        )

    def dibujar_anillo(
            self, eje, cantidades,
            etiquetas, colores):

        datos = [
            (cantidad, etiqueta, color)
            for cantidad, etiqueta, color
            in zip(cantidades, etiquetas, colores)
            if cantidad > 0
        ]

        if not datos:

            self.mostrar_sin_datos(eje)
            return

        valores, nombres, tonos = zip(*datos)

        eje.pie(
            valores,
            labels=nombres,
            colors=tonos,
            autopct="%1.1f%%",
            startangle=90,
            wedgeprops={
                "width": 0.32,
                "edgecolor": "#1e293b"
            },
            textprops={
                "color": "#e2e8f0",
                "fontsize": 9
            }
        )

        eje.text(
            0, 0,
            str(sum(valores)),
            color="#ffffff",
            fontsize=20,
            fontweight="bold",
            ha="center",
            va="center"
        )

    # ======================================
    # GRAFICA 3: DISTANCIAS
    # ======================================

    def grafica_distancias(self, eje, historial):

        self.configurar_ejes(
            eje,
            "Distancia planificada vs recorrida"
        )

        completados = [
            r for r in historial
            if r["estado"] == "COMPLETADO"
            and math.isfinite(
                r.get("costo_planificado",
                      r["costo_total"])
            )
        ]

        if not completados:

            self.mostrar_sin_datos(eje)
            return

        # Mostrar los ultimos 20 pedidos
        # para conservar legibilidad
        datos = completados[-20:]

        posiciones = list(range(len(datos)))

        planificadas = [
            r.get("costo_planificado",
                  r["costo_total"])
            for r in datos
        ]

        recorridas = [
            r["costo_total"]
            for r in datos
        ]

        eje.bar(
            [x - 0.2 for x in posiciones],
            planificadas,
            width=0.4,
            color="#64748b",
            label="Planificada"
        )

        eje.bar(
            [x + 0.2 for x in posiciones],
            recorridas,
            width=0.4,
            color="#60a5fa",
            label="Recorrida"
        )

        eje.set_xticks(posiciones)

        eje.set_xticklabels(
            [str(r["pedido"]) for r in datos],
            rotation=45
        )

        eje.set_xlabel(
            "Ultimos 20 pedidos comparables"
        )

        eje.set_ylabel("Metros equivalentes")

        eje.grid(
            axis="y",
            alpha=0.15
        )

        eje.legend(
            facecolor="#1e293b",
            labelcolor="#e2e8f0",
            fontsize=8
        )

    # ======================================
    # GRAFICA 4: TIEMPOS
    # ======================================

    def grafica_tiempos(self, eje, historial):

        self.configurar_ejes(
            eje,
            "Tiempo computacional de Dijkstra"
        )

        if not historial:

            self.mostrar_sin_datos(eje)
            return

        pedidos = [
            r["pedido"]
            for r in historial
        ]

        tiempos = [
            r["tiempo"] * 1000
            for r in historial
        ]

        eje.plot(
            pedidos,
            tiempos,
            color="#60a5fa",
            linewidth=1.3,
            marker="o" if len(pedidos) <= 50 else None,
            markersize=3,
            label="Tiempo por pedido"
        )

        eje.axhline(
            self.resumen["tiempo_promedio_ms"],
            color="#fbbf24",
            linestyle="--",
            linewidth=1.2,
            label="Promedio"
        )

        eje.set_xlabel("Numero de pedido")
        eje.set_ylabel("Milisegundos")

        eje.grid(alpha=0.15)

        eje.legend(
            facecolor="#1e293b",
            labelcolor="#e2e8f0",
            fontsize=8
        )

    # ======================================
    # EXPORTAR GRAFICAS
    # ======================================

    def exportar_graficas(self):

        if self.ventana.controlador.activo:
            return

        if not self.ventana.robot.historial:
            return

        directorio = (
            Path(__file__).resolve().parent
            / "resultados"
        )

        directorio.mkdir(
            parents=True,
            exist_ok=True
        )

        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar graficas",
            str(directorio / "estadisticas.png"),
            "Imagen PNG (*.png)"
        )

        if not ruta:
            return

        archivo = Path(ruta)

        if archivo.suffix.lower() != ".png":

            archivo = archivo.with_suffix(".png")

        try:

            self.actualizar()

            self.figura.savefig(
                archivo,
                dpi=300,
                facecolor=self.figura.get_facecolor(),
                bbox_inches="tight"
            )

            QMessageBox.information(
                self,
                "Exportacion completada",
                f"Graficas guardadas en:\n{archivo}"
            )

        except (OSError, ValueError) as error:

            QMessageBox.critical(
                self,
                "Error de exportacion",
                str(error)
            )
