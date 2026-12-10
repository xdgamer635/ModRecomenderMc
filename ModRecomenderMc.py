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

# ==============================================================================
# 1. DETECCIÓN DE HARDWARE (NATIVO DE WINDOWS, SIN LIBRERÍAS EXTERNAS)
# ==============================================================================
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
    return {"sistema": sistema, "procesador": procesador, "nucleos": nucleos, "ram_gb": ram_gb, "gpu": gpu}

# ==============================================================================
# 2. MOTOR DE SISTEMA EXPERTO (BASADO EN REGLAS, 0 MB EXTRA DE RAM)
# ==============================================================================
class CerebroSistemaExperto:
    def __init__(self, hw):
        self.hw = hw
        self.ram = hw["ram_gb"]
        self.nucleos = hw["nucleos"]
        self.cpu_txt = hw["procesador"].lower()
        self.gpu_txt = hw["gpu"].lower()
        
        self.score_cpu = self._evaluar_cpu()
        self.score_gpu = self._evaluar_gpu()
        self.score_ram = self._evaluar_ram()
        self.cuello_botella = self._detectar_cuello_botella()

    def _evaluar_cpu(self):
        es_gama_baja = any(x in self.cpu_txt for x in ["celeron", "pentium", "atom", "athlon", "dual-core"])
        
        if es_gama_baja:
            score = 22
        elif any(x in self.cpu_txt for x in ["i3", "ryzen 3"]):
            score = 48
        elif any(x in self.cpu_txt for x in ["i5", "ryzen 5"]):
            score = 72
        elif any(x in self.cpu_txt for x in ["i7", "i9", "ryzen 7", "ryzen 9"]):
            score = 92
        else:
            score = 50

        if self.nucleos <= 2:
            score = min(score, 25)
        elif not es_gama_baja:
            if self.nucleos <= 4:
                score = min(score + 5, 65)
            elif self.nucleos >= 8:
                score = min(score + 10, 98)
        return score

    def _evaluar_gpu(self):
        if any(x in self.gpu_txt for x in ["rtx", "rx 6", "rx 7", "gtx 16", "gtx 1070", "gtx 1080"]):
            return 92
        elif any(x in self.gpu_txt for x in ["gtx 1050", "gtx 1060", "gtx 9", "rx 5", "iris xe", "vega 7", "vega 8"]):
            return 65
        elif any(x in self.gpu_txt for x in ["uhd", "hd graphics", "vega 3", "radeon graphics", "integrados", "microsoft"]):
            return 28
        return 45

    def _evaluar_ram(self):
        if self.ram <= 4.5:
            return 20
        elif self.ram <= 6.5:
            return 45
        elif self.ram <= 8.5:
            return 68
        elif self.ram <= 12.5:
            return 85
        return 98

    def _detectar_cuello_botella(self):
        menor = min(self.score_cpu, self.score_gpu, self.score_ram)
        if self.score_ram == menor and self.score_ram < 50:
            return "MEMORIA RAM (Riesgo de cierres y tirones por falta de memoria libre)"
        elif self.score_cpu == menor and self.score_cpu < 50:
            return "PROCESADOR / CPU (Cálculo lento de chunks, mundo y entidades)"
        elif self.score_gpu == menor and self.score_gpu < 50:
            return "TARJETA GRÁFICA / GPU (Limitación en renderizado, sombras y resolución)"
        return "EQUILIBRADO (Sin cuellos de botella críticos)"

    def generar_diagnostico_completo(self):
        promedio = round((self.score_cpu + self.score_gpu + self.score_ram) / 3)

        if self.score_ram <= 30 or self.score_cpu <= 30:
            version_ideal = "1.20.1"
            loader_ideal = "Fabric"
        elif promedio < 70:
            version_ideal = "1.21.1"
            loader_ideal = "Fabric"
        else:
            version_ideal = "26.4"
            loader_ideal = "Fabric"

        if self.ram <= 4.5:
            ram_mb = "1536 MB (1.5 GB)"
        elif self.ram <= 6.5:
            ram_mb = "3072 MB (3 GB)"
        elif self.ram <= 8.5:
            ram_mb = "4096 MB (4 GB)"
        else:
            ram_mb = "6144 MB (6 GB)"

        if "RAM" in self.cuello_botella:
            estrategia = "Se eligió 1.20.1 + Fabric y mods de compresión de memoria (FerriteCore) para evitar cierres por falta de RAM."
        elif "CPU" in self.cuello_botella:
            estrategia = "Se priorizaron mods que alivian el procesador (Lithium + Noisium + Entity Culling) y distancias cortas de simulación."
        elif "GPU" in self.cuello_botella:
            estrategia = "Se priorizó Sodium e ImmediatelyFast para acelerar los gráficos integrados sin sobrecargar la tarjeta de video."
        else:
            estrategia = "Tu equipo está bien balanceado; el motor recomienda aprovechar versiones recientes con altos FPS y soporte para shaders."

        return {
            "puntaje_global": promedio,
            "score_cpu": self.score_cpu,
            "score_gpu": self.score_gpu,
            "score_ram": self.score_ram,
            "cuello_botella": self.cuello_botella,
            "version_ideal": version_ideal,
            "loader_ideal": loader_ideal,
            "ram_sugerida": ram_mb,
            "estrategia": estrategia
        }

    def generar_options_txt_dinamico(self):
        if self.score_cpu <= 30 or self.score_ram <= 30:
            chunks, sim_chunks, max_fps = 6, 5, 60
        elif self.score_cpu <= 60:
            chunks, sim_chunks, max_fps = 9, 7, 120
        else:
            chunks, sim_chunks, max_fps = 14, 10, 165

        if self.score_gpu <= 35:
            graficos, sombras, nubes, particulas, luz = 0, "false", '"false"', 2, "false"
        elif self.score_gpu <= 70:
            graficos, sombras, nubes, particulas, luz = 1, "false", '"fast"', 1, "true"
        else:
            graficos, sombras, nubes, particulas, luz = 1, "true", '"true"', 0, "true"

        return (
            f"renderDistance:{chunks}\n"
            f"simulationDistance:{sim_chunks}\n"
            f"graphicsMode:{graficos}\n"
            f"enableVsync:false\n"
            f"maxFps:{max_fps}\n"
            f"particles:{particulas}\n"
            f"entityShadows:{sombras}\n"
            f"ao:{luz}\n"
            f"renderClouds:{nubes}\n"
            f"biomeBlendRadius:{1 if self.score_gpu <= 35 else 3}\n"
            f"entityDistanceScaling:{0.75 if self.score_cpu <= 35 else 1.0}\n"
            f"mipmapLevels:{2 if self.score_gpu <= 35 else 4}\n"
        )

    def obtener_mods_experto(self, version, loader):
        if version.startswith(("1.12", "1.8", "1.7")):
            if loader != "Forge":
                return [], f"⚠ {loader} no existe en {version}. Cambia el cargador a Forge."
            return [
                {"nombre": "FoamFix", "slug": "foamfix", "desc": "Reduce el uso de memoria RAM"},
                {"nombre": "VanillaFix", "slug": "vanillafix", "desc": "Evita cierres y mejora FPS"},
                {"nombre": "Phosphor", "slug": "phosphor-legacy", "desc": "Optimiza la iluminación"},
                {"nombre": "OptiFine (optifine.net)", "slug": None, "desc": "Mejora gráfica para versiones antiguas"}
            ], "En versiones clásicas Forge + OptiFine es el estándar."

        if version.startswith(("1.19", "1.18", "1.17", "1.16", "1.15", "1.14")):
            if loader == "NeoForge":
                return [], f"⚠ NeoForge nació en 1.20.1. Elige Fabric o Forge en {version}."
            if loader == "Fabric":
                return [
                    {"nombre": "Fabric API", "slug": "fabric-api", "desc": "Base obligatoria"},
                    {"nombre": "Sodium", "slug": "sodium", "desc": "Acelera la tarjeta gráfica"},
                    {"nombre": "Lithium", "slug": "lithium", "desc": "Alivia el procesador"},
                    {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Reduce el uso de RAM"},
                    {"nombre": "LazyDFU", "slug": "lazydfu", "desc": "Arranque más rápido"}
                ], "Fabric exprime al máximo esta versión."
            return [
                {"nombre": "Rubidium", "slug": "rubidium", "desc": "Motor gráfico rápido para Forge"},
                {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Ahorra RAM"},
                {"nombre": "Canary", "slug": "canary", "desc": "Optimiza el CPU"},
                {"nombre": "Clumps", "slug": "clumps", "desc": "Agrupa orbes de experiencia"}
            ], "En Forge 1.16-1.19 Rubidium supera a OptiFine."

        if loader == "Fabric":
            mods = [
                {"nombre": "Fabric API", "slug": "fabric-api", "desc": "Requisito base obligatorio"},
                {"nombre": "Sodium", "slug": "sodium", "desc": "Optimiza el renderizado en GPU"},
                {"nombre": "Lithium", "slug": "lithium", "desc": "Reduce la carga del procesador (CPU)"},
                {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Reduce el consumo de memoria RAM"},
                {"nombre": "Entity Culling", "slug": "entityculling", "desc": "Evita dibujar mobs ocultos"},
                {"nombre": "ImmediatelyFast", "slug": "immediatelyfast", "desc": "Optimiza menús y texto"}
            ]
            if self.score_cpu <= 35:
                mods.append({"nombre": "Noisium", "slug": "noisium", "desc": "Acelera la generación de chunks en CPUs lentos"})
            return mods, "Combinación máxima de rendimiento en Fabric moderno."

        if loader == "NeoForge":
            mods = [
                {"nombre": "Sodium", "slug": "sodium", "desc": "Optimiza el renderizado en GPU"},
                {"nombre": "Lithium", "slug": "lithium", "desc": "Optimiza lógica del servidor y CPU"},
                {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Reduce el consumo de memoria RAM"},
                {"nombre": "Entity Culling", "slug": "entityculling", "desc": "Oculta entidades fuera de vista"},
                {"nombre": "ImmediatelyFast", "slug": "immediatelyfast", "desc": "Acelera renderizado de interfaz"}
            ]
            return mods, "NeoForge moderno cuenta con soporte oficial de Sodium y Lithium."

        return [
            {"nombre": "Embeddium", "slug": "embeddium", "desc": "Alternativa estable a Sodium en Forge"},
            {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Ahorra memoria RAM"},
            {"nombre": "Entity Culling", "slug": "entityculling", "desc": "Mejora FPS con muchas entidades"},
            {"nombre": "ModernFix", "slug": "modernfix", "desc": "Corrige fugas de memoria y acelera carga"}
        ], "En Forge 1.20+, Embeddium + ModernFix es la mejor opción."

    def evaluar_combinacion(self, version, loader, ideal):
        if version.startswith(("1.12", "1.8", "1.7")) and loader != "Forge":
            return 0, "#f38ba8", "0 FPS", f"✖ {loader} no es compatible con Minecraft {version}."
        if loader == "NeoForge" and not version.startswith(("1.20", "1.21", "26.")):
            return 0, "#f38ba8", "0 FPS", f"✖ NeoForge no existe para Minecraft {version}."

        if version == ideal["version_ideal"] and loader == ideal["loader_ideal"]:
            porcentaje = 100
            color = "#a6e3a1"
            estado = "✔ Combinación óptima garantizada para las especificaciones de tu PC."
        elif loader == "Fabric":
            porcentaje = 85
            color = "#f9e2af"
            estado = "⚠ Buena opción, aunque la versión elegida exige un poco más a tu equipo."
        else:
            porcentaje = 65
            color = "#fab387"
            estado = "⚠ Cargador más pesado; podrías perder FPS frente a Fabric."

        base_fps = int(ideal["puntaje_global"] * 1.4)
        if loader != "Fabric":
            base_fps = int(base_fps * 0.75)

        fps_texto = f"{max(25, base_fps)} - {max(45, base_fps + 25)} FPS"
        return porcentaje, color, fps_texto, estado

# ==============================================================================
# 3. CONEXIÓN A MODRINTH Y MOJANG
# ==============================================================================
def consultar_mod_modrinth(slug, version_mc, loader_str):
    base = "https://api." + "modrinth.com"
    ruta = f"/v2/project/{slug}/version"
    query = urllib.parse.urlencode({"game_versions": f'["{version_mc}"]', "loaders": f'["{loader_str.lower()}"]'})
    url = f"{base}{ruta}?{query}"
    headers = {"User-Agent": "OptimizadorMC-SE/5.2"}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=12) as resp:
        datos = json.loads(resp.read().decode("utf-8"))
        if not datos:
            return None
        archivos = datos[0].get("files", [])
        for f in archivos:
            if f.get("primary", False):
                return f
        return archivos[0] if archivos else None

def obtener_dependencia_loader(version_mc, loader):
    headers = {"User-Agent": "OptimizadorMC-SE/5.2"}
    if loader == "Fabric":
        try:
            url = "https://meta." + "fabricmc.net/v2/versions/loader"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return "fabric-loader", data[0]["loader"]["version"]
        except Exception:
            return "fabric-loader", "0.18.0"
    elif loader == "NeoForge":
        return "neoforge", "21.1.77" if version_mc == "1.21.1" else "26.1.0"
    return "forge", "47.3.0" if version_mc == "1.20.1" else "52.0.0"

# ==============================================================================
# 4. INTERFAZ GRÁFICA CON PESTAÑAS Y SCROLL RESPONSIVO
# ==============================================================================
class AppRecomendador:
    def __init__(self, root):
        self.root = root
        self.root.title("ModRecomenderMC + Sistema Experto")
        self.root.geometry("720x740")
        self.root.minsize(490, 440)
        self.root.configure(bg="#1e1e2e")
        
        self.hw = detectar_hardware()
        self.experto = CerebroSistemaExperto(self.hw)
        self.ideal = self.experto.generar_diagnostico_completo()
        
        self.hay_internet = True
        self.versiones = self.cargar_todas_las_versiones()
        self.loaders = ["Fabric", "NeoForge", "Forge"]
        
        self.var_version = tk.StringVar(value=self.ideal["version_ideal"])
        self.var_loader = tk.StringVar(value=self.ideal["loader_ideal"])
        self.mods_actuales = []

        self.configurar_estilos_pestanas()
        self.crear_pestanas()
        self.actualizar_pantalla()

    def cargar_todas_las_versiones(self):
        respaldo = [
            "26.4", "26.3", "26.2", "26.1.2", "26.1",
            "1.21.11", "1.21.10", "1.21.5", "1.21.4", "1.21.3", "1.21.1", "1.21",
            "1.20.6", "1.20.4", "1.20.2", "1.20.1", "1.20",
            "1.19.4", "1.19.3", "1.19.2", "1.19",
            "1.18.2", "1.18.1", "1.17.1",
            "1.16.5", "1.16.4", "1.16.1",
            "1.15.2", "1.14.4", "1.12.2", "1.8.9", "1.7.10"
        ]
        try:
            url = "https://piston-meta." + "mojang.com"
            req = urllib.request.Request(url, headers={"User-Agent": "ModRecomenderMC-SE/5.2"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                lista_oficial = [
                    v["id"] for v in data["versions"]
                    if v["type"] == "release" and not v["id"].startswith(("1.0", "1.1.", "1.2.", "1.3.", "1.4.", "1.5.", "1.6."))
                ]
                self.hay_internet = True
                return lista_oficial if lista_oficial else respaldo
        except Exception:
            self.hay_internet = False
            return respaldo

    def configurar_estilos_pestanas(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background="#1e1e2e", borderwidth=0)
        style.configure("TNotebook.Tab", background="#313244", foreground="#cdd6f4", padding=[14, 6], font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#89b4fa")], foreground=[("selected", "#11111b")])

    def crear_pestanas(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)

        # PESTAÑA 1: RECOMENDADOR Y DESCARGA (Con Scrollbar)
        tab1_base = tk.Frame(self.notebook, bg="#1e1e2e")
        self.notebook.add(tab1_base, text=" 🚀 Recomendador y Mods ")

        self.canvas = tk.Canvas(tab1_base, bg="#1e1e2e", highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab1_base, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#1e1e2e")
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.canvas.bind("<Configure>", self.al_redimensionar)
        self.root.bind_all("<MouseWheel>", self.al_usar_rueda)

        self.construir_tab1(self.scrollable_frame)

        # PESTAÑA 2: PANEL DEL SISTEMA EXPERTO
        tab2_base = tk.Frame(self.notebook, bg="#1e1e2e")
        self.notebook.add(tab2_base, text=" 🧠 Diagnóstico Sistema Experto ")
        self.construir_tab2_experto(tab2_base)

    def al_redimensionar(self, event):
        ancho = event.width
        self.canvas.itemconfig(self.canvas_window, width=ancho)
        nuevo_wrap = max(350, ancho - 65)
        self.lbl_nota.config(wraplength=nuevo_wrap)
        self.lbl_indicador.config(wraplength=nuevo_wrap)
        self.lbl_hw_info.config(wraplength=nuevo_wrap)
        if not self.hay_internet:
            self.lbl_offline.config(wraplength=nuevo_wrap)

    def al_usar_rueda(self, event):
        if event.widget != self.txt_mods:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def construir_tab1(self, contenedor):
        tk.Label(contenedor, text="Asistente de Optimización Minecraft", font=("Segoe UI", 15, "bold"), bg="#1e1e2e", fg="#cdd6f4").pack(pady=(10, 4))

        if not self.hay_internet:
            frame_off = tk.Frame(contenedor, bg="#3b261e", highlightbackground="#fab387", highlightthickness=1, padx=10, pady=6)
            frame_off.pack(fill="x", padx=15, pady=4)
            self.lbl_offline = tk.Label(
                frame_off,
                text="⚠ Sin conexión a internet: Se cargó la lista interna de versiones. Puedes usar el diagnóstico experto y copiar la lista sin red.",
                font=("Segoe UI", 8, "bold"), bg="#3b261e", fg="#fab387", justify="left", wraplength=620
            )
            self.lbl_offline.pack(anchor="w")

        # 1. Hardware
        frame_hw = tk.LabelFrame(contenedor, text=" 1. Componentes de esta PC ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#89b4fa", padx=10, pady=6)
        frame_hw.pack(fill="x", padx=15, pady=4)

        info_hw = (
            f"• Sistema: {self.hw['sistema']}   |   RAM Total: {self.hw['ram_gb']} GB (Asignar: {self.ideal['ram_sugerida']})\n"
            f"• Procesador: {self.hw['procesador']} ({self.hw['nucleos']} hilos)\n"
            f"• Gráficos: {self.hw['gpu']}"
        )
        self.lbl_hw_info = tk.Label(frame_hw, text=info_hw, font=("Segoe UI", 9), bg="#181825", fg="#cdd6f4", justify="left", wraplength=620)
        self.lbl_hw_info.pack(anchor="w")

        # 2. BANNER DORADO
        frame_dorado = tk.Frame(contenedor, bg="#3b331e", highlightbackground="#f9e2af", highlightthickness=2, padx=12, pady=8)
        frame_dorado.pack(fill="x", padx=15, pady=6)
        tk.Label(frame_dorado, text="★ CONFIGURACIÓN DORADA CALCULADA POR SISTEMA EXPERTO (100%) ★", font=("Segoe UI", 10, "bold"), bg="#3b331e", fg="#f9e2af").pack(anchor="w")
        tk.Label(frame_dorado, text=f"Versión recomendada: Minecraft {self.ideal['version_ideal']}   •   Cargador ideal: {self.ideal['loader_ideal']}", font=("Segoe UI", 11, "bold"), bg="#3b331e", fg="#ffe699").pack(anchor="w", pady=(2, 0))

        # 3. Selector Libre
        frame_sel = tk.LabelFrame(contenedor, text=" 2. Elige Versión, Cargador y mira la Predicción del Sistema ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#cdd6f4", padx=10, pady=8)
        frame_sel.pack(fill="x", padx=15, pady=4)

        fila_controles = tk.Frame(frame_sel, bg="#181825")
        fila_controles.pack(fill="x")

        tk.Label(fila_controles, text="Versión:", font=("Segoe UI", 9, "bold"), bg="#181825", fg="#cdd6f4").pack(side="left")
        combo_ver = ttk.Combobox(fila_controles, textvariable=self.var_version, values=self.versiones, state="readonly", width=10, font=("Segoe UI", 10, "bold"))
        combo_ver.pack(side="left", padx=(5, 12))
        combo_ver.bind("<<ComboboxSelected>>", lambda e: self.actualizar_pantalla())

        tk.Label(fila_controles, text="Cargador:", font=("Segoe UI", 9, "bold"), bg="#181825", fg="#cdd6f4").pack(side="left")
        combo_loader = ttk.Combobox(fila_controles, textvariable=self.var_loader, values=self.loaders, state="readonly", width=10, font=("Segoe UI", 10, "bold"))
        combo_loader.pack(side="left", padx=(5, 10))
        combo_loader.bind("<<ComboboxSelected>>", lambda e: self.actualizar_pantalla())

        tk.Button(fila_controles, text="★ Opción 100%", font=("Segoe UI", 8, "bold"), bg="#f9e2af", fg="#11111b", relief="flat", padx=8, pady=3, command=self.restaurar_ideal).pack(side="right")

        fila_stats = tk.Frame(frame_sel, bg="#11111b", padx=10, pady=6)
        fila_stats.pack(fill="x", pady=(8, 4))

        self.lbl_porcentaje = tk.Label(fila_stats, text="", font=("Segoe UI", 10, "bold"), bg="#11111b", fg="#f9e2af")
        self.lbl_porcentaje.pack(side="left")

        self.lbl_fps = tk.Label(fila_stats, text="", font=("Segoe UI", 10, "bold"), bg="#11111b", fg="#a6e3a1")
        self.lbl_fps.pack(side="right")

        self.lbl_indicador = tk.Label(frame_sel, text="", font=("Segoe UI", 9), bg="#181825", fg="#cdd6f4", justify="left", wraplength=620)
        self.lbl_indicador.pack(anchor="w", pady=(2, 0))

        # 4. Lista de Mods
        frame_res = tk.LabelFrame(contenedor, text=" 3. Mods Seleccionados por el Sistema Experto ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#a6e3a1", padx=10, pady=8)
        frame_res.pack(fill="x", padx=15, pady=4)

        self.txt_mods = tk.Text(frame_res, height=8, font=("Segoe UI", 9), bg="#11111b", fg="#cdd6f4", relief="flat", padx=10, pady=8)
        self.txt_mods.pack(fill="x")

        self.lbl_nota = tk.Label(frame_res, text="", font=("Segoe UI", 8, "italic"), bg="#181825", fg="#a6adc8", justify="left", wraplength=620)
        self.lbl_nota.pack(anchor="w", pady=(6, 0))

        # 5. Acciones
        frame_acciones = tk.LabelFrame(contenedor, text=" 4. ¿Cómo prefieres obtener estos mods? ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#fab387", padx=10, pady=8)
        frame_acciones.pack(fill="x", padx=15, pady=(4, 15))

        self.progreso = ttk.Progressbar(frame_acciones, orient="horizontal", mode="determinate")
        self.progreso.pack(fill="x", pady=(0, 4))

        self.lbl_estado = tk.Label(frame_acciones, text="Elige una opción: copiar la lista, crear un .mrpack o descargar los .jar en una carpeta.", font=("Segoe UI", 8), bg="#181825", fg="#bac2de")
        self.lbl_estado.pack(anchor="w", pady=(0, 8))

        fila_botones = tk.Frame(frame_acciones, bg="#181825")
        fila_botones.pack(fill="x")

        self.btn_lista = tk.Button(fila_botones, text="📋 Copiar lista", font=("Segoe UI", 9, "bold"), bg="#89b4fa", fg="#11111b", relief="flat", padx=8, pady=7, command=self.copiar_lista)
        self.btn_lista.pack(side="left", expand=True, fill="x", padx=(0, 4))

        self.btn_mrpack = tk.Button(fila_botones, text="📦 Crear .mrpack", font=("Segoe UI", 9, "bold"), bg="#cba6f7", fg="#11111b", relief="flat", padx=8, pady=7, command=self.iniciar_mrpack)
        self.btn_mrpack.pack(side="left", expand=True, fill="x", padx=4)

        self.btn_carpeta = tk.Button(fila_botones, text="⬇ Descargar en carpeta", font=("Segoe UI", 9, "bold"), bg="#a6e3a1", fg="#11111b", relief="flat", padx=8, pady=7, command=self.iniciar_descarga_carpeta)
        self.btn_carpeta.pack(side="left", expand=True, fill="x", padx=(4, 0))

    def construir_tab2_experto(self, contenedor):
        tk.Label(contenedor, text="🧠 Análisis Interno del Sistema Experto", font=("Segoe UI", 14, "bold"), bg="#1e1e2e", fg="#cba6f7").pack(pady=(12, 6))

        # Puntuaciones de Componentes
        frame_scores = tk.LabelFrame(contenedor, text=" Puntuación de Potencia por Componente (1 a 100) ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#89b4fa", padx=12, pady=10)
        frame_scores.pack(fill="x", padx=15, pady=6)

        for nombre, puntaje, color in [
            ("Procesador (CPU)", self.ideal["score_cpu"], "#a6e3a1"),
            ("Tarjeta Gráfica (GPU)", self.ideal["score_gpu"], "#89b4fa"),
            ("Memoria RAM", self.ideal["score_ram"], "#f9e2af"),
            ("PUNTAJE GLOBAL", self.ideal["puntaje_global"], "#cba6f7")
        ]:
            fila = tk.Frame(frame_scores, bg="#181825")
            fila.pack(fill="x", pady=3)
            tk.Label(fila, text=f"{nombre}:", font=("Segoe UI", 9, "bold"), bg="#181825", fg="#cdd6f4", width=22, anchor="w").pack(side="left")
            barra = ttk.Progressbar(fila, orient="horizontal", maximum=100, value=puntaje, length=280)
            barra.pack(side="left", padx=8)
            tk.Label(fila, text=f"{puntaje} / 100", font=("Segoe UI", 9, "bold"), bg="#181825", fg=color).pack(side="left")

        # Cuello de botella y estrategia
        frame_diag = tk.LabelFrame(contenedor, text=" Diagnóstico y Estrategia Aplicada ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#fab387", padx=12, pady=10)
        frame_diag.pack(fill="x", padx=15, pady=6)

        tk.Label(frame_diag, text=f"• Cuello de botella detectado:\n  {self.ideal['cuello_botella']}", font=("Segoe UI", 9, "bold"), bg="#181825", fg="#f38ba8", justify="left", wraplength=620).pack(anchor="w", pady=(0, 6))
        tk.Label(frame_diag, text=f"• Razonamiento del Sistema Experto:\n  {self.ideal['estrategia']}", font=("Segoe UI", 9), bg="#181825", fg="#cdd6f4", justify="left", wraplength=620).pack(anchor="w")

        # Vista previa de options.txt calculado
        frame_opt = tk.LabelFrame(contenedor, text=" Configuración Gráfica Calculada (options.txt para .mrpack) ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#a6e3a1", padx=12, pady=10)
        frame_opt.pack(fill="both", expand=True, padx=15, pady=(6, 15))

        txt_opt = tk.Text(frame_opt, height=9, font=("Consolas", 9), bg="#11111b", fg="#a6e3a1", relief="flat", padx=10, pady=8)
        txt_opt.pack(fill="both", expand=True)
        txt_opt.insert(tk.END, self.experto.generar_options_txt_dinamico())
        txt_opt.config(state="disabled")

    def restaurar_ideal(self):
        self.var_version.set(self.ideal["version_ideal"])
        self.var_loader.set(self.ideal["loader_ideal"])
        self.actualizar_pantalla()

    def actualizar_pantalla(self):
        ver = self.var_version.get()
        loader = self.var_loader.get()
        porcentaje, color, fps_texto, estado = self.experto.evaluar_combinacion(ver, loader, self.ideal)
        
        self.lbl_porcentaje.config(text=f"Recomendación: {porcentaje}%", fg=color)
        self.lbl_fps.config(text=f"FPS estimados (juego solo): {fps_texto}", fg=color)
        self.lbl_indicador.config(text=estado, fg=color)

        self.mods_actuales, nota = self.experto.obtener_mods_experto(ver, loader)
        self.lbl_nota.config(text=f"Consejo del Sistema: {nota}")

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
            messagebox.showwarning("Sin mods disponibles", "Esta combinación no tiene mods automáticos en Modrinth.")
            return

        incluir_config = messagebox.askyesnocancel(
            "Configuración Gráfica del Modpack",
            "¿Quieres incluir la CONFIGURACIÓN GRÁFICA ÓPTIMA (options.txt) calculada por el Sistema Experto (puedes verla en la segunda pestaña)?\n\n"
            "• SÍ: Incluye los ajustes gráficos exactos ya aplicados.\n"
            "• NO: Crea el .mrpack solo con los mods.\n"
            "• CANCELAR: Cancela la operación."
        )
        if incluir_config is None:
            return

        ver = self.var_version.get()
        loader = self.var_loader.get()
        etiqueta = "ConfiguradoExperto" if incluir_config else "SoloMods"
        ruta_archivo = filedialog.asksaveasfilename(defaultextension=".mrpack", initialfile=f"Optimizacion-{loader}-{ver}-{etiqueta}.mrpack", filetypes=[("Modrinth Modpack", "*.mrpack")])
        if not ruta_archivo:
            return

        self.cambiar_estado_botones("disabled")
        threading.Thread(target=self.proceso_mrpack, args=(mods_validos, ver, loader, ruta_archivo, incluir_config), daemon=True).start()

    def proceso_mrpack(self, mods, ver, loader, ruta_archivo, incluir_config):
        total = len(mods)
        self.root.after(0, lambda: self.progreso.config(maximum=total, value=0))
        archivos_index, mods_faltantes = [], []

        for i, mod in enumerate(mods, start=1):
            self.root.after(0, lambda n=mod["nombre"], idx=i: self.lbl_estado.config(text=f"Buscando en Modrinth ({idx}/{total}): {n}..."))
            try:
                info = consultar_mod_modrinth(mod["slug"], ver, loader)
                if info:
                    archivos_index.append({"path": f"mods/{info['filename']}", "hashes": info["hashes"], "env": {"client": "required", "server": "optional"}, "downloads": [info["url"]], "fileSize": info["size"]})
                else:
                    mods_faltantes.append(mod["nombre"])
            except Exception:
                mods_faltantes.append(mod["nombre"])
            self.root.after(0, lambda idx=i: self.progreso.config(value=idx))

        if not archivos_index:
            self.root.after(0, lambda: self.lbl_estado.config(text="✖ No se encontraron mods disponibles para esa versión o no hay internet."))
            self.root.after(0, lambda: messagebox.showerror("Sin mods disponibles", f"No hay mods en Modrinth para Minecraft {ver} ({loader}) o no tienes internet."))
            self.root.after(0, lambda: self.cambiar_estado_botones("normal"))
            return

        loader_key, loader_ver = obtener_dependencia_loader(ver, loader)
        manifest = {"formatVersion": 1, "game": "minecraft", "versionId": "1.0.0", "name": f"Optimizacion Experta ({loader} {ver})", "summary": "Modpack generado por ModRecomenderMC Sistema Experto", "files": archivos_index, "dependencies": {"minecraft": ver, loader_key: loader_ver}}

        try:
            with zipfile.ZipFile(ruta_archivo, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("modrinth.index.json", json.dumps(manifest, indent=2))
                if incluir_config:
                    zf.writestr("overrides/options.txt", self.experto.generar_options_txt_dinamico())
            aviso = f"\n\n⚠ Omitidos (aún no disponibles en {ver}):\n• " + "\n• ".join(mods_faltantes) if mods_faltantes else ""
            self.root.after(0, lambda: self.lbl_estado.config(text=f"¡Listo! .mrpack creado con {len(archivos_index)} mods."))
            self.root.after(0, lambda: messagebox.showinfo("Modpack Creado", f"Archivo guardado en:\n{ruta_archivo}{aviso}"))
        except Exception as e:
            self.root.after(0, lambda err=str(e): messagebox.showerror("Error", f"No se pudo guardar:\n{err}"))
        finally:
            self.root.after(0, lambda: self.cambiar_estado_botones("normal"))

    def iniciar_descarga_carpeta(self):
        mods_validos = [m for m in self.mods_actuales if m["slug"]]
        if not mods_validos:
            messagebox.showwarning("Sin mods disponibles", "Esta combinación no tiene mods automáticos en Modrinth.")
            return
        carpeta = filedialog.askdirectory(title="Elige la carpeta donde guardar los mods")
        if not carpeta:
            return
        ver, loader = self.var_version.get(), self.var_loader.get()
        self.cambiar_estado_botones("disabled")
        threading.Thread(target=self.proceso_descarga_carpeta, args=(mods_validos, ver, loader, carpeta), daemon=True).start()

    def proceso_descarga_carpeta(self, mods, ver, loader, carpeta):
        total = len(mods)
        self.root.after(0, lambda: self.progreso.config(maximum=total, value=0))
        exitosos, mods_faltantes = 0, []
        headers = {"User-Agent": "OptimizadorMC-SE/5.2"}

        for i, mod in enumerate(mods, start=1):
            self.root.after(0, lambda n=mod["nombre"], idx=i: self.lbl_estado.config(text=f"Descargando ({idx}/{total}): {n}..."))
            try:
                info = consultar_mod_modrinth(mod["slug"], ver, loader)
                if info:
                    req = urllib.request.Request(info["url"], headers=headers)
                    with urllib.request.urlopen(req, timeout=25) as resp:
                        with open(os.path.join(carpeta, info["filename"]), "wb") as f:
                            f.write(resp.read())
                    exitosos += 1
                else:
                    mods_faltantes.append(mod["nombre"])
            except Exception:
                mods_faltantes.append(mod["nombre"])
            self.root.after(0, lambda idx=i: self.progreso.config(value=idx))

        if exitosos == 0:
            self.root.after(0, lambda: self.lbl_estado.config(text="✖ Error al descargar mods o sin internet."))
            self.root.after(0, lambda: messagebox.showerror("Error", f"No hay mods disponibles para {ver} ({loader}) o no hay internet."))
        else:
            aviso = f"\n\n⚠ No disponibles en {ver}:\n• " + "\n• ".join(mods_faltantes) if mods_faltantes else ""
            self.root.after(0, lambda: self.lbl_estado.config(text=f"¡Listo! Se descargaron {exitosos} de {total} mods."))
            self.root.after(0, lambda: messagebox.showinfo("Descarga Completa", f"Se descargaron {exitosos} mods en:\n{carpeta}{aviso}"))
        self.root.after(0, lambda: self.cambiar_estado_botones("normal"))

if __name__ == "__main__":
    root = tk.Tk()
    app = AppRecomendador(root)
    root.mainloop()
