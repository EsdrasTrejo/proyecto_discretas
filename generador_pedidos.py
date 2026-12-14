
import csv
import random

from pathlib import Path
from almacen import Almacen


def generar_pedidos(cantidad, nodos, archivo, semilla=42):

    if cantidad < 0:
        raise ValueError("Cantidad invalida")

    if len(nodos) < 2:
        raise ValueError(
            "Se necesitan al menos dos nodos"
        )

    generador = random.Random(semilla)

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

        for _ in range(cantidad):

            origen, destino = generador.sample(
                nodos,
                2
            )

            escritor.writerow([
                origen,
                destino
            ])


def main():

    base = Path(__file__).resolve().parent

    almacen = Almacen(8, 9)

    almacen.cargar_nodos(
        base / "datos" / "nodos.csv"
    )

    nodos_habilitados = sorted(
        nodo
        for nodo in almacen.vertices
        if almacen.disponibilidad[nodo]
    )

    cantidades = [10, 100, 500, 1000]

    for cantidad in cantidades:

        archivo = (
            base / "datos"
            / f"pedidos_{cantidad}.csv"
        )

        generar_pedidos(
            cantidad,
            nodos_habilitados,
            archivo
        )

        print(
            f"Archivo generado: {archivo.name}"
        )


if __name__ == "__main__":
    main()
