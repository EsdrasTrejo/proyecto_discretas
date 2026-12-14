
import heapq
import math


def dijkstra(grafo, origen, destino):

    # Validar que los nodos sean transitables
    if origen not in grafo:
        return math.inf, []

    if destino not in grafo:
        return math.inf, []

    # Inicializar distancias
    distancias = {
        nodo: math.inf
        for nodo in grafo
    }

    distancias[origen] = 0.0

    # Estructuras auxiliares
    predecesores = {}
    visitados = set()

    cola = [(0.0, origen)]

    # Ciclo principal de Dijkstra
    while cola:

        distancia_actual, actual = heapq.heappop(cola)

        if actual in visitados:
            continue

        visitados.add(actual)

        # Finalizar al encontrar el destino
        if actual == destino:
            break

        # Explorar vecinos
        for vecino, peso in grafo[actual].items():

            if vecino in visitados:
                continue

            nueva_distancia = distancia_actual + peso

            # Relajacion de aristas
            if nueva_distancia < distancias[vecino]:

                distancias[vecino] = nueva_distancia

                predecesores[vecino] = actual

                heapq.heappush(
                    cola,
                    (nueva_distancia, vecino)
                )

    # Comprobar si existe una ruta
    if destino not in visitados:
        return math.inf, []

    # Reconstruir la ruta
    ruta = []
    actual = destino

    while actual != origen:

        ruta.append(actual)

        actual = predecesores[actual]

    ruta.append(origen)

    ruta.reverse()

    return distancias[destino], ruta
