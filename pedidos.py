
import re
import csv


def cargar_pedidos(archivo):

    pedidos = []

    with open(
        archivo,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        lector = csv.reader(
            file,
            delimiter=";"
        )

        for numero, fila in enumerate(
                lector, start=1):

            # Ignorar filas vacias
            if not fila or not any(
                campo.strip() for campo in fila
            ):
                continue

            if len(fila) != 2:

                raise ValueError(
                    f"Linea {numero}: "
                    "se requieren dos vertices"
                )

            origen = fila[0].strip()
            destino = fila[1].strip()

            for nodo in (origen, destino):

                if not re.fullmatch(
                    r"#v[1-9][0-9]*", nodo
                ):

                    raise ValueError(
                        f"Linea {numero}: "
                        f"identificador invalido {nodo}"
                    )

            pedidos.append(
                (origen, destino)
            )

    return pedidos

