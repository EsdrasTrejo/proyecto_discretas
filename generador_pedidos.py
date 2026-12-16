
import csv
import random

from pathlib import Path

from almacen import Almacen


class GeneradorPedidos:

    def __init__(self, almacen, semilla=None):

        self.almacen = almacen

        self.aleatorio = random.Random(semilla)

    def obtener_nodos_por_tipo(self, tipo):

        return sorted(
            [
                nodo
                for nodo in self.almacen.vertices

                if (
                    self.almacen.tipos[nodo] == tipo
                    and self.almacen.disponibilidad[nodo]
                )
            ],
            key=lambda nodo: int(nodo[2:])
        )

    def generar(self, cantidad):

        if cantidad <= 0:

            raise ValueError(
                "La cantidad debe ser positiva"
            )

        recepcion = self.obtener_nodos_por_tipo(
            "RECEPCION"
        )

        almacenamiento = self.obtener_nodos_por_tipo(
            "ALMACENAMIENTO"
        )

        despacho = self.obtener_nodos_por_tipo(
            "DESPACHO"
        )

        if not (
            recepcion
            and almacenamiento
            and despacho
        ):

            raise ValueError(
                "No existen suficientes nodos "
                "logisticos habilitados"
            )

        pedidos = []

        while len(pedidos) < cantidad:

            origen = self.aleatorio.choice(
                recepcion
            )

            rack = self.aleatorio.choice(
                almacenamiento
            )

            destino = self.aleatorio.choice(
                despacho
            )

            # Entrada de mercancia
            self.almacen.validar_pedido(
                origen, rack
            )

            pedidos.append(
                (origen, rack)
            )

            # Salida de la misma posicion
            if len(pedidos) < cantidad:

                self.almacen.validar_pedido(
                    rack, destino
                )

                pedidos.append(
                    (rack, destino)
                )

        return pedidos

    def guardar(self, archivo, pedidos):

        archivo = Path(archivo)

        archivo.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            archivo,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            escritor = csv.writer(
                file,
                delimiter=";"
            )

            escritor.writerows(pedidos)

        return archivo


def main():

    base = Path(__file__).resolve().parent

    datos = base / "datos_v2"

    almacen = Almacen()

    almacen.cargar_nodos(
        datos / "nodos.csv"
    )

    almacen.cargar_conexiones(
        datos / "conexiones.csv"
    )

    cantidades = [10, 100, 500, 1000]

    for cantidad in cantidades:

        generador = GeneradorPedidos(
            almacen,
            semilla=42
        )

        pedidos = generador.generar(
            cantidad
        )

        archivo = generador.guardar(
            datos / f"pedidos_{cantidad}.csv",
            pedidos
        )

        print(
            f"Generados {cantidad} pedidos: "
            f"{archivo.name}"
        )


if __name__ == "__main__":
    main()
