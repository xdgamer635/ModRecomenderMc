Python 3.13.2 (tags/v3.13.2:4f8bb39, Feb  4 2025, 15:23:48) [MSC v.1942 64 bit (AMD64)] on win32
Type "help", "copyright", "credits" or "license()" for more information.
import ctypes
import json
import os
import platform
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import urllib.request
import urllib.parse
import zipfile

# --- 1. DETECCIÓN DE HARDWARE (NATIVO DE WINDOWS, SIN LIBRERÍAS EXTERNAS) ---
class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]

def obtener_ram_windows():
    try:
        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(stat)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return round(stat.ullTotalPhys / (1024 ** 3), 2)
    except Exception:
        return 4.0

def detectar_hardware():
    sistema = f"{platform.system()} {platform.release()}"
    procesador = platform.processor() or "Procesador desconocido"
    nucleos = os.cpu_count() or 2
    ram_gb = obtener_ram_windows()
    
    gpu = "Gráficos Integrados / No detectada"
    if platform.system() == "Windows":
        try:
            cmd = "wmic path win32_VideoController get name"
            salida = subprocess.check_output(cmd, shell=True).decode(errors="ignore")
            lineas = [l.strip() for l in salida.split("\n") if l.strip() and "Name" not in l]
            if lineas:
                gpu = " / ".join(lineas)
        except Exception:
            pass

    return {
        "sistema": sistema,
        "procesador": procesador,
        "nucleos": nucleos,
        "ram_gb": ram_gb,
        "gpu": gpu
    }

# --- 2. MOTOR DE RECOMENDACIÓN AL 100% Y LISTA DE MODS ---
def analizar_pc_ideal(hw):
    ram = hw["ram_gb"]
    gpu_baja = any(x in hw["gpu"].lower() for x in ["intel", "uhd", "hd graphics", "integrados", "microsoft"])
    
    if ram <= 4.5 or (ram <= 6 and gpu_baja):
        return {
            "gama": "GAMA BAJA (Prioridad: Ahorrar RAM y subir FPS)",
            "version_ideal": "1.20.1",
            "loader_ideal": "Fabric",
            "ram_sugerida": "2048 MB (2 GB)"
        }
    elif ram <= 8.5:
        return {
            "gama": "GAMA MEDIA (Balance entre rendimiento y funciones)",
            "version_ideal": "1.21.1",
            "loader_ideal": "Fabric",
            "ram_sugerida": "4096 MB (4 GB)"
        }
    else:
        return {
            "gama": "GAMA ALTA (Alto rendimiento + Shaders)",
            "version_ideal": "1.21.11",
            "loader_ideal": "Fabric",
            "ram_sugerida": "6144 MB (6 GB)"
        }

def obtener_mods_compatibles(hw, version, loader):
    ram = hw["ram_gb"]
    es_gama_baja = ram <= 4.5

    if version in ["1.12.2", "1.8.9"]:
        if loader != "Forge":
            return [], f"⚠ {loader} no existe en {version}. Cambia el cargador a Forge para esta versión."
        mods = [
            {"nombre": "FoamFix", "slug": "foamfix", "desc": "Reduce el uso de memoria RAM"},
            {"nombre": "VanillaFix", "slug": "vanillafix", "desc": "Evita cierres y mejora FPS"},
            {"nombre": "Phosphor", "slug": "phosphor-legacy", "desc": "Optimiza la iluminación"},
            {"nombre": "OptiFine (Descarga manual en optifine.net)", "slug": None, "desc": "Esencial para FPS en versiones antiguas"}
        ]
        return mods, "En versiones clásicas (1.12.2 / 1.8.9) debes usar Forge + OptiFine."

    if version in ["1.19.2", "1.18.2", "1.16.5"]:
        if loader == "NeoForge":
            return [], f"⚠ NeoForge nació en Minecraft 1.20.1. Elige Fabric o Forge para {version}."
        elif loader == "Fabric":
            mods = [
                {"nombre": "Fabric API", "slug": "fabric-api", "desc": "Requisito base"},
                {"nombre": "Sodium", "slug": "sodium", "desc": "Aumenta muchísimo los FPS"},
                {"nombre": "Lithium", "slug": "lithium", "desc": "Optimiza la física y el mundo"},
                {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Ahorra mucha memoria RAM"},
                {"nombre": "LazyDFU", "slug": "lazydfu", "desc": "Arranca el juego más rápido"}
            ]
            return mods, "Fabric te dará los mejores FPS en esta versión."
        else:
            mods = [
                {"nombre": "Rubidium", "slug": "rubidium", "desc": "Alternativa a Sodium para Forge"},
                {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Ahorra memoria RAM"},
                {"nombre": "Canary", "slug": "canary", "desc": "Optimiza la lógica del mundo"},
                {"nombre": "Clumps", "slug": "clumps", "desc": "Agrupa orbes de experiencia"}
            ]
            return mods, "En Forge 1.16-1.19 usa Rubidium + FerriteCore en lugar de OptiFine."

    if loader == "Fabric":
        mods = [
            {"nombre": "Fabric API", "slug": "fabric-api", "desc": "Requisito base obligatorio"},
            {"nombre": "Sodium", "slug": "sodium", "desc": "El mejor mod para subir FPS"},
            {"nombre": "Lithium", "slug": "lithium", "desc": "Optimiza el mundo, mobs y bloques"},
            {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Reduce drásticamente el consumo de RAM"},
            {"nombre": "Entity Culling", "slug": "entityculling", "desc": "No dibuja mobs detrás de paredes"},
            {"nombre": "ImmediatelyFast", "slug": "immediatelyfast", "desc": "Acelera menús, texto y cofres"}
        ]
        if version == "1.20.1":
            mods.append({"nombre": "Starlight", "slug": "starlight", "desc": "Optimiza la iluminación en 1.20.1"})
        else:
            mods.append({"nombre": "BadOptimizations", "slug": "badoptimizations", "desc": "Optimiza procesos internos"})
        if not es_gama_baja:
            mods.append({"nombre": "Iris Shaders", "slug": "iris", "desc": "Soporte para shaders ligeros"})
        nota = "Fabric es la opción más ligera y la que menos RAM consume."

    elif loader == "NeoForge":
        mods = [
            {"nombre": "Sodium", "slug": "sodium", "desc": "Motor gráfico rápido"},
            {"nombre": "Lithium", "slug": "lithium", "desc": "Optimización de mundo y entidades"},
            {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Reduce el uso de RAM"},
            {"nombre": "ImmediatelyFast", "slug": "immediatelyfast", "desc": "Mejora interfaces y texto"},
            {"nombre": "Entity Culling", "slug": "entityculling", "desc": "Evita lag por muchos mobs"},
            {"nombre": "ModernFix", "slug": "modernfix", "desc": "Acelera la carga y ahorra RAM"}
        ]
        nota = "NeoForge es ideal en 1.21+ si combinarás optimización con mods grandes (como Create)."
        if es_gama_baja:
            nota += " (Ojo: consume un poco más de RAM que Fabric)."

    else:
        mods = [
            {"nombre": "Embeddium", "slug": "embeddium", "desc": "El mejor mod de FPS para Forge"},
            {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Reduce el consumo de memoria RAM"},
            {"nombre": "Entity Culling", "slug": "entityculling", "desc": "Oculta entidades fuera de vista"},
            {"nombre": "ImmediatelyFast", "slug": "immediatelyfast", "desc": "Optimiza menús e inventario"},
            {"nombre": "ModernFix", "slug": "modernfix", "desc": "Reduce tiempos de carga y RAM"}
        ]
        nota = "En 1.20.1 Forge tiene muchos mods clásicos; en 1.21+ se recomienda Fabric o NeoForge."

    return mods, nota

# --- 3. CONEXIÓN A MODRINTH ---
def consultar_mod_modrinth(slug, version_mc, loader_str):
    base = "https://api." + "modrinth.com"
    ruta = f"/v2/project/{slug}/version"
    query = urllib.parse.urlencode({
        "game_versions": f'["{version_mc}"]',
        "loaders": f'["{loader_str.lower()}"]'
    })
    url = f"{base}{ruta}?{query}"
    headers = {"User-Agent": "OptimizadorMC-PythonApp/2.1"}
    
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        datos = json.loads(resp.read().decode("utf-8"))
        if not datos:
            return None
        archivos = datos[0].get("files", [])
        for f in archivos:
            if f.get("primary", False):
                return f
        return archivos[0] if archivos else None

def obtener_dependencia_loader(version_mc, loader):
    headers = {"User-Agent": "OptimizadorMC-PythonApp/2.1"}
    if loader == "Fabric":
        try:
            url = "https://meta." + "fabricmc.net/v2/versions/loader"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return "fabric-loader", data[0]["loader"]["version"]
        except Exception:
            return "fabric-loader", "0.16.9"
    elif loader == "NeoForge":
        return "neoforge", "21.1.77" if version_mc == "1.21.1" else "21.4.0-beta"
    else:
        return "forge", "47.3.0" if version_mc == "1.20.1" else "52.0.0"

# --- 4. INTERFAZ GRÁFICA RESPONSIVA (CON SCROLLBAR AUTOMÁTICO) ---
class AppRecomendador:
    def __init__(self, root):
        self.root = root
        self.root.title("ModRecomenderMC - Optimizador de Minecraft")
        self.root.geometry("690x680")
        self.root.minsize(480, 420)  # Tamaño mínimo seguro para que no se rompa
        self.root.configure(bg="#1e1e2e")
        
        self.hw = detectar_hardware()
        self.ideal = analizar_pc_ideal(self.hw)
        
        self.versiones = ["1.21.11", "1.21.4", "1.21.1", "1.20.1", "1.19.2", "1.18.2", "1.16.5", "1.12.2", "1.8.9"]
        self.loaders = ["Fabric", "NeoForge", "Forge"]
        
        self.var_version = tk.StringVar(value=self.ideal["version_ideal"])
        self.var_loader = tk.StringVar(value=self.ideal["loader_ideal"])
        self.mods_actuales = []

        self.configurar_scroll()
        self.crear_interfaz()
        self.actualizar_pantalla()

    def configurar_scroll(self):
        # Contenedor principal con barra de desplazamiento vertical
        self.canvas = tk.Canvas(self.root, bg="#1e1e2e", highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#1e1e2e")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Ajustar el ancho del contenido cuando el usuario redimensiona la ventana
        self.canvas.bind("<Configure>", self.al_redimensionar)
        # Permitir desplazamiento con la rueda del ratón
        self.root.bind_all("<MouseWheel>", self.al_usar_rueda)

    def al_redimensionar(self, event):
        ancho_actual = event.width
        self.canvas.itemconfig(self.canvas_window, width=ancho_actual)
        nuevo_wrap = max(350, ancho_actual - 65)
        self.lbl_nota.config(wraplength=nuevo_wrap)
        self.lbl_indicador.config(wraplength=nuevo_wrap)
        self.lbl_hw_info.config(wraplength=nuevo_wrap)

    def al_usar_rueda(self, event):
        # Solo hacer scroll en la ventana si el ratón no está dentro del cuadro de texto de mods
        if event.widget != self.txt_mods:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def crear_interfaz(self):
        contenedor = self.scrollable_frame

        tk.Label(contenedor, text="Asistente de Optimización Minecraft", font=("Segoe UI", 15, "bold"), bg="#1e1e2e", fg="#cdd6f4").pack(pady=(10, 5))

        # 1. Hardware Detectado
        frame_hw = tk.LabelFrame(contenedor, text=" 1. Componentes de esta PC ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#89b4fa", padx=10, pady=6)
        frame_hw.pack(fill="x", padx=15, pady=4)

        info_hw = (
            f"• Sistema: {self.hw['sistema']}   |   RAM Total: {self.hw['ram_gb']} GB (Asignar: {self.ideal['ram_sugerida']})\n"
            f"• Procesador: {self.hw['procesador']} ({self.hw['nucleos']} hilos)\n"
            f"• Gráficos: {self.hw['gpu']}\n"
            f"• Diagnóstico: {self.ideal['gama']}"
        )
        self.lbl_hw_info = tk.Label(frame_hw, text=info_hw, font=("Segoe UI", 9), bg="#181825", fg="#cdd6f4", justify="left", wraplength=600)
        self.lbl_hw_info.pack(anchor="w")

        # 2. BANNER DORADO DE RECOMENDACIÓN AL 100%
        frame_dorado = tk.Frame(contenedor, bg="#3b331e", highlightbackground="#f9e2af", highlightthickness=2, padx=12, pady=8)
        frame_dorado.pack(fill="x", padx=15, pady=6)

        tk.Label(
            frame_dorado,
            text="★ CONFIGURACIÓN DORADA PARA SACAR EL 100% DE TU PC ★",
            font=("Segoe UI", 10, "bold"), bg="#3b331e", fg="#f9e2af"
        ).pack(anchor="w")

        tk.Label(
            frame_dorado,
            text=f"Versión recomendada: Minecraft {self.ideal['version_ideal']}   •   Cargador ideal: {self.ideal['loader_ideal']}",
            font=("Segoe UI", 11, "bold"), bg="#3b331e", fg="#ffe699"
        ).pack(anchor="w", pady=(2, 0))

        # 3. Selector Libre
        frame_sel = tk.LabelFrame(contenedor, text=" 2. Elige la Versión y el Cargador que quieras ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#cdd6f4", padx=10, pady=8)
        frame_sel.pack(fill="x", padx=15, pady=4)

        fila_controles = tk.Frame(frame_sel, bg="#181825")
        fila_controles.pack(fill="x")

        tk.Label(fila_controles, text="Versión:", font=("Segoe UI", 9, "bold"), bg="#181825", fg="#cdd6f4").pack(side="left")
        combo_ver = ttk.Combobox(fila_controles, textvariable=self.var_version, values=self.versiones, state="readonly", width=9, font=("Segoe UI", 10, "bold"))
        combo_ver.pack(side="left", padx=(5, 12))
        combo_ver.bind("<<ComboboxSelected>>", lambda e: self.actualizar_pantalla())

        tk.Label(fila_controles, text="Cargador:", font=("Segoe UI", 9, "bold"), bg="#181825", fg="#cdd6f4").pack(side="left")
        combo_loader = ttk.Combobox(fila_controles, textvariable=self.var_loader, values=self.loaders, state="readonly", width=10, font=("Segoe UI", 10, "bold"))
        combo_loader.pack(side="left", padx=(5, 10))
        combo_loader.bind("<<ComboboxSelected>>", lambda e: self.actualizar_pantalla())

        tk.Button(
            fila_controles, text="★ Opción 100%", font=("Segoe UI", 8, "bold"),
            bg="#f9e2af", fg="#11111b", relief="flat", padx=8, pady=3, command=self.restaurar_ideal
        ).pack(side="right")

        self.lbl_indicador = tk.Label(frame_sel, text="", font=("Segoe UI", 9, "bold"), bg="#181825", fg="#f9e2af", justify="left", wraplength=600)
        self.lbl_indicador.pack(anchor="w", pady=(6, 0))

        # 4. Lista de Mods
        frame_res = tk.LabelFrame(contenedor, text=" 3. Mods de Optimización Compatibles ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#a6e3a1", padx=10, pady=8)
        frame_res.pack(fill="x", padx=15, pady=4)

        self.txt_mods = tk.Text(frame_res, height=8, font=("Segoe UI", 9), bg="#11111b", fg="#cdd6f4", relief="flat", padx=10, pady=8)
        self.txt_mods.pack(fill="x")

        self.lbl_nota = tk.Label(frame_res, text="", font=("Segoe UI", 8, "italic"), bg="#181825", fg="#a6adc8", justify="left", wraplength=600)
        self.lbl_nota.pack(anchor="w", pady=(6, 0))

        # 5. Barra de progreso y las 3 opciones de obtención
        frame_acciones = tk.LabelFrame(contenedor, text=" 4. ¿Cómo prefieres obtener estos mods? ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#fab387", padx=10, pady=8)
        frame_acciones.pack(fill="x", padx=15, pady=(4, 15))

        self.progreso = ttk.Progressbar(frame_acciones, orient="horizontal", mode="determinate")
        self.progreso.pack(fill="x", pady=(0, 4))

        self.lbl_estado = tk.Label(frame_acciones, text="Elige una opción: copiar la lista, crear un .mrpack o descargar los .jar en una carpeta.", font=("Segoe UI", 8), bg="#181825", fg="#bac2de")
        self.lbl_estado.pack(anchor="w", pady=(0, 8))

        fila_botones = tk.Frame(frame_acciones, bg="#181825")
        fila_botones.pack(fill="x")

        self.btn_lista = tk.Button(
            fila_botones, text="📋 Copiar lista", font=("Segoe UI", 9, "bold"),
            bg="#89b4fa", fg="#11111b", relief="flat", padx=8, pady=7, command=self.copiar_lista
        )
        self.btn_lista.pack(side="left", expand=True, fill="x", padx=(0, 4))

        self.btn_mrpack = tk.Button(
            fila_botones, text="📦 Crear .mrpack", font=("Segoe UI", 9, "bold"),
            bg="#cba6f7", fg="#11111b", relief="flat", padx=8, pady=7, command=self.iniciar_mrpack
        )
        self.btn_mrpack.pack(side="left", expand=True, fill="x", padx=4)

        self.btn_carpeta = tk.Button(
            fila_botones, text="⬇ Descargar en carpeta", font=("Segoe UI", 9, "bold"),
            bg="#a6e3a1", fg="#11111b", relief="flat", padx=8, pady=7, command=self.iniciar_descarga_carpeta
        )
        self.btn_carpeta.pack(side="left", expand=True, fill="x", padx=(4, 0))

    def restaurar_ideal(self):
        self.var_version.set(self.ideal["version_ideal"])
        self.var_loader.set(self.ideal["loader_ideal"])
        self.actualizar_pantalla()

    def actualizar_pantalla(self):
        ver = self.var_version.get()
        loader = self.var_loader.get()
        
        es_ideal = (ver == self.ideal["version_ideal"] and loader == self.ideal["loader_ideal"])
        if es_ideal:
            self.lbl_indicador.config(
                text=f"★ ¡Estás viendo tu combinación DORADA ({ver} + {loader}) para el 100% de rendimiento!",
                fg="#f9e2af"
            )
        else:
            self.lbl_indicador.config(
                text=f"ℹ Modo libre ({ver} + {loader}). Tu opción al 100% es {self.ideal['version_ideal']} con {self.ideal['loader_ideal']}.",
                fg="#89b4fa"
            )

        self.mods_actuales, nota = obtener_mods_compatibles(self.hw, ver, loader)
        self.lbl_nota.config(text=f"Consejo técnico: {nota}")

        self.txt_mods.config(state="normal")
        self.txt_mods.delete("1.0", tk.END)
        if not self.mods_actuales:
            self.txt_mods.insert(tk.END, nota)
        else:
            lineas = [f"• {m['nombre']} — {m['desc']}" for m in self.mods_actuales]
            self.txt_mods.insert(tk.END, f"Mods recomendados para Minecraft {ver} ({loader}):\n\n" + "\n".join(lineas))
        self.txt_mods.config(state="disabled")

    def cambiar_estado_botones(self, estado):
        self.btn_lista.config(state=estado)
        self.btn_mrpack.config(state=estado)
        self.btn_carpeta.config(state=estado)

    def copiar_lista(self):
        texto = self.txt_mods.get("1.0", tk.END).strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(texto)
        messagebox.showinfo("Lista Copiada", "¡La lista de mods se copió al portapapeles!")

    def iniciar_mrpack(self):
        mods_validos = [m for m in self.mods_actuales if m["slug"]]
        if not mods_validos:
            messagebox.showwarning("Sin mods descargables", "Esta combinación no tiene mods automáticos en Modrinth.")
            return

        ver = self.var_version.get()
        loader = self.var_loader.get()
        nombre_sugerido = f"Optimizacion-{loader}-{ver}.mrpack"
        ruta_archivo = filedialog.asksaveasfilename(
            defaultextension=".mrpack",
            initialfile=nombre_sugerido,
            filetypes=[("Modrinth Modpack", "*.mrpack")]
        )
        if not ruta_archivo:
            return

        self.cambiar_estado_botones("disabled")
        threading.Thread(target=self.proceso_mrpack, args=(mods_validos, ver, loader, ruta_archivo), daemon=True).start()

    def proceso_mrpack(self, mods, ver, loader, ruta_archivo):
        total = len(mods)
        self.root.after(0, lambda: self.progreso.config(maximum=total, value=0))
        archivos_index = []

        for i, mod in enumerate(mods, start=1):
            self.root.after(0, lambda n=mod["nombre"], idx=i: self.lbl_estado.config(text=f"Obteniendo datos ({idx}/{total}): {n}..."))
            try:
                info = consultar_mod_modrinth(mod["slug"], ver, loader)
                if info:
                    archivos_index.append({
                        "path": f"mods/{info['filename']}",
                        "hashes": info["hashes"],
                        "env": {"client": "required", "server": "optional"},
                        "downloads": [info["url"]],
                        "fileSize": info["size"]
                    })
            except Exception:
                pass
            self.root.after(0, lambda idx=i: self.progreso.config(value=idx))

        loader_key, loader_ver = obtener_dependencia_loader(ver, loader)
        manifest = {
            "formatVersion": 1,
            "game": "minecraft",
            "versionId": "1.0.0",
            "name": f"Optimizacion PC ({loader} {ver})",
            "summary": "Modpack de optimizacion generado automaticamente",
            "files": archivos_index,
            "dependencies": {
                "minecraft": ver,
                loader_key: loader_ver
            }
        }

        try:
            with zipfile.ZipFile(ruta_archivo, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("modrinth.index.json", json.dumps(manifest, indent=2))
            self.root.after(0, lambda: self.lbl_estado.config(text=f"¡Listo! Archivo .mrpack creado con {len(archivos_index)} mods."))
            self.root.after(0, lambda: messagebox.showinfo("Modpack Creado", f"Se creó el archivo .mrpack correctamente en:\n{ruta_archivo}"))
        except Exception as e:
            self.root.after(0, lambda err=str(e): messagebox.showerror("Error", f"No se pudo guardar el .mrpack:\n{err}"))
        finally:
            self.root.after(0, lambda: self.cambiar_estado_botones("normal"))

    def iniciar_descarga_carpeta(self):
        mods_validos = [m for m in self.mods_actuales if m["slug"]]
        if not mods_validos:
            messagebox.showwarning("Sin mods descargables", "Esta combinación no tiene mods automáticos en Modrinth.")
            return

        carpeta = filedialog.askdirectory(title="Elige la carpeta donde guardar los mods (ej. .minecraft/mods)")
        if not carpeta:
            return
... 
...         ver = self.var_version.get()
...         loader = self.var_loader.get()
...         self.cambiar_estado_botones("disabled")
...         threading.Thread(target=self.proceso_descarga_carpeta, args=(mods_validos, ver, loader, carpeta), daemon=True).start()
... 
...     def proceso_descarga_carpeta(self, mods, ver, loader, carpeta):
...         total = len(mods)
...         self.root.after(0, lambda: self.progreso.config(maximum=total, value=0))
...         exitosos = 0
...         headers = {"User-Agent": "OptimizadorMC-PythonApp/2.1"}
... 
...         for i, mod in enumerate(mods, start=1):
...             self.root.after(0, lambda n=mod["nombre"], idx=i: self.lbl_estado.config(text=f"Descargando ({idx}/{total}): {n}..."))
...             try:
...                 info = consultar_mod_modrinth(mod["slug"], ver, loader)
...                 if info:
...                     ruta_final = os.path.join(carpeta, info["filename"])
...                     req = urllib.request.Request(info["url"], headers=headers)
...                     with urllib.request.urlopen(req, timeout=30) as resp:
...                         with open(ruta_final, "wb") as f:
...                             f.write(resp.read())
...                     exitosos += 1
...             except Exception:
...                 pass
...             self.root.after(0, lambda idx=i: self.progreso.config(value=idx))
... 
...         self.root.after(0, lambda: self.lbl_estado.config(text=f"¡Listo! Se descargaron {exitosos} de {total} mods en la carpeta."))
...         self.root.after(0, lambda: self.cambiar_estado_botones("normal"))
...         self.root.after(0, lambda: messagebox.showinfo("Descarga Completa", f"Se descargaron {exitosos} mods en:\n{carpeta}"))
... 
... if __name__ == "__main__":
...     root = tk.Tk()
...     app = AppRecomendador(root)
...     root.mainloop()
