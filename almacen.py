import csv
import math
import re
from copy import deepcopy


class Almacen:
    TIPOS = {'TRANSITO', 'ALMACENAMIENTO', 'RECEPCION', 'DESPACHO', 'RESTRINGIDO'}
    OPERACIONES = {('RECEPCION', 'ALMACENAMIENTO'), ('ALMACENAMIENTO', 'DESPACHO')}

    def __init__(self):
        self.vertices = set()
        self.disponibilidad = {}
        self.posiciones = {}
        self.tipos = {}
        self.conexiones = {}
        self.grafo = {}
        self.version_red = 0
        self.historial_actualizaciones = []
        self.nodos_permanentes = set()
        self._estado_inicial = None

    @staticmethod
    def _leer(archivo, campos):
        with open(archivo, encoding='utf-8-sig', newline='') as f:
            lector = csv.DictReader(f, delimiter=';')
            if not lector.fieldnames or not set(campos).issubset(lector.fieldnames):
                raise ValueError(f'Encabezados incorrectos: {archivo}')
            for fila in lector:
                if None in fila or any(fila.get(c) is None for c in campos):
                    raise ValueError(f'Fila incorrecta: {lector.line_num}')
                yield {c: fila[c].strip() for c in campos}

    @staticmethod
    def _bit(valor):
        if valor not in ('0', '1'):
            raise ValueError('Disponibilidad debe ser 0 o 1')
        return valor == '1'

    @staticmethod
    def _peso(valor):
        peso = float(valor)
        if not math.isfinite(peso) or peso <= 0:
            raise ValueError('Peso positivo y finito requerido')
        return peso

    def cargar_nodos(self, archivo):
        if self.vertices:
            raise ValueError('Usa una instancia nueva para cargar otra topologia')
        tipos, posiciones, disponibilidad = {}, {}, {}
        for r in self._leer(archivo, ('nodo', 'disponible', 'x', 'y', 'tipo')):
            n, tipo = r['nodo'], r['tipo']
            if not re.fullmatch(r'#v[1-9][0-9]*', n) or n in tipos:
                raise ValueError(f'Nodo invalido o duplicado: {n}')
            if tipo not in self.TIPOS:
                raise ValueError(f'Tipo desconocido: {tipo}')
            a = self._bit(r['disponible'])
            if tipo == 'RESTRINGIDO' and a:
                raise ValueError(f'Nodo restringido habilitado: {n}')
            x, y = float(r['x']), float(r['y'])
            if not all(math.isfinite(v) for v in (x, y)):
                raise ValueError(f'Coordenadas invalidas: {n}')
            tipos[n], posiciones[n], disponibilidad[n] = tipo, (x, y), a
        if not tipos:
            raise ValueError('No existen nodos')
        self.vertices = set(tipos)
        self.tipos, self.posiciones, self.disponibilidad = tipos, posiciones, disponibilidad
        self.nodos_permanentes = {n for n in tipos if tipos[n] == 'RESTRINGIDO'}
        self.construir_grafo()

    def cargar_conexiones(self, archivo):
        if not self.vertices or self._estado_inicial is not None:
            raise ValueError('Carga nodos primero; usa otra instancia para recargar')
        conexiones = {}
        for r in self._leer(archivo, ('origen', 'destino', 'peso', 'disponible')):
            u, v = r['origen'], r['destino']
            self._comprobar_nodo(u)
            self._comprobar_nodo(v)
            e = tuple(sorted((u, v)))
            if u == v or e in conexiones:
                raise ValueError(f'Lazo o conexion duplicada: {e}')
            if u in self.nodos_permanentes or v in self.nodos_permanentes:
                raise ValueError(f'Conexion con nodo restringido: {e}')
            conexiones[e] = {'peso': self._peso(r['peso']), 'disponible': self._bit(r['disponible'])}
        self.conexiones = conexiones
        self.construir_grafo()
        self._estado_inicial = deepcopy((self.disponibilidad, self.conexiones))

    def _comprobar_nodo(self, nodo):
        if nodo not in self.vertices:
            raise ValueError(f'Nodo inexistente: {nodo}')

    def obtener_posicion(self, nodo):
        self._comprobar_nodo(nodo)
        return self.posiciones[nodo]

    def obtener_tipo(self, nodo):
        self._comprobar_nodo(nodo)
        return self.tipos[nodo]

    def puede_recoger(self, nodo):
        return self.tipos.get(nodo) in ('RECEPCION', 'ALMACENAMIENTO')

    def puede_entregar(self, nodo):
        return self.tipos.get(nodo) in ('ALMACENAMIENTO', 'DESPACHO')

    def validar_pedido(self, origen, destino):
        self._comprobar_nodo(origen)
        self._comprobar_nodo(destino)
        if (self.tipos[origen], self.tipos[destino]) not in self.OPERACIONES:
            raise ValueError(f'Pedido no autorizado: {origen} -> {destino}')
        return True

    def construir_grafo(self):
        self.grafo = {n: {} for n in self.vertices if self.disponibilidad[n]}
        for (u, v), datos in self.conexiones.items():
            if datos['disponible'] and u in self.grafo and v in self.grafo:
                self.grafo[u][v] = datos['peso']
                self.grafo[v][u] = datos['peso']

    def _registrar(self, operacion, nodo1=None, nodo2=None, peso=None):
        self.construir_grafo()
        self.version_red += 1
        self.historial_actualizaciones.append(dict(version=self.version_red, operacion=operacion, nodo1=nodo1, nodo2=nodo2, peso=peso))
        return True

    def bloquear_nodo(self, nodo):
        self._comprobar_nodo(nodo)
        if not self.disponibilidad[nodo]:
            return False
        self.disponibilidad[nodo] = False
        return self._registrar('BLOQUEAR_NODO', nodo)

    def habilitar_nodo(self, nodo):
        self._comprobar_nodo(nodo)
        if nodo in self.nodos_permanentes:
            raise ValueError('Obstaculo permanente')
        if self.disponibilidad[nodo]:
            return False
        self.disponibilidad[nodo] = True
        return self._registrar('HABILITAR_NODO', nodo)

    def _arista(self, origen, destino):
        e = tuple(sorted((origen, destino)))
        if e not in self.conexiones:
            raise ValueError(f'Conexion inexistente: {e}')
        return e

    def bloquear_conexion(self, origen, destino):
        e = self._arista(origen, destino)
        if not self.conexiones[e]['disponible']:
            return False
        self.conexiones[e]['disponible'] = False
        return self._registrar('BLOQUEAR_CONEXION', *e)

    def habilitar_conexion(self, origen, destino):
        e = self._arista(origen, destino)
        if self.conexiones[e]['disponible']:
            return False
        self.conexiones[e]['disponible'] = True
        return self._registrar('HABILITAR_CONEXION', *e)

    def cambiar_peso(self, origen, destino, peso):
        e = self._arista(origen, destino)
        peso = self._peso(peso)
        if self.conexiones[e]['peso'] == peso:
            return False
        self.conexiones[e]['peso'] = peso
        return self._registrar('CAMBIAR_PESO', *e, peso=peso)

    def restablecer(self):
        if self._estado_inicial is None:
            raise ValueError('No existe configuracion inicial')
        if (self.disponibilidad, self.conexiones) == self._estado_inicial:
            return False
        self.disponibilidad, self.conexiones = deepcopy(self._estado_inicial)
        return self._registrar('RESTABLECER_ALMACEN')

    def restablecer_red(self):
        return self.restablecer()

    def mostrar_informacion(self):
        print(f'Vertices: {len(self.vertices)}')
        print(f'Habilitados: {len(self.grafo)}')
        print(f'Bloqueados: {len(self.vertices) - len(self.grafo)}')
        print(f'Conexiones registradas: {len(self.conexiones)}')
        print(f'Aristas transitables: {sum(map(len, self.grafo.values())) // 2}')
        print(f'Version de red: {self.version_red}')
