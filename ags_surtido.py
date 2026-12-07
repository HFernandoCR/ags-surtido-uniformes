"""
Algoritmo Genético Simple (AGS)
Apoyo a la decisión de compra de una tienda de uniformes (problema de la mochila 0-1):
qué lotes comprar al proveedor con el presupuesto de cada surtido.
Datos de la tienda "Uniformes JAEL", Central de Abastos, Oaxaca.

Uso:
    python3 ags_surtido.py             -> ejecuta el AGS, compara con el óptimo exacto y guarda la gráfica
    python3 ags_surtido.py pruebas     -> ejecuta las pruebas de cada fase
    python3 ags_surtido.py validacion  -> compara el AGS con otros métodos
    python3 ags_surtido.py barrido     -> compara los métodos en presupuestos de $1,500 a $4,000 y guarda la gráfica

Con un segundo argumento se cambia el número de generaciones, por ejemplo:
    python3 ags_surtido.py validacion 50
"""
import random
import sys
import itertools
import statistics


# 1. DATOS DEL PROBLEMA Y PARÁMETROS

# Toda la mercancía se compra al proveedor a precio de mayoreo (costo C).
# Cada prenda tiene dos lotes según su canal de venta:
#   venta al público (por pieza) o pedido de mayoreo (escuelas, revendedores).
# Lotes de 10 piezas; costos y precios son el punto medio de los rangos que dio el dueño.
# (nombre, costo C, ganancia G)
LOTES = [
    ("Suéter (venta al público)", 1650, 1200),
    ("Suéter (pedido de mayoreo)", 1650, 850),
    ("Camisa (venta al público)", 500, 650),
    ("Camisa (pedido de mayoreo)", 500, 350),
    ("Falda tipo 1 (venta al público)", 2000, 1050),
    ("Falda tipo 1 (pedido de mayoreo)", 2000, 800),
    ("Falda tipo 2 (venta al público)", 1700, 900),
    ("Falda tipo 2 (pedido de mayoreo)", 1700, 650),
    ("Falda tipo 3 (venta al público)", 1350, 700),
    ("Falda tipo 3 (pedido de mayoreo)", 1350, 250),
]

P = 4000       # presupuesto por surtido
LAMBDA = 100   # factor de penalización: por encima del valor crítico (0.571), 100 deja margen

# Parámetros
N = 20          # tamaño de la población (par)
GEN = 1000       # número de generaciones
L = len(LOTES)  # longitud del cromosoma
PM = 1/L        # probabilidad de mutación por bit


# 2. FUNCIONES DEL AGS

def costo_ganancia(x):
    """Suma el costo y la ganancia de los lotes cuyo bit vale 1."""
    costo = 0
    ganancia = 0
    for j in range(L):
        if x[j] == 1:
            costo = costo + LOTES[j][1]
            ganancia = ganancia + LOTES[j][2]
    return costo, ganancia

def aptitud(x):
    """f(x) = ganancia - LAMBDA * max(0, costo - P)"""
    costo, ganancia = costo_ganancia(x)
    exceso = max(0, costo - P)
    return ganancia - LAMBDA * exceso

def ganancia_factible(x):
    """Ganancia de x si cabe en el presupuesto; si se pasa, cuenta como 0."""
    costo, ganancia = costo_ganancia(x)
    if costo <= P:
        return ganancia
    return 0

def a_texto(x):
    """Convierte [1,0,1] en "101" para imprimir."""
    return "".join(str(b) for b in x)

def crear_poblacion():
    """Crea N cromosomas de L bits aleatorios."""
    poblacion = []
    for i in range(N):
        cromosoma = []
        for j in range(L):
            cromosoma.append(random.randint(0, 1))
        poblacion.append(cromosoma)
    return poblacion

def emparejar(poblacion):
    """Baraja una copia de la población y forma parejas (1,2), (3,4), ..."""
    mezcla = poblacion[:]
    random.shuffle(mezcla)
    parejas = []
    for i in range(0, N, 2):
        parejas.append((mezcla[i], mezcla[i+1]))
    return parejas

def cruzar(a, b, k=None):
    """Cruce de un punto: k entre 1 y L-1.
    Si no se da k, se elige al azar (k solo se pasa en las pruebas)."""
    if k is None:
        k = random.randint(1, L - 1)
    hijo1 = a[:k] + b[k:]
    hijo2 = b[:k] + a[k:]
    return hijo1, hijo2

def mutar(x):
    """Invierte cada bit con probabilidad PM. Regresa un cromosoma nuevo."""
    nuevo = []
    for bit in x:
        r = random.random()
        if r < PM:
            nuevo.append(1 - bit)
        else:
            nuevo.append(bit)
    return nuevo

def eliminar(union):
    """Ordena de mayor a menor aptitud y se queda con los N mejores.
    sorted es estable: en un empate queda primero el que iba antes (los padres)."""
    ordenada = sorted(union, key=aptitud, reverse=True)
    return ordenada[:N]

def optimo_exacto():
    """Revisa todas las combinaciones y regresa la mejor que cabe en P."""
    mejor = None
    mejor_ganancia = -1
    for combinacion in itertools.product([0, 1], repeat=L):
        x = list(combinacion)
        costo, ganancia = costo_ganancia(x)
        if costo <= P and ganancia > mejor_ganancia:
            mejor = x
            mejor_ganancia = ganancia
    return mejor, mejor_ganancia

def voraz():
    """Compra primero los lotes con mayor ganancia por peso invertido, mientras alcance P."""
    orden = sorted(range(L), key=lambda j: LOTES[j][2] / LOTES[j][1], reverse=True)
    x = [0] * L
    gastado = 0
    for j in orden:
        if gastado + LOTES[j][1] <= P:
            x[j] = 1
            gastado = gastado + LOTES[j][1]
    costo, ganancia = costo_ganancia(x)
    return x, ganancia

def busqueda_aleatoria(evaluaciones, semilla=None):
    """Prueba cromosomas al azar y se queda con el mejor que cabe en P."""
    random.seed(semilla)
    mejor = None
    mejor_ganancia = -1
    for i in range(evaluaciones):
        x = [random.randint(0, 1) for j in range(L)]
        costo, ganancia = costo_ganancia(x)
        if costo <= P and ganancia > mejor_ganancia:
            mejor = x
            mejor_ganancia = ganancia
    return mejor, mejor_ganancia


# 3. CICLO PRINCIPAL

def ags(semilla=None, mostrar=True):
    """Ejecuta el AGS. Regresa el historial: (generación, mejor aptitud, promedio, mejor cromosoma)."""
    if N % 2 != 0:
        sys.exit("Error: N debe ser par para formar parejas.")
    random.seed(semilla)
    poblacion = crear_poblacion()
    historial = []
    mejor_anterior = None

    for g in range(1, GEN + 1):
        # 1. Emparejar, cruzar y mutar a los hijos
        hijos = []
        for a, b in emparejar(poblacion):
            h1, h2 = cruzar(a, b)
            hijos.append(mutar(h1))
            hijos.append(mutar(h2))

        # 2. Unir (padres primero) y eliminar a los peores
        union = poblacion + hijos
        poblacion = eliminar(union)

        # 3. Renumerar: la posición en la lista es el nuevo número
        aptitudes = [aptitud(x) for x in poblacion]
        promedio = sum(aptitudes) / N
        historial.append((g, aptitudes[0], promedio, poblacion[0]))

        # Con muchas generaciones solo se imprime cuando mejora, cada 25 y la última
        if mostrar and (aptitudes[0] != mejor_anterior or g % 25 == 0 or g == GEN):
            print(f"Gen {g:3d} | mejor = {aptitudes[0]:5d} ({a_texto(poblacion[0])}) | promedio = {promedio:7.1f}")
        mejor_anterior = aptitudes[0]

    if not mostrar:
        return historial

    # Resultado
    mejor = poblacion[0]
    costo, ganancia = costo_ganancia(mejor)
    gen_mejor = next(h[0] for h in historial if h[1] == historial[-1][1])
    print("\nMejor surtido:", a_texto(mejor), f"(encontrado en la generación {gen_mejor})")
    for j in range(L):
        if mejor[j] == 1:
            print("  -", LOTES[j][0])
    print(f"Costo = {costo}  |  Ganancia = {ganancia}  |  Aptitud = {aptitud(mejor)}")
    print(f"Sobra del presupuesto: {P - costo}")

    return historial

def graficar(historial, archivo="convergencia_tienda.png"):
    """Guarda la gráfica de mejor aptitud y promedio por generación."""
    import matplotlib.pyplot as plt

    generaciones = [h[0] for h in historial]
    mejores = [h[1] for h in historial]
    promedios = [h[2] for h in historial]

    plt.figure(figsize=(8, 5))
    plt.plot(generaciones, mejores, linewidth=2, label="Mejor aptitud")
    plt.plot(generaciones, promedios, linewidth=1.5, label="Promedio")
    plt.xlabel("Generación")
    plt.ylabel("Aptitud")
    plt.title(f"Convergencia del AGS (N = {N}, {GEN} generaciones)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    if min(promedios) < 0:
        plt.ylim(0, max(mejores) * 1.15)
        plt.figtext(0.5, 0.01,
                "Promedios negativos de las primeras generaciones fuera de escala (penalización por exceder el presupuesto)",
                ha="center", fontsize=8)
    plt.savefig(archivo, dpi=150)
    print(f"\nGráfica guardada en {archivo}")


# 4. VALIDACIÓN: COMPARACIÓN CON OTROS MÉTODOS

def comparar(ejecuciones=30):
    """Corre el AGS y la búsqueda aleatoria con las mismas semillas y el mismo número de evaluaciones."""
    evaluaciones = N + GEN * N
    res_ags = []
    res_azar = []
    for semilla in range(ejecuciones):
        historial = ags(semilla=semilla, mostrar=False)
        res_ags.append(ganancia_factible(historial[-1][3]))
        x, ganancia = busqueda_aleatoria(evaluaciones, semilla=semilla)
        res_azar.append(ganancia)
    return res_ags, res_azar

def validacion(ejecuciones=30):
    """Tabla del AGS contra el óptimo exacto, la heurística voraz y la búsqueda aleatoria."""
    x, g = optimo_exacto()
    xv, gv = voraz()
    res_ags, res_azar = comparar(ejecuciones)
    evaluaciones = N + GEN * N

    print(f"Presupuesto: {P} | óptimo exacto: {a_texto(x)} con {g}")
    print(f"{ejecuciones} ejecuciones, semillas 0 a {ejecuciones - 1}, {evaluaciones} evaluaciones cada una\n")
    print(f"{'Método':<12}{'Media':>9}{'Desv.':>8}{'Peor':>7}{'% óptimo':>10}{'Óptimos':>9}")
    print(f"{'Voraz':<12}{gv:>9.1f}{0:>8.1f}{gv:>7}{100 * gv / g:>9.1f}%{(ejecuciones if gv == g else 0):>6}/{ejecuciones}")
    for nombre, res in [("AGS", res_ags), ("Aleatoria", res_azar)]:
        media = statistics.mean(res)
        desv = statistics.pstdev(res)
        exitos = res.count(g)
        print(f"{nombre:<12}{media:>9.1f}{desv:>8.1f}{min(res):>7}{100 * media / g:>9.1f}%{exitos:>6}/{ejecuciones}")

def barrido(p_min=1500, p_max=4000, paso=50, ejecuciones=30):
    """Compara voraz, AGS y búsqueda aleatoria en cada presupuesto del rango."""
    global P
    p_original = P
    filas = []
    for presupuesto in range(p_min, p_max + 1, paso):
        P = presupuesto
        x, g = optimo_exacto()
        xv, gv = voraz()
        res_ags, res_azar = comparar(ejecuciones)
        filas.append({
            "presupuesto": presupuesto,
            "optimo": g,
            "voraz": 100 * gv / g,
            "ags": 100 * statistics.mean(res_ags) / g,
            "azar": 100 * statistics.mean(res_azar) / g,
            "exitos_ags": res_ags.count(g),
            "exitos_azar": res_azar.count(g),
        })
    P = p_original
    return filas

def mostrar_barrido(filas, ejecuciones=30):
    """Imprime la tabla del barrido y su resumen."""
    print(f"{'Presupuesto':>11}{'Óptimo':>8}{'Voraz %':>9}{'AGS %':>8}{'Aleat. %':>10}{'AGS ópt.':>10}")
    for f in filas:
        print(f"{f['presupuesto']:>11}{f['optimo']:>8}{f['voraz']:>9.1f}{f['ags']:>8.1f}{f['azar']:>10.1f}{f['exitos_ags']:>7}/{ejecuciones}")
    total = len(filas) * ejecuciones
    voraz_ok = sum(1 for f in filas if f["voraz"] == 100)
    print(f"\nPresupuestos: {len(filas)} (de {filas[0]['presupuesto']} a {filas[-1]['presupuesto']})")
    print(f"Voraz:     llega al óptimo en {voraz_ok} de {len(filas)} presupuestos | promedio {statistics.mean(f['voraz'] for f in filas):.1f} % | peor {min(f['voraz'] for f in filas):.1f} %")
    print(f"AGS:       llega al óptimo en {100 * sum(f['exitos_ags'] for f in filas) / total:.1f} % de {total} ejecuciones | promedio {statistics.mean(f['ags'] for f in filas):.1f} % | peor promedio {min(f['ags'] for f in filas):.1f} %")
    print(f"Aleatoria: llega al óptimo en {100 * sum(f['exitos_azar'] for f in filas) / total:.1f} % de {total} ejecuciones | promedio {statistics.mean(f['azar'] for f in filas):.1f} % | peor promedio {min(f['azar'] for f in filas):.1f} %")

def graficar_barrido(filas, archivo="comparacion_presupuestos.png"):
    """Guarda la gráfica de % del óptimo por presupuesto para los tres métodos."""
    import matplotlib.pyplot as plt

    presupuestos = [f["presupuesto"] for f in filas]
    plt.figure(figsize=(9, 5))
    plt.plot(presupuestos, [f["ags"] for f in filas], marker="o", markersize=3, linewidth=2, label="AGS (promedio de 30 ejecuciones)")
    plt.plot(presupuestos, [f["voraz"] for f in filas], marker="o", markersize=3, color="gray", label="Voraz")
    plt.plot(presupuestos, [f["azar"] for f in filas], linestyle="--", color="silver", label="Búsqueda aleatoria (mismas evaluaciones)")
    plt.axhline(95, color="black", linestyle=":", linewidth=1, label="Supuesto 1: 95 % del óptimo")
    plt.xlabel("Presupuesto por surtido ($)")
    plt.ylabel("% del óptimo")
    plt.title("Ganancia de cada método como % del óptimo exacto")
    plt.ylim(70, 101)
    plt.grid(True, alpha=0.3)
    plt.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(archivo, dpi=150)
    print(f"\nGráfica guardada en {archivo}")


# 5. PRUEBAS DE CADA FASE
# Se ejecutan con: python3 ags_surtido.py pruebas
# Usan una población de 4 individuos para que la salida se pueda revisar a mano.

def prueba_1_datos():
    print("Lotes:", L, "| pm =", round(PM, 3), "| presupuesto =", P, "| lambda =", LAMBDA)

def prueba_2_aptitud():
    # Casos que se pueden comprobar con las tablas de lotes
    casos = [
        ("1011000010", "mejor surtido: cuesta justo P"),
        ("1100000000", "suéter en los dos canales: cabe"),
        ("0000000000", "no compra nada"),
        ("1111111111", "todos los lotes: se pasa del presupuesto"),
    ]
    for c, nota in casos:
        x = [int(b) for b in c]
        print(c, "-->", costo_ganancia(x), "aptitud =", aptitud(x), "|", nota)

def prueba_3_poblacion():
    random.seed(1)
    poblacion = crear_poblacion()
    for i in range(N):
        x = poblacion[i]
        print(f"I{i + 1} = {a_texto(x)} aptitud = {aptitud(x)}")

def prueba_4_emparejar():
    random.seed(1)
    poblacion = crear_poblacion()
    for i in range(N):
        print(f"I{i + 1} = {a_texto(poblacion[i])} aptitud = {aptitud(poblacion[i])}")
    print("\nParejas:")
    for a, b in emparejar(poblacion):
        print(a_texto(a), "x", a_texto(b))

def prueba_5_cruce():
    random.seed(1)
    poblacion = crear_poblacion()
    print("Cruce:")
    for a, b in emparejar(poblacion):
        k = random.randint(1, L - 1)
        h1, h2 = cruzar(a, b, k)
        print(f"Padres: {a_texto(a)} x {a_texto(b)}  |  k = {k}")
        print(f"  {a_texto(a[:k])} | {a_texto(a[k:])}")
        print(f"  {a_texto(b[:k])} | {a_texto(b[k:])}")
        print(f"Hijos:  {a_texto(h1)}  y  {a_texto(h2)}\n")

def prueba_6_mutacion():
    random.seed(1)
    poblacion = crear_poblacion()
    print("Mutación:")
    for a, b in emparejar(poblacion):
        h1, h2 = cruzar(a, b)
        for h in (h1, h2):
            m = mutar(h)
            marcas = "".join("^" if h[j] != m[j] else " " for j in range(L))
            print(f"Antes:   {a_texto(h)}")
            print(f"Después: {a_texto(m)}")
            print(f"         {marcas}\n")

def prueba_7_generacion():
    # Una generación completa: unir, eliminar y renumerar
    random.seed(1)
    poblacion = crear_poblacion()
    print("Padres:")
    for i in range(N):
        print(f"  I{i + 1} = {a_texto(poblacion[i])}  f = {aptitud(poblacion[i])}")

    hijos = []
    for a, b in emparejar(poblacion):
        h1, h2 = cruzar(a, b)
        hijos.append(mutar(h1))
        hijos.append(mutar(h2))

    print("Hijos:")
    for i in range(N):
        print(f"  H{i + 1} = {a_texto(hijos[i])}  f = {aptitud(hijos[i])}")

    union = poblacion + hijos
    poblacion = eliminar(union)

    print("Nueva población (renumerada):")
    for i in range(N):
        print(f"  I{i + 1} = {a_texto(poblacion[i])}  f = {aptitud(poblacion[i])}")

def pruebas():
    global N
    n_original = N
    N = 4
    fases = [
        ("Fase 1: datos y parámetros", prueba_1_datos),
        ("Fase 2: aptitud", prueba_2_aptitud),
        ("Fase 3: población inicial", prueba_3_poblacion),
        ("Fase 4: emparejamiento", prueba_4_emparejar),
        ("Fase 5: cruce de un punto", prueba_5_cruce),
        ("Fase 6: mutación", prueba_6_mutacion),
        ("Fase 7: unir, eliminar y renumerar", prueba_7_generacion),
    ]
    for titulo, prueba in fases:
        print("=" * 50)
        print(titulo)
        print("=" * 50)
        prueba()
        print()
    N = n_original


# 6. EJECUCIÓN

if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else ""
    if len(sys.argv) > 2:
        GEN = int(sys.argv[2])
    if modo == "pruebas":
        pruebas()
    elif modo == "validacion":
        validacion()
    elif modo == "barrido":
        filas = barrido()
        mostrar_barrido(filas)
        graficar_barrido(filas)
    elif modo == "":
        historial = ags(semilla=1)
        x, g = optimo_exacto()
        print(f"Óptimo exacto (revisando las {2 ** L} combinaciones): {a_texto(x)} con ganancia {g}")
        graficar(historial)
    else:
        print("Modo no reconocido. Usa: pruebas, validacion o barrido (o ninguno para ejecutar el AGS).")