import math
import statistics
import threading
import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont

# Se importa el módulo completo para poder asignar sus variables globales
import ags_surtido as ags

# Colores de la gráfica y del texto de advertencia
COLOR_MEJOR = "#1f6feb"
COLOR_PROMEDIO = "#e8590c"
COLOR_ERROR = "#c92a2a"

# Valores de la tienda: se guardan al importar, antes de que aplicar_parametros los modifique
P_TIENDA = ags.P
N_TIENDA = ags.N
GEN_TIENDA = ags.GEN
LAMBDA_TIENDA = ags.LAMBDA
SEMILLA_TIENDA = 1

AVISO_LENTO = "Con tantas generaciones la comparación puede tardar más de un minuto."
GEN_LENTA = 2000

MARGEN = 8
EJECUCIONES = 30
FILAS_SURTIDO = 7
ALTO_MINIMO_GRAFICA = 250


# 1. LECTURA Y VALIDACIÓN DE DATOS

def leer_entero(texto, nombre, minimo=None):
    """Convierte el texto a entero o lanza ValueError con un mensaje claro."""
    try:
        valor = int(texto.strip())
    except ValueError:
        raise ValueError(f"{nombre} debe ser un número entero.")
    if minimo is not None and valor < minimo:
        raise ValueError(f"{nombre} debe ser mayor o igual a {minimo}.")
    return valor


def leer_parametros(campos):
    """Valida los campos de parámetros y los regresa en un diccionario."""
    presupuesto = leer_entero(campos["P"], "El presupuesto", 1)

    try:
        lam = float(campos["lambda"].strip())
    except ValueError:
        raise ValueError("Lambda debe ser un número.")
    if lam <= 0:
        raise ValueError("Lambda debe ser mayor que 0.")
    if lam == int(lam):
        lam = int(lam)

    n = leer_entero(campos["N"], "El tamaño de población N")
    if n <= 0 or n % 2 != 0:
        raise ValueError("N debe ser par y mayor que 0 (se forman parejas).")

    generaciones = leer_entero(campos["GEN"], "El número de generaciones", 1)

    texto_semilla = campos["semilla"].strip()
    semilla = leer_entero(texto_semilla, "La semilla") if texto_semilla else None

    return {
        "P": presupuesto,
        "LAMBDA": lam,
        "N": n,
        "GEN": generaciones,
        "semilla": semilla,
    }


# 2. CONEXIÓN CON ags_surtido.py

def aplicar_parametros(parametros):
    """Asigna los parámetros editados a las variables globales del módulo."""
    ags.P = parametros["P"]
    ags.LAMBDA = parametros["LAMBDA"]
    ags.N = parametros["N"]
    ags.GEN = parametros["GEN"]


def porcentaje(ganancia, optimo):
    """Ganancia como porcentaje del óptimo (100 si el óptimo es 0)."""
    if optimo == 0:
        return 100.0
    return 100 * ganancia / optimo


def generacion_del_mejor(historial):
    """Primera generación en que apareció la mejor aptitud final."""
    return next(h[0] for h in historial if h[1] == historial[-1][1])


def calcular_comparacion(ejecuciones):
    """Voraz, AGS y búsqueda aleatoria contra el óptimo exacto.
    Regresa una lista de filas de texto: método, media, desv., peor, % óptimo, óptimos."""
    x, optimo = ags.optimo_exacto()
    xv, ganancia_voraz = ags.voraz()
    res_ags, res_azar = ags.comparar(ejecuciones)

    veces_voraz = ejecuciones if ganancia_voraz == optimo else 0
    filas = [("Voraz", f"{ganancia_voraz:.1f}", "0.0", str(ganancia_voraz),
              f"{porcentaje(ganancia_voraz, optimo):.1f} %", f"{veces_voraz} de {ejecuciones}")]
    for nombre, res in (("AGS", res_ags), ("Aleatoria", res_azar)):
        media = statistics.mean(res)
        desv = statistics.pstdev(res)
        filas.append((nombre, f"{media:.1f}", f"{desv:.1f}", str(min(res)),
                      f"{porcentaje(media, optimo):.1f} %", f"{res.count(optimo)} de {ejecuciones}"))
    return filas


# 3. AUXILIARES DE LA GRÁFICA

PASOS_VERTICAL = [100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000]
PASOS_HORIZONTAL = [1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000]


def marcas_verticales(minimo, maximo):
    """Regresa las marcas redondas del eje vertical, con un paso de margen arriba y abajo."""
    paso = PASOS_VERTICAL[-1]
    for candidato in PASOS_VERTICAL:
        if (maximo - minimo) / candidato <= 6:
            paso = candidato
            break
    inferior = math.floor(minimo / paso) * paso
    superior = math.ceil(maximo / paso) * paso
    # Margen: si los datos tocan un borde, se agrega un paso más
    if minimo - inferior < paso * 0.15:
        inferior -= paso
    if superior - maximo < paso * 0.15:
        superior += paso
    return list(range(inferior, superior + 1, paso))


def paso_horizontal(total, ancho):
    """Elige cada cuántas generaciones se escribe una etiqueta sin que se encimen."""
    maximo_etiquetas = max(2, ancho // 45)
    for paso in PASOS_HORIZONTAL:
        if total / paso <= maximo_etiquetas:
            return paso
    return PASOS_HORIZONTAL[-1]


# 4. INTERFAZ

class Interfaz:
    def __init__(self, raiz):
        self.raiz = raiz
        self.historial = []
        self.resultado_hilo = None
        raiz.title("AGS - Surtido de tienda de uniformes")
        raiz.geometry("1366x768")
        raiz.minsize(1000, 640)
        self.configurar_estilo()

        raiz.columnconfigure(0, weight=0)
        raiz.columnconfigure(1, weight=1)
        raiz.rowconfigure(0, weight=1)
        self.crear_panel_izquierdo()
        self.crear_panel_derecho()

    # Construcción de la ventana

    def configurar_estilo(self):
        """Tema clam, una sola fuente y márgenes consistentes."""
        estilo = ttk.Style()
        estilo.theme_use("clam")
        for nombre in ("TkDefaultFont", "TkTextFont", "TkHeadingFont"):
            tkfont.nametofont(nombre).configure(family="DejaVu Sans", size=10)
        self.fuente = tkfont.nametofont("TkDefaultFont")
        self.fuente_pequena = tkfont.Font(family="DejaVu Sans", size=8)
        self.fuente_ejes = tkfont.Font(family="DejaVu Sans", size=9)
        estilo.configure("Treeview", rowheight=22)
        estilo.configure("Treeview.Heading", font=("DejaVu Sans", 10, "bold"))
        estilo.configure("Error.TLabel", foreground=COLOR_ERROR)
        estilo.configure("Titulo.TLabel", font=("DejaVu Sans", 10, "bold"))

    def crear_panel_izquierdo(self):
        """Parámetros editables, botones y mensajes de aviso."""
        marco = ttk.Frame(self.raiz, padding=MARGEN)
        marco.grid(row=0, column=0, sticky="ns")

        cuadro = ttk.LabelFrame(marco, text="Parámetros", padding=MARGEN)
        cuadro.pack(fill="x")
        valores = (("P", "Presupuesto", P_TIENDA),
                   ("N", "Población N (par)", N_TIENDA),
                   ("GEN", "Generaciones", GEN_TIENDA),
                   ("lambda", "Lambda", LAMBDA_TIENDA),
                   ("semilla", "Semilla (vacía = azar)", SEMILLA_TIENDA))
        self.campos = {}
        for fila, (clave, texto, inicial) in enumerate(valores):
            ttk.Label(cuadro, text=texto).grid(row=fila, column=0, sticky="w", pady=3)
            variable = tk.StringVar(value=str(inicial))
            ttk.Entry(cuadro, textvariable=variable, width=10, justify="right").grid(
                row=fila, column=1, padx=(MARGEN, 0), pady=3)
            self.campos[clave] = variable

        self.boton_ags = ttk.Button(marco, text="Ejecutar AGS", command=self.ejecutar)
        self.boton_ags.pack(fill="x", pady=(MARGEN * 2, 4))
        self.boton_comparar = ttk.Button(
            marco, text=f"Comparar métodos ({EJECUCIONES} ejecuciones)", command=self.comparar)
        self.boton_comparar.pack(fill="x", pady=4)
        self.boton_tienda = ttk.Button(marco, text="Valores de la tienda", command=self.valores_tienda)
        self.boton_tienda.pack(fill="x", pady=4)

        self.mensaje = ttk.Label(marco, text="", style="Error.TLabel", wraplength=260, justify="left")
        self.mensaje.pack(fill="x", pady=(MARGEN, 0))

    def crear_panel_derecho(self):
        """Surtido recomendado, comparaciones y gráfica (la gráfica ocupa el espacio sobrante)."""
        marco = ttk.Frame(self.raiz, padding=MARGEN)
        marco.grid(row=0, column=1, sticky="nsew")
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(3, weight=1)

        # Surtido recomendado
        encabezado = ttk.Frame(marco)
        encabezado.grid(row=0, column=0, sticky="ew")
        ttk.Label(encabezado, text="Surtido recomendado", style="Titulo.TLabel").pack(anchor="w")
        self.etiqueta_config = ttk.Label(encabezado, text="")
        self.etiqueta_config.pack(anchor="w")

        self.tabla_surtido, cuadro = self.crear_tabla(
            marco, (("lote", "Lote", "w"), ("costo", "Costo", "e"), ("ganancia", "Ganancia", "e")),
            FILAS_SURTIDO)
        cuadro.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.fijar_ancho_nombres()

        # Sobrante y generación, y las dos tablas de comparación una junto a la otra
        medio = ttk.Frame(marco)
        medio.grid(row=2, column=0, sticky="ew", pady=(4, 0))
        medio.columnconfigure(0, weight=2, uniform="comparacion")
        medio.columnconfigure(1, weight=3, uniform="comparacion")

        linea = ttk.Frame(medio)
        linea.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.etiqueta_sobra = ttk.Label(linea, text="")
        self.etiqueta_sobra.pack(side="left")
        self.etiqueta_gen = ttk.Label(linea, text="")
        self.etiqueta_gen.pack(side="left", padx=(MARGEN * 2, 0))

        ttk.Label(medio, text="Comparación con el óptimo (una ejecución)",
                  style="Titulo.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.tabla_optimo, cuadro_optimo = self.crear_tabla(
            medio, (("metodo", "Método", "w"), ("ganancia", "Ganancia", "e"),
                    ("porcentaje", "% del óptimo", "e")), 3)
        cuadro_optimo.grid(row=2, column=0, sticky="ew", padx=(0, MARGEN), pady=(4, 0))

        titulo = ttk.Frame(medio)
        titulo.grid(row=1, column=1, sticky="ew", pady=(4, 0))
        ttk.Label(titulo, text=f"Comparación de métodos ({EJECUCIONES} ejecuciones)",
                  style="Titulo.TLabel").pack(side="left")
        self.etiqueta_calculando = ttk.Label(titulo, text="")
        self.etiqueta_calculando.pack(side="left", padx=MARGEN)
        self.tabla_metodos, cuadro_metodos = self.crear_tabla(
            medio, (("metodo", "Método", "w"), ("media", "Media", "e"),
                    ("desv", "Desv.", "e"), ("peor", "Peor", "e"),
                    ("porcentaje", "% óptimo", "e"), ("optimos", "Óptimos", "e")), 3)
        cuadro_metodos.grid(row=2, column=1, sticky="ew", pady=(4, 0))

        # Gráfica: toda la altura que sobra, con un mínimo de ALTO_MINIMO_GRAFICA
        grafica = ttk.Frame(marco)
        grafica.grid(row=3, column=0, sticky="nsew", pady=(4, 0))
        cabecera = ttk.Frame(grafica)
        cabecera.pack(fill="x")
        ttk.Label(cabecera, text="Convergencia", style="Titulo.TLabel").pack(side="left")
        self.escala_log = tk.BooleanVar(value=False)
        ttk.Checkbutton(cabecera, text="Escala logarítmica en generaciones",
                        variable=self.escala_log, command=self.dibujar_grafica).pack(side="right")
        self.lienzo = tk.Canvas(grafica, bg="white", height=ALTO_MINIMO_GRAFICA,
                                highlightthickness=1, highlightbackground="#bbbbbb")
        self.lienzo.pack(fill="both", expand=True, pady=(4, 0))
        self.lienzo.bind("<Configure>", lambda e: self.dibujar_grafica())

    def crear_tabla(self, padre, columnas, altura):
        """Treeview de altura fija. La barra vertical solo se ve si hay más filas que la altura.
        Regresa (tabla, marco que la contiene)."""
        cuadro = ttk.Frame(padre)
        cuadro.columnconfigure(0, weight=1)
        tabla = ttk.Treeview(cuadro, columns=[c[0] for c in columnas], show="headings", height=altura)
        for clave, texto, anclaje in columnas:
            ancho = self.fuente.measure(texto) + 24
            tabla.heading(clave, text=texto, anchor=anclaje)
            tabla.column(clave, width=ancho, minwidth=ancho, anchor=anclaje, stretch=True)
        barra = ttk.Scrollbar(cuadro, orient="vertical", command=tabla.yview)

        def mover_barra(primero, ultimo):
            if float(primero) <= 0 and float(ultimo) >= 1:
                barra.grid_remove()
            else:
                barra.grid(row=0, column=1, sticky="ns")
            barra.set(primero, ultimo)

        tabla.configure(yscrollcommand=mover_barra)
        tabla.grid(row=0, column=0, sticky="ew")
        return tabla, cuadro

    def fijar_ancho_nombres(self):
        """La columna del lote mide lo que el nombre más largo, para que se vea completo."""
        mayor = max(self.fuente.measure(lote[0]) for lote in ags.LOTES)
        ancho = max(mayor + 32, self.fuente.measure("Sobra del presupuesto") + 32)
        self.tabla_surtido.column("lote", width=ancho, minwidth=ancho)

    # Lectura de parámetros

    def leer_campos(self):
        """Regresa los parámetros validados o muestra el aviso en la ventana y regresa None."""
        try:
            parametros = leer_parametros({k: v.get() for k, v in self.campos.items()})
        except ValueError as error:
            self.mensaje.config(text=str(error))
            return None
        self.mensaje.config(text="")
        return parametros

    def valores_tienda(self):
        """Restaura los parámetros iniciales de la tienda y la semilla 1."""
        self.campos["P"].set(str(P_TIENDA))
        self.campos["N"].set(str(N_TIENDA))
        self.campos["GEN"].set(str(GEN_TIENDA))
        self.campos["lambda"].set(str(LAMBDA_TIENDA))
        self.campos["semilla"].set(str(SEMILLA_TIENDA))
        self.mensaje.config(text="")

    # Ejecución del AGS

    def ejecutar(self):
        """Valida los datos, corre el AGS y muestra los resultados."""
        parametros = self.leer_campos()
        if parametros is None:
            return
        aplicar_parametros(parametros)
        self.historial = ags.ags(semilla=parametros["semilla"], mostrar=False)
        self.mostrar_surtido(parametros)
        self.dibujar_grafica()

    def mostrar_surtido(self, parametros):
        """Tabla del surtido final, totales, sobrante y comparación con el óptimo y el voraz."""
        mejor = self.historial[-1][3]
        costo, ganancia = ags.costo_ganancia(mejor)
        sobra = ags.P - costo

        semilla = parametros["semilla"]
        texto_semilla = "aleatoria" if semilla is None else str(semilla)
        self.etiqueta_config.config(
            text=f"N = {ags.N}, {ags.GEN} generaciones, presupuesto ${ags.P:,}, "
                 f"lambda = {ags.LAMBDA}, semilla {texto_semilla}")

        self.tabla_surtido.delete(*self.tabla_surtido.get_children())
        for j in range(ags.L):
            if mejor[j] == 1:
                self.tabla_surtido.insert("", "end", values=(
                    ags.LOTES[j][0], f"${ags.LOTES[j][1]:,}", f"${ags.LOTES[j][2]:,}"))
        self.tabla_surtido.insert("", "end", values=("Total", f"${costo:,}", f"${ganancia:,}"),
                                  tags=("total",))
        filas = len(self.tabla_surtido.get_children())
        self.tabla_surtido.configure(height=min(filas, FILAS_SURTIDO))
        self.tabla_surtido.tag_configure("total", font=("DejaVu Sans", 10, "bold"))

        if sobra < 0:
            self.etiqueta_sobra.config(
                text=f"Se pasa del presupuesto por ${-sobra:,}", style="Error.TLabel")
        else:
            self.etiqueta_sobra.config(text=f"Sobra del presupuesto: ${sobra:,}", style="TLabel")
        self.etiqueta_gen.config(
            text=f"Cromosoma {ags.a_texto(mejor)}, encontrado en la generación "
                 f"{generacion_del_mejor(self.historial)}")

        x, optimo = ags.optimo_exacto()
        xv, ganancia_voraz = ags.voraz()
        ganancia_ags = ags.ganancia_factible(mejor)
        self.tabla_optimo.delete(*self.tabla_optimo.get_children())
        for nombre, valor in (("Óptimo exacto", optimo), ("Voraz", ganancia_voraz),
                              ("AGS", ganancia_ags)):
            self.tabla_optimo.insert("", "end", values=(
                nombre, f"${valor:,}", f"{porcentaje(valor, optimo):.1f} %"))

    # Comparación de métodos en un hilo

    def comparar(self):
        """Corre comparar() en otro hilo para que la ventana no se congele."""
        parametros = self.leer_campos()
        if parametros is None:
            return
        aplicar_parametros(parametros)
        if parametros["GEN"] > GEN_LENTA:
            self.mensaje.config(text=AVISO_LENTO)
        self.boton_ags.state(["disabled"])
        self.boton_comparar.state(["disabled"])
        self.boton_tienda.state(["disabled"])
        self.etiqueta_calculando.config(text="Calculando...")
        self.tabla_metodos.delete(*self.tabla_metodos.get_children())
        self.resultado_hilo = None

        def trabajo():
            try:
                self.resultado_hilo = ("filas", calcular_comparacion(EJECUCIONES))
            except Exception as error:
                self.resultado_hilo = ("error", str(error))

        threading.Thread(target=trabajo, daemon=True).start()
        self.raiz.after(100, self.revisar_hilo)

    def revisar_hilo(self):
        """Revisa cada 100 ms si el hilo ya terminó; los widgets solo se tocan aquí."""
        if self.resultado_hilo is None:
            self.raiz.after(100, self.revisar_hilo)
            return
        tipo, datos = self.resultado_hilo
        if tipo == "filas":
            for fila in datos:
                self.tabla_metodos.insert("", "end", values=fila)
            self.etiqueta_calculando.config(text="")
        else:
            self.etiqueta_calculando.config(text="")
            self.mensaje.config(text=f"Error al comparar: {datos}")
        if self.mensaje.cget("text") == AVISO_LENTO:
            self.mensaje.config(text="")
        self.boton_ags.state(["!disabled"])
        self.boton_comparar.state(["!disabled"])
        self.boton_tienda.state(["!disabled"])

    # Gráfica de convergencia

    def dibujar_grafica(self):
        """Dibuja ejes, las dos líneas, la leyenda y la nota de promedios negativos."""
        c = self.lienzo
        c.delete("all")
        if not self.historial:
            return
        ancho, alto = c.winfo_width(), c.winfo_height()
        izq, der, arriba, abajo = 70, 20, 15, 40
        gens = [h[0] for h in self.historial]
        mejores = [h[1] for h in self.historial]
        promedios = [h[2] for h in self.historial]

        # Rango vertical con marcas redondas y margen
        negativos = min(promedios) < 0
        if negativos:
            # Los promedios negativos de las primeras generaciones quedan fuera de escala
            marcas = [m for m in marcas_verticales(0, max(mejores) * 1.15) if m >= 0]
            abajo = 56
        else:
            marcas = marcas_verticales(min(mejores + promedios), max(mejores + promedios))
        minimo, maximo = marcas[0], marcas[-1]
        logaritmica = self.escala_log.get() and len(gens) > 1

        def px(g):
            if len(gens) == 1:
                return (izq + ancho - der) / 2
            if logaritmica:
                fraccion = math.log10(g) / math.log10(gens[-1])
            else:
                fraccion = (g - gens[0]) / (gens[-1] - gens[0])
            return izq + fraccion * (ancho - izq - der)

        def py(v):
            v = max(v, minimo)
            return alto - abajo - (v - minimo) / (maximo - minimo) * (alto - arriba - abajo)

        # Ejes, cuadrícula y marcas del eje vertical
        c.create_line(izq, arriba, izq, alto - abajo, fill="#444444")
        c.create_line(izq, alto - abajo, ancho - der, alto - abajo, fill="#444444")
        for valor in marcas:
            c.create_line(izq, py(valor), ancho - der, py(valor), fill="#eeeeee")
            c.create_text(izq - 6, py(valor), text=str(valor), anchor="e", font=self.fuente_pequena)
        c.create_text(14, (arriba + alto - abajo) / 2, text="Aptitud", angle=90, font=self.fuente_ejes)

        # Marcas del eje horizontal sin encimarse
        if logaritmica:
            etiquetas = [g for g in gens if g in (1, 10, 100, 1000, 10000, 100000)]
        else:
            paso = paso_horizontal(len(gens), ancho - izq - der)
            etiquetas = [g for g in gens if g % paso == 0]
        for g in etiquetas:
            c.create_line(px(g), alto - abajo, px(g), alto - abajo + 4, fill="#444444")
            c.create_text(px(g), alto - abajo + 14, text=str(g), font=self.fuente_pequena)
        titulo_x = "Generación (escala logarítmica)" if logaritmica else "Generación"
        c.create_text((izq + ancho - der) / 2, alto - abajo + 30, text=titulo_x, font=self.fuente_ejes)
        if negativos:
            c.create_text(ancho / 2, alto - 8,
                          text="Promedios negativos de las primeras generaciones fuera de escala "
                               "(penalización por exceder el presupuesto)",
                          font=self.fuente_pequena)

        # Líneas de datos; con más de 50 generaciones se omiten los puntos
        con_puntos = len(gens) <= 50
        for serie, color in ((promedios, COLOR_PROMEDIO), (mejores, COLOR_MEJOR)):
            puntos = [(px(g), py(v)) for g, v in zip(gens, serie)]
            if len(puntos) > 1:
                c.create_line(*[xy for p in puntos for xy in p], fill=color, width=2)
            if con_puntos or len(puntos) == 1:
                for x, y in puntos:
                    c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=color, outline=color)

        self.dibujar_leyenda(izq + 8, arriba + 8, ancho - izq - der)

    def dibujar_leyenda(self, x, y, ancho_disponible):
        """Leyenda en la esquina superior izquierda del área de la gráfica.
        Si no cabe en una línea, los dos elementos van uno debajo del otro."""
        c = self.lienzo
        elementos = (("Mejor aptitud", COLOR_MEJOR), ("Promedio", COLOR_PROMEDIO))
        ancho_fila = 140
        en_columna = 2 * ancho_fila + 16 > ancho_disponible
        ancho_caja = ancho_fila + 8 if en_columna else 2 * ancho_fila + 8
        alto_caja = 44 if en_columna else 24
        c.create_rectangle(x - 4, y - 4, x - 4 + ancho_caja, y - 4 + alto_caja,
                           fill="white", outline="#cccccc")
        for i, (texto, color) in enumerate(elementos):
            xi = x if en_columna else x + i * ancho_fila
            yi = y + 8 + (i * 20 if en_columna else 0)
            c.create_line(xi, yi, xi + 24, yi, fill=color, width=3)
            c.create_text(xi + 30, yi, text=texto, anchor="w", font=self.fuente_ejes)


def main():
    raiz = tk.Tk()
    Interfaz(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    main()
