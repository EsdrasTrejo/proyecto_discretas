
import csv


def cargar_pedidos(archivo):

    pedidos = []

    with open(archivo, "r", encoding="utf-8-sig") as file:

        lector = csv.reader(file, delimiter=";")

        for numero_linea, registro in enumerate(lector, start=1):

            if not registro or not any(c.strip() for c in registro):
                continue

            if len(registro) != 2:
                raise ValueError(
                    f"Pedido invalido en linea {numero_linea}"
                )

            origen = registro[0].strip()
            destino = registro[1].strip()

            pedidos.append((origen, destino))

    return pedidos
