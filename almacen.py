
import csv
import math
from copy import deepcopy


class Almacen:

    def __init__(self, filas=8, columnas=9):
        self.filas = filas
        self.columnas = columnas

        self.vertices = set()
        self.disponibilidad = {}
        self.conexiones = {}
        self.grafo = {}
        self.posiciones = {}
        # Configuracion original del almacen
        self.disponibilidad_original = {}
        self.conexiones_originales = {}

        # Obstaculos permanentes
        self.bloqueados_fijos = set()

        # Historial de modificaciones
        self.historial_actualizaciones = []

        # Version de la red
        self.version_red = 0

        self.generar_vertices()

    def generar_vertices(self):
        total = self.filas * self.columnas

        for i in range(1, total + 1):
            nodo = f"#v{i}"

            self.vertices.add(nodo)
            self.disponibilidad[nodo] = False

    def obtener_coordenadas(self, nodo):
        if nodo not in self.vertices:
            raise ValueError("El nodo no existe")

        numero = int(nodo[2:])

        fila = (numero - 1) // self.columnas + 1
        columna = (numero - 1) % self.columnas + 1

        return fila, columna


    def cargar_nodos(self, archivo):
        with open(archivo, "r", encoding="utf-8-sig") as file:

            lector = csv.DictReader(
                (linea for linea in file if linea.strip()),
                delimiter=";"
            )

            encabezados = [
                "nodo", "disponible", "x", "y"
            ]

            if lector.fieldnames != encabezados:
                raise ValueError(
                    f"Encabezados incorrectos: {lector.fieldnames}"
                )

            for registro in lector:
                nodo = registro["nodo"].strip()
                estado = int(registro["disponible"])

                x = int(registro["x"])
                y = int(registro["y"])

                if nodo not in self.vertices:
                    raise ValueError(f"Nodo inexistente: {nodo}")

                if estado not in (0, 1):
                    raise ValueError(f"Estado invalido: {nodo}")

                if not (0 <= x < 1152 and 0 <= y < 864):
                    raise ValueError(
                        f"Coordenadas fuera del plano: {nodo}"
                    )

                self.disponibilidad[nodo] = estado == 1

                self.posiciones[nodo] = (x, y)


    def cargar_conexiones(self, archivo):
        with open(archivo, "r", encoding="utf-8-sig") as file:

            lector = csv.DictReader(file, delimiter=";")

            for registro in lector:
                origen = registro["origen"].strip()
                destino = registro["destino"].strip()
                peso = float(registro["peso"])
                estado = int(registro["disponible"])

                if origen not in self.vertices:
                    raise ValueError(f"Nodo inexistente: {origen}")

                if destino not in self.vertices:
                    raise ValueError(f"Nodo inexistente: {destino}")

                if origen == destino:
                    raise ValueError("No se permiten lazos")

                if not math.isfinite(peso) or peso <= 0:
                    raise ValueError("El peso debe ser positivo y finito")

                if estado not in (0, 1):
                    raise ValueError("Disponibilidad invalida")

                f1, c1 = self.obtener_coordenadas(origen)
                f2, c2 = self.obtener_coordenadas(destino)

                if abs(f1 - f2) + abs(c1 - c2) != 1:
                    raise ValueError("Los nodos no son adyacentes")

                arista = tuple(sorted((origen, destino)))

                self.conexiones[arista] = {
                    "peso": peso,
                    "disponible": estado == 1
                }

    def construir_grafo(self):
        self.grafo = {
            nodo: {}
            for nodo in self.vertices
            if self.disponibilidad[nodo]
        }

        for arista, datos in self.conexiones.items():
            origen, destino = arista

            if not datos["disponible"]:
                continue

            if not self.disponibilidad[origen]:
                continue

            if not self.disponibilidad[destino]:
                continue

            peso = datos["peso"]

            self.grafo[origen][destino] = peso
            self.grafo[destino][origen] = peso

    def mostrar_informacion(self):
        habilitados = sum(self.disponibilidad.values())

        bloqueados = len(self.vertices) - habilitados

        total_aristas = sum(
            len(vecinos)
            for vecinos in self.grafo.values()
        ) // 2

        print("\nINFORMACION DEL ALMACEN")
        print("-" * 35)

        print(f"Filas: {self.filas}")
        print(f"Columnas: {self.columnas}")
        print(f"Vertices: {len(self.vertices)}")
        print(f"Habilitados: {habilitados}")
        print(f"Bloqueados: {bloqueados}")
        print(f"Conexiones registradas: {len(self.conexiones)}")
        print(f"Aristas transitables: {total_aristas}")


    def obtener_posicion(self, nodo):

        if nodo not in self.posiciones:
            raise ValueError(
                f"El nodo {nodo} no tiene posicion asignada"
            )

        return self.posiciones[nodo]

    def guardar_estado_original(self):

        self.disponibilidad_original = (
            self.disponibilidad.copy()
        )

        self.conexiones_originales = deepcopy(
            self.conexiones
        )

        self.bloqueados_fijos = {
            nodo
            for nodo in self.vertices
            if not self.disponibilidad[nodo]
        }

        self.historial_actualizaciones.clear()

        self.version_red = 0



    def validar_nodo(self, nodo):

        if nodo not in self.vertices:

            raise ValueError(
                f"El nodo {nodo} no existe"
            )


    def obtener_arista(self, origen, destino):

        self.validar_nodo(origen)
        self.validar_nodo(destino)

        arista = tuple(
            sorted((origen, destino))
        )

        if arista not in self.conexiones:

            raise ValueError(
                f"No existe la conexion "
                f"{origen} -> {destino}"
            )

        return arista

    def registrar_actualizacion(
            self, operacion, nodo1,
            nodo2=None, peso=None):

        self.version_red += 1

        registro = {
            "version": self.version_red,
            "operacion": operacion,
            "nodo1": nodo1,
            "nodo2": nodo2,
            "peso": peso
        }

        self.historial_actualizaciones.append(
            registro
        )

        self.construir_grafo()

    def bloquear_nodo(self, nodo):

        self.validar_nodo(nodo)

        if not self.disponibilidad[nodo]:
            return False

        self.disponibilidad[nodo] = False

        self.registrar_actualizacion(
            "BLOQUEAR_NODO",
            nodo
        )

        return True

    def habilitar_nodo(self, nodo):

        self.validar_nodo(nodo)

        if nodo in self.bloqueados_fijos:

            raise ValueError(
                f"El nodo {nodo} es un "
                f"obstaculo permanente"
            )

        if self.disponibilidad[nodo]:
            return False

        self.disponibilidad[nodo] = True

        self.registrar_actualizacion(
            "HABILITAR_NODO",
            nodo
        )

        return True

    def bloquear_conexion(self, origen, destino):

        arista = self.obtener_arista(
            origen, destino
        )

        if not self.conexiones[arista]["disponible"]:
            return False

        self.conexiones[arista]["disponible"] = False

        self.registrar_actualizacion(
            "BLOQUEAR_CONEXION",
            origen,
            destino
        )

        return True

    def habilitar_conexion(self, origen, destino):

        arista = self.obtener_arista(
            origen, destino
        )

        if not self.conexiones_originales[arista]["disponible"]:

            raise ValueError(
                "La conexion no estaba habilitada "
                "en la configuracion original"
            )

        if self.conexiones[arista]["disponible"]:
            return False

        self.conexiones[arista]["disponible"] = True

        self.registrar_actualizacion(
            "HABILITAR_CONEXION",
            origen,
            destino
        )

        return True

    def cambiar_peso(self, origen, destino, peso):

        arista = self.obtener_arista(
            origen, destino
        )

        peso = float(peso)

        if not math.isfinite(peso) or peso <= 0:

            raise ValueError(
                "El peso debe ser positivo y finito"
            )

        if self.conexiones[arista]["peso"] == peso:
            return False

        self.conexiones[arista]["peso"] = peso

        self.registrar_actualizacion(
            "CAMBIAR_PESO",
            origen,
            destino,
            peso
        )

        return True

    def restablecer_almacen(self):

        if not self.disponibilidad_original:

            raise ValueError(
                "No se ha guardado el estado original"
            )

        self.disponibilidad = (
            self.disponibilidad_original.copy()
        )

        self.conexiones = deepcopy(
            self.conexiones_originales
        )

        self.registrar_actualizacion(
            "RESTABLECER_ALMACEN",
            None
        )

    def aplicar_actualizacion(
            self, operacion, nodo1="",
            nodo2="", peso=""):

        operacion = operacion.strip().upper()

        if operacion == "BLOQUEAR_NODO":

            return self.bloquear_nodo(nodo1)

        elif operacion == "HABILITAR_NODO":

            return self.habilitar_nodo(nodo1)

        elif operacion == "BLOQUEAR_CONEXION":

            return self.bloquear_conexion(
                nodo1, nodo2
            )

        elif operacion == "HABILITAR_CONEXION":

            return self.habilitar_conexion(
                nodo1, nodo2
            )

        elif operacion == "CAMBIAR_PESO":

            return self.cambiar_peso(
                nodo1, nodo2, peso
            )

        elif operacion == "RESTABLECER_ALMACEN":

            self.restablecer_almacen()

            return True

        else:

            raise ValueError(
                f"Operacion desconocida: {operacion}"
            )


    def cargar_actualizaciones(self, archivo):

        resultados = []

        with open(
                archivo, "r",
                encoding="utf-8-sig"
        ) as file:

            lector = csv.DictReader(
                (linea for linea in file if linea.strip()),
                delimiter=";"
            )

            encabezados = [
                "operacion",
                "nodo1",
                "nodo2",
                "peso"
            ]

            if lector.fieldnames != encabezados:

                raise ValueError(
                    "Encabezados incorrectos en "
                    "actualizaciones.csv"
                )

            for numero, registro in enumerate(
                    lector, start=1):

                operacion = registro["operacion"]

                try:

                    if any(
                        registro[campo] is None
                        for campo in encabezados
                    ) or None in registro:

                        raise ValueError(
                            "Cantidad de columnas incorrecta"
                        )

                    nodo1 = registro["nodo1"].strip()
                    nodo2 = registro["nodo2"].strip()
                    peso = registro["peso"].strip()

                    cambio = self.aplicar_actualizacion(
                        operacion,
                        nodo1,
                        nodo2,
                        peso
                    )

                    estado = (
                        "APLICADA"
                        if cambio
                        else "SIN_CAMBIOS"
                    )

                    mensaje = ""

                except ValueError as error:

                    estado = "RECHAZADA"

                    mensaje = str(error)

                resultados.append({
                    "instruccion": numero,
                    "operacion": operacion,
                    "estado": estado,
                    "mensaje": mensaje,
                    "version": self.version_red
                })

        return resultados

    def mostrar_actualizaciones(self):

        print("\nHISTORIAL DE ACTUALIZACIONES")
        print("=" * 45)

        for registro in self.historial_actualizaciones:

            print(
                f"Version: {registro['version']} | "
                f"Operacion: {registro['operacion']} | "
                f"Nodo 1: {registro['nodo1']} | "
                f"Nodo 2: {registro['nodo2']} | "
                f"Peso: {registro['peso']}"
            )

        print(
            f"\nVersion actual de la red: "
            f"{self.version_red}"
        )

