# AGS para el surtido de una tienda de uniformes

[![CI](https://github.com/HFernandoCR/ags-surtido-uniformes/actions/workflows/ci.yml/badge.svg)](https://github.com/HFernandoCR/ags-surtido-uniformes/actions/workflows/ci.yml)

Algoritmo Genético Simple (AGS) que decide qué lotes de uniformes conviene comprar al proveedor
con el presupuesto de cada surtido. Los datos son de una tienda real de uniformes escolares en
la Central de Abastos de Oaxaca. Proyecto de Inteligencia Artificial (SCC-1012), Instituto
Tecnológico de Oaxaca, grupo 9SA.

Autores: Cruz Ruiz Hector Fernando y García Gallegos Eric.

## Problema

Toda la mercancía se compra al proveedor a precio de mayoreo, pero cada prenda se vende por dos
canales: al público (por pieza) o en pedidos de mayoreo. Como el presupuesto no alcanza para
todo, el problema es una mochila 0-1: cada lote se compra completo o no se compra, y se busca
la combinación de mayor ganancia sin pasar del presupuesto.

Con 5 prendas y 2 lotes por prenda hay 2^10 = 1,024 combinaciones.

## Modelo

- **Cromosoma:** 10 bits, 2 por prenda (lote para venta al público y lote para pedido de mayoreo).
- **Aptitud:** `f(x) = ganancia - lambda * max(0, costo - P)`. Puede ser negativa.
- **Parámetros:** P = $4,000, lambda = 100 (el valor crítico es 0.571), N = 20, 1000
  generaciones, mutación pm = 1/L.

| Prenda | Costo del lote | Ganancia al público | Ganancia en mayoreo |
|---|---|---|---|
| Suéter | $1,650 | $1,200 | $850 |
| Camisa | $500 | $650 | $350 |
| Falda tipo 1 | $2,000 | $1,050 | $800 |
| Falda tipo 2 | $1,700 | $900 | $650 |
| Falda tipo 3 | $1,350 | $700 | $250 |

Los lotes son de 10 piezas y los precios son el punto medio de los rangos que dio el dueño.

## Esquema del algoritmo

En cada generación:

1. Toda la población se empareja al azar (todos se cruzan).
2. Cruce de un punto, con k entre 1 y L-1.
3. Mutación por bit.
4. Se unen padres e hijos (2N individuos), se ordenan por aptitud y se quedan los N mejores.
   El orden es estable: en un empate gana el padre, y el mejor nunca se pierde.
5. Los sobrevivientes se renumeran.

No hay ruleta. Es la selección elitista entre generaciones del algoritmo CHC (Eshelman, 1991).

## Uso

Requiere Python 3. Solo la gráfica necesita `matplotlib` (`pip install matplotlib`).

```
python3 ags_surtido.py              # ejecuta el AGS, lo compara con el óptimo exacto y guarda la gráfica
python3 ags_surtido.py pruebas      # pruebas de cada fase (usan N = 4)
python3 ags_surtido.py validacion   # AGS contra óptimo exacto, voraz y búsqueda aleatoria
python3 ags_surtido.py barrido      # lo mismo para presupuestos de $1,500 a $4,000
python3 ags_surtido.py validacion 50   # con un segundo argumento se cambian las generaciones
```

Además:

```
python3 interfaz.py         # interfaz de escritorio: parámetros, surtido, comparación y gráfica
python3 visualizacion.py    # recorrido por etapas de cada generación, nodo por nodo (N de 4 a 8)
```

## Resultado

Con los parámetros anteriores el AGS llega a `1011000010` (generación 28): suéter, camisa y
falda tipo 3 para venta al público, y camisa para pedido de mayoreo. Cuesta $4,000 y deja una
ganancia de $2,900, igual al óptimo exacto.

## Validación

Se compara con el óptimo exacto (revisando todas las combinaciones), una heurística voraz
(mayor ganancia por peso invertido) y una búsqueda aleatoria con el mismo número de
evaluaciones. Son 30 ejecuciones con semillas 0 a 29.

**1000 generaciones (20,020 evaluaciones), P = $4,000:**

| Método | Media | Desv. | Peor | % óptimo | Óptimos |
|---|---|---|---|---|---|
| Voraz | 2900.0 | 0.0 | 2900 | 100.0 % | 30/30 |
| AGS | 2900.0 | 0.0 | 2900 | 100.0 % | 30/30 |
| Aleatoria | 2900.0 | 0.0 | 2900 | 100.0 % | 30/30 |

Con tantas evaluaciones sobre solo 1,024 combinaciones, la búsqueda aleatoria también llega al
óptimo. Para comparar la eficiencia se repite con **50 generaciones (1,020 evaluaciones)**:

| Método | Media | Desv. | Peor | % óptimo | Óptimos |
|---|---|---|---|---|---|
| Voraz | 2900.0 | 0.0 | 2900 | 100.0 % | 30/30 |
| AGS | 2890.0 | 37.4 | 2750 | 99.7 % | 28/30 |
| Aleatoria | 2840.0 | 91.7 | 2550 | 97.9 % | 20/30 |

**Barrido de 51 presupuestos ($1,500 a $4,000, paso de $50):**

| Método | 1000 gen.: óptimo | 1000 gen.: promedio | 50 gen.: óptimo | 50 gen.: promedio |
|---|---|---|---|---|
| Voraz | 31 de 51 presupuestos | 92.5 % | 31 de 51 presupuestos | 92.5 % |
| AGS | 100.0 % de las corridas | 100.0 % | 93.0 % de las corridas | 99.2 % |
| Aleatoria | 100.0 % de las corridas | 100.0 % | 61.2 % de las corridas | 94.6 % |

El voraz acierta en 31 presupuestos, pero en los otros 20 cae hasta 74.1 %. El AGS es el más
consistente: con 50 generaciones su peor promedio es 97.2 %.

![Comparación con 1000 generaciones](comparacion_1000_gen.png)
![Comparación con 50 generaciones](comparacion_50_gen.png)
![Convergencia del AGS](convergencia_tienda.png)

## Limitaciones

- La demanda por temporada no entra todavía en el modelo; cada lote es de 10 piezas y se supone
  que se vende completo.
- Solo hay datos de 5 prendas; el algoritmo no cambia al agregar más, solo crece el cromosoma.
- Separar la mercancía por canal de venta es una simplificación: en la realidad se vende
  conforme llegan los clientes.
- El resultado es una recomendación; la decisión de compra sigue siendo del dueño.

## Referencias

- Goldberg, D. E. (1989). *Genetic algorithms in search, optimization, and machine learning*. Addison-Wesley.
- Eshelman, L. J. (1991). The CHC adaptive search algorithm. En *Foundations of genetic algorithms*. Morgan Kaufmann.
- Michalewicz, Z. (1996). *Genetic algorithms + data structures = evolution programs*. Springer.
- Coello Coello, C. A. (2002). Theoretical and numerical constraint-handling techniques used with evolutionary algorithms. *Computer Methods in Applied Mechanics and Engineering*, 191(11-12).
