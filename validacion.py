
import networkx as nx
import math

from dijkstra import dijkstra


class Validador:

    def __init__(self, almacen):
        self.almacen = almacen

        self.grafo_nx = nx.Graph()

        self.construir_grafo_networkx()

    def construir_grafo_networkx(self):
        self.grafo_nx.clear()

        # Agregar vertices habilitados
        for nodo in self.almacen.vertices:

            if self.almacen.disponibilidad[nodo]:
                self.grafo_nx.add_node(nodo)

        # Agregar conexiones transitables
        for arista, datos in self.almacen.conexiones.items():

            origen, destino = arista

            if not datos["disponible"]:
                continue

            if not self.almacen.disponibilidad[origen]:
                continue

            if not self.almacen.disponibilidad[destino]:
                continue

            self.grafo_nx.add_edge(
                origen,
                destino,
                weight=datos["peso"]
            )

    def validar_ruta(self, origen, destino, ruta, costo):

        if not ruta:
            return False

        if ruta[0] != origen:
            return False

        if ruta[-1] != destino:
            return False

        for nodo in ruta:

            if nodo not in self.almacen.grafo:
                return False

        costo_calculado = 0.0

        for i in range(len(ruta) - 1):

            actual = ruta[i]
            siguiente = ruta[i + 1]

            if siguiente not in self.almacen.grafo[actual]:
                return False

            peso = self.almacen.grafo[actual][siguiente]

            costo_calculado += peso

        return math.isclose(
            costo_calculado,
            costo,
            rel_tol=1e-9,
            abs_tol=1e-9
        )

    def validar_tramo(self, origen, destino, costo, ruta):

        # Obtener resultado de NetworkX
        try:

            costo_nx, ruta_nx = nx.single_source_dijkstra(
                self.grafo_nx,
                origen,
                target=destino,
                weight="weight"
            )

        except (nx.NetworkXNoPath, nx.NodeNotFound):

            costo_nx = math.inf
            ruta_nx = []

        # Caso 1: ambos algoritmos sin ruta
        if not ruta and not ruta_nx:

            correcto = costo == math.inf

            diferencia = 0.0 if correcto else math.inf

        # Caso 2: solamente uno encontro ruta
        elif not ruta or not ruta_nx:

            correcto = False

            diferencia = math.inf

        # Caso 3: ambos encontraron una ruta
        else:

            diferencia = abs(costo - costo_nx)

            distancia_correcta = math.isclose(
                costo,
                costo_nx,
                rel_tol=1e-9,
                abs_tol=1e-9
            )

            ruta_correcta = self.validar_ruta(
                origen,
                destino,
                ruta,
                costo
            )

            correcto = (
                distancia_correcta
                and ruta_correcta
            )

        return {
            "origen": origen,
            "destino": destino,
            "costo_propio": costo,
            "costo_networkx": costo_nx,
            "ruta_propia": ruta,
            "ruta_networkx": ruta_nx,
            "diferencia": diferencia,
            "correcto": correcto
        }

    def validar_pedido(self, resultado):


        logistica = self.validar_logistica(
            resultado
        )

        if resultado["estado"] == "PEDIDO_INVALIDO":

            return {
                "pedido": resultado["pedido"],

                "tramo1": {
                    "correcto": None
                },

                "tramo2": {
                    "correcto": None
                },

                "correcto": logistica["correcto"],

                "validacion_logistica": logistica,

                "evaluado_networkx": False,

                "planes_evaluados": 0
            }


        # Validar tramo de recogida
        tramo1 = self.validar_tramo(
            resultado["inicio"],
            resultado["origen"],
            resultado["costo_recogida"],
            resultado["ruta_recogida"]
        )

        # Validar tramo de entrega
        tramo2 = self.validar_tramo(
            resultado["origen"],
            resultado["destino"],
            resultado["costo_entrega"],
            resultado["ruta_entrega"]
        )

        # Comprobar si el estado del pedido es correcto
        existe_ruta = (
            bool(tramo1["ruta_networkx"])
            and bool(tramo2["ruta_networkx"])
        )

        if existe_ruta:

            estado_correcto = (
                resultado["estado"] == "COMPLETADO"
            )

            costo_correcto = math.isclose(
                resultado["costo_total"],
                tramo1["costo_networkx"]
                + tramo2["costo_networkx"],
                rel_tol=1e-9,
                abs_tol=1e-9
            )

            ruta_completa_correcta = (
                resultado["ruta_completa"]
                == resultado["ruta_recogida"]
                + resultado["ruta_entrega"][1:]
            )

        else:

            estado_correcto = (
                resultado["estado"] == "SIN_RUTA"
            )

            costo_correcto = (
                resultado["costo_total"] == math.inf
            )

            ruta_completa_correcta = (
                not resultado["ruta_completa"]
            )

        correcto = (
            tramo1["correcto"]
            and tramo2["correcto"]
            and estado_correcto
            and costo_correcto
            and ruta_completa_correcta
            and logistica["correcto"]
        )

        return {
            "pedido": resultado["pedido"],
            "tramo1": tramo1,
            "tramo2": tramo2,
            "correcto": correcto,
            "validacion_logistica": logistica,
            "evaluado_networkx": True,
        }

    def validar_pedidos(self, resultados):

        validaciones = []

        for resultado in resultados:

            validacion = self.validar_pedido(resultado)

            validaciones.append(validacion)

        return validaciones

    def validar_todos_los_pares(self):

        nodos = sorted(
            self.almacen.vertices,
            key=lambda nodo: int(nodo[2:])
        )

        total = 0
        correctos = 0

        errores = []

        for origen in nodos:

            for destino in nodos:

                costo, ruta = dijkstra(
                    self.almacen.grafo,
                    origen,
                    destino
                )

                resultado = self.validar_tramo(
                    origen,
                    destino,
                    costo,
                    ruta
                )

                total += 1

                if resultado["correcto"]:
                    correctos += 1

                else:
                    errores.append(resultado)

        return {
            "total": total,
            "correctos": correctos,
            "incorrectos": total - correctos,
            "errores": errores
        }



    def validar_logistica(self, resultado):

        origen = resultado["origen"]
        destino = resultado["destino"]

        tipo_origen = self.almacen.tipos.get(
            origen
        )

        tipo_destino = self.almacen.tipos.get(
            destino
        )

        # Reglas de referencia independientes
        permitido = (
            (
                tipo_origen == "RECEPCION"
                and tipo_destino == "ALMACENAMIENTO"
            )
            or
            (
                tipo_origen == "ALMACENAMIENTO"
                and tipo_destino == "DESPACHO"
            )
        )

        rechazado = (
            resultado["estado"]
            == "PEDIDO_INVALIDO"
        )

        correcto = (
            rechazado == (not permitido)
        )

        if rechazado:

            correcto = (
                correcto

                and not resultado["ruta_completa"]

                and resultado["tiempo"] == 0.0

                and math.isinf(
                    resultado["costo_total"]
                )
            )

        return {
            "permitido": permitido,
            "rechazado": rechazado,
            "correcto": correcto
        }

