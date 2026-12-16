from pathlib import Path
from collections import Counter
import csv
from almacen import Almacen

base = Path(__file__).resolve().parent / 'datos_v2'
a = Almacen()
a.cargar_nodos(base / 'nodos.csv')
a.cargar_conexiones(base / 'conexiones.csv')
a.mostrar_informacion()
print(Counter(a.tipos.values()))
assert len(a.vertices) == 150 and len(a.grafo) == 147
assert sum(map(len, a.grafo.values())) // 2 == 193
visitados = set()
pendientes = ['#v28']
while pendientes:
    n = pendientes.pop()
    if n not in visitados:
        visitados.add(n)
        pendientes.extend(a.grafo[n])
assert visitados == set(a.grafo)
with open(base / 'pedidos.csv', encoding='utf-8-sig', newline='') as f:
    pedidos = list(csv.reader(f, delimiter=';'))
for u,v in pedidos:
    assert a.validar_pedido(u,v)
assert a.puede_recoger('#v16') and a.puede_entregar('#v16')
assert not a.puede_recoger('#v7') and not a.puede_entregar('#v7')
for u,v in [('#v145','#v7'),('#v7','#v141'),('#v16','#v25')]:
    try:
        a.validar_pedido(u,v)
    except ValueError:
        pass
    else:
        raise AssertionError('Pedido invalido aceptado')
original = {n: vecinos.copy() for n, vecinos in a.grafo.items()}
assert a.bloquear_nodo('#v16')
assert '#v16' not in a.grafo
assert a.validar_pedido('#v145','#v16') # Permiso independiente de disponibilidad
assert not a.bloquear_nodo('#v16')
assert a.habilitar_nodo('#v16')
assert a.grafo == original
u,v = next(iter(a.conexiones))
peso = a.conexiones[(u,v)]['peso']
assert a.bloquear_conexion(u,v)
assert v not in a.grafo[u]
assert a.habilitar_conexion(u,v)
assert a.cambiar_peso(u,v,peso+1)
assert a.grafo[u][v] == peso+1
assert a.restablecer()
assert a.grafo == original
assert a.version_red == 6
print(f'Pedidos validos: {len(pedidos)}')
print('TODAS LAS PRUEBAS CORRECTAS')
