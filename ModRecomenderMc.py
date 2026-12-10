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
# 1. DETECCIÓN DE HARDWARE (CPU, RAM, GPU Y VRAM EN WINDOWS)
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
    vram_gb = 0.0

    if platform.system() == "Windows":
        try:
            cmd_cpu = "wmic cpu get name"
            salida_cpu = subprocess.check_output(cmd_cpu, shell=True).decode(errors="ignore")
            lineas_cpu = [l.strip() for l in salida_cpu.split("\n") if l.strip() and "Name" not in l]
            if lineas_cpu:
                procesador = lineas_cpu[0]
        except Exception:
            pass

        try:
            cmd_gpu = "wmic path win32_VideoController get name"
            salida_gpu = subprocess.check_output(cmd_gpu, shell=True).decode(errors="ignore")
            lineas_gpu = [l.strip() for l in salida_gpu.split("\n") if l.strip() and "Name" not in l]
            if lineas_gpu:
                gpu = " / ".join(lineas_gpu)
        except Exception:
            pass

        try:
            cmd_vram = "wmic path win32_VideoController get AdapterRAM"
            salida_vram = subprocess.check_output(cmd_vram, shell=True).decode(errors="ignore")
            valores = [int(l.strip()) for l in salida_vram.split("\n") if l.strip().isdigit()]
            if valores:
                vram_gb = round(max(valores) / (1024 ** 3), 1)
        except Exception:
            pass

    return {
        "sistema": sistema,
        "procesador": procesador,
        "nucleos": nucleos,
        "ram_gb": ram_gb,
        "gpu": gpu,
        "vram_gb": vram_gb
    }

# ==============================================================================
# 2. CATÁLOGO DE LOS 20 SHADERS MÁS OPTIMIZADOS (MODRINTH)
# ==============================================================================
CATALOGO_20_SHADERS = [
    {"nombre": "MakeUp - Ultra Fast", "slug": "makeup-ultra-fast-shaders", "min_gpu": 20, "nivel": "Ultra Ligero", "desc": "El rey del rendimiento; luce genial incluso en gráficas integradas."},
    {"nombre": "Builders QOL", "slug": "builders-qol-shaders", "min_gpu": 20, "nivel": "Ultra Ligero", "desc": "Colores limpios, agua clara y reflejos sin sombras pesadas."},
    {"nombre": "Tea Shaders", "slug": "tea-shaders", "min_gpu": 22, "nivel": "Ultra Ligero", "desc": "Estética vanilla mejorada con mínimo impacto en FPS."},
    {"nombre": "Potato Shaders", "slug": "potato-shaders", "min_gpu": 22, "nivel": "Ultra Ligero", "desc": "Diseñado específicamente para laptops de gama baja."},
    {"nombre": "Mellow Shader", "slug": "mellow", "min_gpu": 25, "nivel": "Ultra Ligero", "desc": "Iluminación cálida y suave con altísima tasa de cuadros."},
    {"nombre": "Vanilla Plus Shader", "slug": "vanilla-plus-shader", "min_gpu": 28, "nivel": "Muy Ligero", "desc": "Nubes volumétricas ligeras y sombras suaves estilo original."},
    {"nombre": "Sildur's Enhanced Default", "slug": "sildurs-enhanced-default", "min_gpu": 30, "nivel": "Muy Ligero", "desc": "Mantiene el estilo clásico agregando sombras y reflejos rápidos."},
    {"nombre": "Super Duper Vanilla", "slug": "super-duper-vanilla", "min_gpu": 35, "nivel": "Ligero", "desc": "Inspirado en los trailers oficiales, muy bien optimizado."},
    {"nombre": "Miniature Shader", "slug": "miniature-shader", "min_gpu": 35, "nivel": "Ligero", "desc": "Sombras nítidas tipo maqueta con bajo consumo de GPU."},
    {"nombre": "BSL Shaders (Perfil Bajo)", "slug": "bsl-shaders", "min_gpu": 45, "nivel": "Medio", "desc": "Iluminación cinematográfica personalizable con gran rendimiento."},
    {"nombre": "Complementary Shaders - Reimagined", "slug": "complementary-reimagined", "min_gpu": 50, "nivel": "Medio", "desc": "El equilibrio perfecto entre belleza visual y optimización."},
    {"nombre": "Complementary Shaders - Unbound", "slug": "complementary-unbound", "min_gpu": 55, "nivel": "Medio", "desc": "Nubes realistas y agua cristalina manteniendo buenos FPS."},
    {"nombre": "Solas Shader", "slug": "solas-shader", "min_gpu": 55, "nivel": "Medio", "desc": "Colores vibrantes, auroras boreales y excelente rendimiento."},
    {"nombre": "Pastel Shaders", "slug": "pastel-shaders", "min_gpu": 55, "nivel": "Medio", "desc": "Tonos suaves y estética limpia con buena fluidez."},
    {"nombre": "Photon Shader", "slug": "photon-shader", "min_gpu": 65, "nivel": "Medio-Alto", "desc": "Iluminación global moderna y nubes volumétricas rápidas."},
    {"nombre": "Bliss Shader", "slug": "bliss-shader", "min_gpu": 65, "nivel": "Medio-Alto", "desc": "Clima dinámico, niebla atmosférica y gran optimización."},
    {"nombre": "Astralex (BSL Edit)", "slug": "astralex", "min_gpu": 70, "nivel": "Alto", "desc": "Efectos espaciales y reflejos avanzados para GPUs dedicadas."},
    {"nombre": "Insanity Shader", "slug": "insanity-shader", "min_gpu": 70, "nivel": "Alto", "desc": "Ambientación oscura y niebla densa con rendimiento estable."},
    {"nombre": "Rethinking Voxels", "slug": "rethinking-voxels", "min_gpu": 85, "nivel": "Exigente (VRAM)", "desc": "Iluminación por bloques con trazado de rayos ligero para GPUs potentes."},
    {"nombre": "IterationT / Kappa (Alta Gama)", "slug": "kappa-shader", "min_gpu": 88, "nivel": "Exigente (VRAM)", "desc": "Realismo extremo que aprovecha al máximo tarjetas RTX/RX."}
]

# ==============================================================================
# 3. MOTOR DE SISTEMA EXPERTO (BASADO EN REGLAS, 0 MB EXTRA DE RAM)
# ==============================================================================
class CerebroSistemaExperto:
    def __init__(self, hw):
        self.hw = hw
        self.ram = hw["ram_gb"]
        self.nucleos = hw["nucleos"]
        self.vram = hw["vram_gb"]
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
        if any(x in self.gpu_txt for x in ["rtx", "rx 6", "rx 7", "rx 8", "gtx 16", "gtx 1070", "gtx 1080", "arc a7"]):
            return 92
        elif any(x in self.gpu_txt for x in ["gtx 1050", "gtx 1060", "gtx 9", "rx 5", "iris xe", "vega 7", "vega 8", "arc"]):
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
            estrategia = "Se eligió 1.20.1 + Fabric con FerriteCore, ModernFix y BadOptimizations para evitar cierres por falta de RAM."
        elif "CPU" in self.cuello_botella:
            estrategia = "Se priorizaron Lithium, Noisium, ScalableLux y Entity Culling para aliviar el procesador en cálculos de mundo y luz."
        elif "GPU" in self.cuello_botella:
            estrategia = "Se priorizó Sodium, Sodium Extra, ImmediatelyFast y RenderScale para exprimir los gráficos integrados."
        else:
            estrategia = "Equipo potente y balanceado: se activó el paquete completo con C2ME multihilo y uso intensivo de VRAM dedicada."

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
            chunks, sim_chunks, max_fps = 16, 10, 165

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

    def obtener_mods_experto(self, version, loader, incluir_shaders=False):
        if version.startswith(("1.12", "1.8", "1.7")):
            if loader != "Forge":
                return [], f"⚠ {loader} no existe en {version}. Cambia el cargador a Forge."
            return [
                {"nombre": "FoamFix", "slug": "foamfix", "desc": "Reduce el uso de memoria RAM"},
                {"nombre": "VanillaFix", "slug": "vanillafix", "desc": "Evita cierres y mejora FPS"},
                {"nombre": "Phosphor", "slug": "phosphor-legacy", "desc": "Optimiza el motor de iluminación"},
                {"nombre": "Clumps", "slug": "clumps", "desc": "Agrupa orbes de experiencia para evitar lag"},
                {"nombre": "OptiFine (optifine.net)", "slug": None, "desc": "Mejora gráfica y soporte de shaders en versiones antiguas"}
            ], "En versiones clásicas Forge + FoamFix + OptiFine es el estándar."

        if version.startswith(("1.19", "1.18", "1.17", "1.16", "1.15", "1.14")):
            if loader == "NeoForge":
                return [], f"⚠ NeoForge nació en 1.20.1. Elige Fabric o Forge en {version}."
            if loader == "Fabric":
                mods = [
                    {"nombre": "Fabric API", "slug": "fabric-api", "desc": "Base obligatoria para mods de Fabric"},
                    {"nombre": "Mod Menu", "slug": "modmenu", "desc": "Menú visual para configurar todos los mods"},
                    {"nombre": "Sodium", "slug": "sodium", "desc": "Acelera el renderizado de la GPU"},
                    {"nombre": "Reese's Sodium Options", "slug": "reeses-sodium-options", "desc": "Interfaz mejorada y rápida para opciones de video"},
                    {"nombre": "Sodium Extra", "slug": "sodium-extra", "desc": "Control de animaciones, partículas y niebla"},
                    {"nombre": "Lithium", "slug": "lithium", "desc": "Optimiza física, IA de mobs y CPU"},
                    {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Reduce drásticamente el uso de RAM"},
                    {"nombre": "Entity Culling", "slug": "entityculling", "desc": "No renderiza entidades ocultas"},
                    {"nombre": "Enhanced Block Entities", "slug": "ebe", "desc": "Acelera cofres, carteles y camas"},
                    {"nombre": "LazyDFU", "slug": "lazydfu", "desc": "Acelera el inicio del juego"},
                    {"nombre": "Krypton", "slug": "krypton", "desc": "Optimiza la red y paquetes en servidores"},
                    {"nombre": "Clumps", "slug": "clumps", "desc": "Agrupa orbes de experiencia"}
                ]
                if incluir_shaders:
                    mods.append({"nombre": "Iris Shaders", "slug": "iris", "desc": "Motor de shaders compatible con Sodium"})
                if self.nucleos >= 4 and self.ram >= 6.0:
                    mods.append({"nombre": "C2ME (Fabric)", "slug": "c2me-fabric", "desc": "Generación de chunks multihilo en CPU"})
                return mods, "Fabric exprime al máximo las versiones 1.16 - 1.19."

            mods_forge_mid = [
                {"nombre": "Rubidium", "slug": "rubidium", "desc": "Motor gráfico rápido para Forge"},
                {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Ahorra memoria RAM"},
                {"nombre": "Canary", "slug": "canary", "desc": "Optimiza el procesador (CPU)"},
                {"nombre": "Entity Culling", "slug": "entityculling", "desc": "Oculta entidades fuera de vista"},
                {"nombre": "ModernFix", "slug": "modernfix", "desc": "Reduce consumo de RAM y tiempos de carga"},
                {"nombre": "Clumps", "slug": "clumps", "desc": "Agrupa orbes de experiencia"}
            ]
            if incluir_shaders:
                mods_forge_mid.append({"nombre": "Oculus", "slug": "oculus", "desc": "Motor de shaders para Rubidium/Embeddium en Forge"})
            return mods_forge_mid, "En Forge 1.16-1.19 Rubidium + ModernFix supera a OptiFine."

        if loader == "Fabric":
            mods = [
                {"nombre": "Fabric API", "slug": "fabric-api", "desc": "Requisito base obligatorio"},
                {"nombre": "Mod Menu", "slug": "modmenu", "desc": "Permite configurar los mods dentro del juego"},
                {"nombre": "Sodium", "slug": "sodium", "desc": "Motor gráfico principal de alto rendimiento"},
                {"nombre": "Reese's Sodium Options", "slug": "reeses-sodium-options", "desc": "Organiza y acelera el menú de ajustes gráficos"},
                {"nombre": "Sodium Extra", "slug": "sodium-extra", "desc": "Desactiva animaciones pesadas, niebla y partículas"},
                {"nombre": "Lithium", "slug": "lithium", "desc": "Optimiza lógica interna y procesador (CPU)"},
                {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Comprime datos y ahorra hasta 45% de RAM"},
                {"nombre": "ModernFix", "slug": "modernfix", "desc": "Corrige fugas de memoria y acelera carga"},
                {"nombre": "ImmediatelyFast", "slug": "immediatelyfast", "desc": "Acelera menús, texto, partículas y HUD"},
                {"nombre": "Entity Culling", "slug": "entityculling", "desc": "Evita dibujar mobs detrás de paredes"},
                {"nombre": "Better Block Entities (BBE)", "slug": "better-block-entities", "desc": "Multiplica FPS con cofres, camas y carteles"},
                {"nombre": "BadOptimizations", "slug": "badoptimizations", "desc": "Micro-optimizaciones de cielo, luz y ticks"},
                {"nombre": "ScalableLux", "slug": "scalablelux", "desc": "Motor de iluminación ultrarrápido"},
                {"nombre": "Noisium", "slug": "noisium", "desc": "Acelera la generación de terreno y chunks"},
                {"nombre": "MoreCulling", "slug": "moreculling", "desc": "Oculta caras innecesarias de bloques y hojas"},
                {"nombre": "Krypton", "slug": "krypton", "desc": "Optimiza la pila de red para menos lag"},
                {"nombre": "Clumps", "slug": "clumps", "desc": "Agrupa orbes de experiencia en uno solo"}
            ]
            if incluir_shaders:
                mods.append({"nombre": "Iris Shaders", "slug": "iris", "desc": "Motor de shaders ultrarrápido compatible con Sodium"})
            if self.nucleos >= 4 and self.ram >= 6.0:
                mods.append({"nombre": "C2ME (Fabric)", "slug": "c2me-fabric", "desc": "Carga de chunks en paralelo usando todos los núcleos"})
            if self.score_gpu >= 75:
                if any(x in self.gpu_txt for x in ["rtx", "gtx 16"]):
                    mods.append({"nombre": "Nvidium", "slug": "nvidium", "desc": "Usa Mesh Shaders y VRAM para renderizar chunks masivos"})
                mods.append({"nombre": "Distant Horizons", "slug": "distanthorizons", "desc": "Usa la GPU/VRAM para dibujar horizontes lejanos (LOD)"})
            if self.score_gpu <= 65:
                mods.append({"nombre": "RenderScale", "slug": "renderscale", "desc": "Escala la resolución 3D (FSR) sin afectar los menús"})
            return mods, f"Suite completa de {len(mods)} mods optimizada para Fabric moderno."

        if loader == "NeoForge":
            mods = [
                {"nombre": "Sodium", "slug": "sodium", "desc": "Motor gráfico principal de alto rendimiento"},
                {"nombre": "Lithium", "slug": "lithium", "desc": "Optimiza lógica del servidor y procesador (CPU)"},
                {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Ahorra hasta un 45% de memoria RAM"},
                {"nombre": "ModernFix", "slug": "modernfix", "desc": "Optimiza uso de memoria y velocidad de arranque"},
                {"nombre": "ImmediatelyFast", "slug": "immediatelyfast", "desc": "Acelera renderizado de interfaces, texto y entidades"},
                {"nombre": "Entity Culling", "slug": "entityculling", "desc": "Oculta entidades fuera de vista"},
                {"nombre": "Clumps", "slug": "clumps", "desc": "Agrupa orbes de experiencia"}
            ]
            if incluir_shaders:
                mods.append({"nombre": "Iris Shaders", "slug": "iris", "desc": "Motor de shaders compatible con Sodium en NeoForge"})
            return mods, "NeoForge moderno cuenta con soporte oficial de Sodium y Lithium."

        mods_forge = [
            {"nombre": "Embeddium", "slug": "embeddium", "desc": "Alternativa estable a Sodium en Forge"},
            {"nombre": "FerriteCore", "slug": "ferrite-core", "desc": "Ahorra memoria RAM"},
            {"nombre": "Entity Culling", "slug": "entityculling", "desc": "Mejora FPS con muchas entidades"},
            {"nombre": "ModernFix", "slug": "modernfix", "desc": "Corrige fugas de memoria y acelera carga"},
            {"nombre": "ImmediatelyFast", "slug": "immediatelyfast", "desc": "Acelera interfaces y texto"},
            {"nombre": "Clumps", "slug": "clumps", "desc": "Agrupa orbes de experiencia"}
        ]
        if incluir_shaders:
            mods_forge.append({"nombre": "Oculus", "slug": "oculus", "desc": "Motor de shaders compatible con Embeddium"})
        return mods_forge, "En Forge 1.20+, Embeddium + ModernFix es la mejor opción."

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
# 4. CONEXIÓN A MODRINTH Y MOJANG
# ==============================================================================
def consultar_recurso_modrinth(slug, version_mc, loader_str=None):
    base = "https://api." + "modrinth.com"
    ruta = f"/v2/project/{slug}/version"
    params = {"game_versions": f'["{version_mc}"]'}
    if loader_str:
        params["loaders"] = f'["{loader_str.lower()}"]'
    query = urllib.parse.urlencode(params)
    url = f"{base}{ruta}?{query}"
    headers = {"User-Agent": "OptimizadorMC-SE/7.0"}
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
    headers = {"User-Agent": "OptimizadorMC-SE/7.0"}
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
# 5. INTERFAZ GRÁFICA OSCURA (CATPPUCCIN MOCHA) CON PESTAÑAS Y SCROLL
# ==============================================================================
class AppRecomendador:
    def __init__(self, root):
        self.root = root
        self.root.title("ModRecomenderMC + Sistema Experto")
        self.root.geometry("740x760")
        self.root.minsize(510, 460)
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
        self.vars_shaders = {}

        self.configurar_estilos_oscuros()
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
            req = urllib.request.Request(url, headers={"User-Agent": "ModRecomenderMC-SE/7.0"})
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

    def configurar_estilos_oscuros(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background="#1e1e2e", borderwidth=0)
        style.configure("TNotebook.Tab", background="#313244", foreground="#cdd6f4", padding=[14, 6], font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#89b4fa")], foreground=[("selected", "#11111b")])
        style.configure("TCombobox", fieldbackground="#313244", background="#45475a", foreground="#cdd6f4", arrowcolor="#cdd6f4")
        style.map("TCombobox", fieldbackground=[("readonly", "#313244")], foreground=[("readonly", "#cdd6f4")], selectbackground=[("readonly", "#89b4fa")], selectforeground=[("readonly", "#11111b")])
        style.configure("Horizontal.TProgressbar", troughcolor="#313244", background="#a6e3a1", borderwidth=0, thickness=10)
        style.configure("Vertical.TScrollbar", background="#313244", troughcolor="#181825", arrowcolor="#cdd6f4", borderwidth=0)

    def crear_pestanas(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)

        # PESTAÑA 1: RECOMENDADOR Y MODS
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

        self.construir_tab1(self.scrollable_frame)

        # PESTAÑA 2: CATÁLOGO DE 20 SHADERS
        tab2_base = tk.Frame(self.notebook, bg="#1e1e2e")
        self.notebook.add(tab2_base, text=" ✨ Shaders (20 Opciones) ")
        self.construir_tab_shaders(tab2_base)

        # PESTAÑA 3: PANEL DEL SISTEMA EXPERTO
        tab3_base = tk.Frame(self.notebook, bg="#1e1e2e")
        self.notebook.add(tab3_base, text=" 🧠 Diagnóstico Experto ")
        self.construir_tab_experto(tab3_base)

        self.root.bind_all("<MouseWheel>", self.al_usar_rueda)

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
        pestana_actual = self.notebook.index(self.notebook.select())
        if pestana_actual == 0 and event.widget != self.txt_mods:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        elif pestana_actual == 1:
            self.canvas_sh.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def construir_tab1(self, contenedor):
        tk.Label(contenedor, text="Asistente de Optimización Minecraft", font=("Segoe UI", 15, "bold"), bg="#1e1e2e", fg="#cdd6f4").pack(pady=(10, 4))

        if not self.hay_internet:
            frame_off = tk.Frame(contenedor, bg="#3b261e", highlightbackground="#fab387", highlightthickness=1, padx=10, pady=6)
            frame_off.pack(fill="x", padx=15, pady=4)
            self.lbl_offline = tk.Label(
                frame_off,
                text="⚠ Sin conexión a internet: Se cargó la lista interna de versiones. Puedes usar el diagnóstico experto y copiar la lista sin red.",
                font=("Segoe UI", 8, "bold"), bg="#3b261e", fg="#fab387", justify="left", wraplength=640
            )
            self.lbl_offline.pack(anchor="w")

        # 1. Hardware
        frame_hw = tk.LabelFrame(contenedor, text=" 1. Componentes de esta PC ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#89b4fa", padx=10, pady=6)
        frame_hw.pack(fill="x", padx=15, pady=4)

        vram_txt = f" ({self.hw['vram_gb']} GB VRAM)" if self.hw["vram_gb"] > 0 else ""
        info_hw = (
            f"• Sistema: {self.hw['sistema']}   |   RAM Total: {self.hw['ram_gb']} GB (Asignar: {self.ideal['ram_sugerida']})\n"
            f"• Procesador: {self.hw['procesador']} ({self.hw['nucleos']} hilos)\n"
            f"• Gráficos: {self.hw['gpu']}{vram_txt}"
        )
        self.lbl_hw_info = tk.Label(frame_hw, text=info_hw, font=("Segoe UI", 9), bg="#181825", fg="#cdd6f4", justify="left", wraplength=640)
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

        tk.Button(fila_controles, text="★ Opción 100%", font=("Segoe UI", 8, "bold"), bg="#f9e2af", fg="#11111b", relief="flat", padx=8, pady=3, cursor="hand2", command=self.restaurar_ideal).pack(side="right")

        fila_stats = tk.Frame(frame_sel, bg="#11111b", padx=10, pady=6)
        fila_stats.pack(fill="x", pady=(8, 4))

        self.lbl_porcentaje = tk.Label(fila_stats, text="", font=("Segoe UI", 10, "bold"), bg="#11111b", fg="#f9e2af")
        self.lbl_porcentaje.pack(side="left")

        self.lbl_fps = tk.Label(fila_stats, text="", font=("Segoe UI", 10, "bold"), bg="#11111b", fg="#a6e3a1")
        self.lbl_fps.pack(side="right")

        self.lbl_indicador = tk.Label(frame_sel, text="", font=("Segoe UI", 9), bg="#181825", fg="#cdd6f4", justify="left", wraplength=640)
        self.lbl_indicador.pack(anchor="w", pady=(2, 0))

        # 4. Lista de Mods
        frame_res = tk.LabelFrame(contenedor, text=" 3. Mods Seleccionados por el Sistema Experto ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#a6e3a1", padx=10, pady=8)
        frame_res.pack(fill="x", padx=15, pady=4)

        self.txt_mods = tk.Text(frame_res, height=9, font=("Segoe UI", 9), bg="#11111b", fg="#cdd6f4", relief="flat", padx=10, pady=8)
        self.txt_mods.pack(fill="x")

        self.lbl_nota = tk.Label(frame_res, text="", font=("Segoe UI", 8, "italic"), bg="#181825", fg="#a6adc8", justify="left", wraplength=640)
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

        self.btn_lista = tk.Button(fila_botones, text="📋 Copiar lista", font=("Segoe UI", 9, "bold"), bg="#89b4fa", fg="#11111b", relief="flat", padx=8, pady=7, cursor="hand2", command=self.copiar_lista)
        self.btn_lista.pack(side="left", expand=True, fill="x", padx=(0, 4))

        self.btn_mrpack = tk.Button(fila_botones, text="📦 Crear .mrpack", font=("Segoe UI", 9, "bold"), bg="#cba6f7", fg="#11111b", relief="flat", padx=8, pady=7, cursor="hand2", command=self.iniciar_mrpack)
        self.btn_mrpack.pack(side="left", expand=True, fill="x", padx=4)

        self.btn_carpeta = tk.Button(fila_botones, text="⬇ Descargar en carpeta", font=("Segoe UI", 9, "bold"), bg="#a6e3a1", fg="#11111b", relief="flat", padx=8, pady=7, cursor="hand2", command=self.iniciar_descarga_carpeta)
        self.btn_carpeta.pack(side="left", expand=True, fill="x", padx=(4, 0))

    def construir_tab_shaders(self, contenedor):
        tk.Label(contenedor, text="✨ Catálogo de 20 Shaders Optimizados", font=("Segoe UI", 14, "bold"), bg="#1e1e2e", fg="#f9e2af").pack(pady=(12, 2))
        tk.Label(contenedor, text="Marca los shaders que quieras incluir; el sistema añadirá Iris/Oculus automáticamente.", font=("Segoe UI", 9), bg="#1e1e2e", fg="#a6adc8").pack(pady=(0, 8))

        marco_scroll = tk.Frame(contenedor, bg="#181825", highlightbackground="#313244", highlightthickness=1)
        marco_scroll.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        self.canvas_sh = tk.Canvas(marco_scroll, bg="#181825", highlightthickness=0)
        sb_sh = ttk.Scrollbar(marco_scroll, orient="vertical", command=self.canvas_sh.yview)
        frame_lista = tk.Frame(self.canvas_sh, bg="#181825")
        frame_lista.bind("<Configure>", lambda e: self.canvas_sh.configure(scrollregion=self.canvas_sh.bbox("all")))
        self.canvas_sh.create_window((0, 0), window=frame_lista, anchor="nw")
        self.canvas_sh.configure(yscrollcommand=sb_sh.set)
        self.canvas_sh.pack(side="left", fill="both", expand=True)
        sb_sh.pack(side="right", fill="y")

        for sh in CATALOGO_20_SHADERS:
            var = tk.BooleanVar(value=False)
            self.vars_shaders[sh["slug"]] = (var, sh)
            apto = self.ideal["score_gpu"] >= sh["min_gpu"]
            color_badge = "#a6e3a1" if apto else "#f38ba8"
            etiqueta_apto = "✔ Recomendado para tu GPU" if apto else "⚠ Exigente para tu GPU"

            fila = tk.Frame(frame_lista, bg="#11111b", padx=10, pady=6)
            fila.pack(fill="x", padx=8, pady=4)

            cb = tk.Checkbutton(
                fila, text=f"{sh['nombre']}  [{sh['nivel']}]", variable=var,
                font=("Segoe UI", 9, "bold"), bg="#11111b", fg="#cdd6f4",
                selectcolor="#313244", activebackground="#11111b", activeforeground="#f9e2af",
                command=self.actualizar_pantalla
            )
            cb.pack(anchor="w")

            tk.Label(fila, text=f"   {sh['desc']}  •  {etiqueta_apto}", font=("Segoe UI", 8), bg="#11111b", fg=color_badge, wraplength=620, justify="left").pack(anchor="w")

    def construir_tab_experto(self, contenedor):
        tk.Label(contenedor, text="🧠 Análisis Interno del Sistema Experto", font=("Segoe UI", 14, "bold"), bg="#1e1e2e", fg="#cba6f7").pack(pady=(12, 6))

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

        frame_diag = tk.LabelFrame(contenedor, text=" Diagnóstico y Estrategia Aplicada ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#fab387", padx=12, pady=10)
        frame_diag.pack(fill="x", padx=15, pady=6)

        tk.Label(frame_diag, text=f"• Cuello de botella detectado:\n  {self.ideal['cuello_botella']}", font=("Segoe UI", 9, "bold"), bg="#181825", fg="#f38ba8", justify="left", wraplength=640).pack(anchor="w", pady=(0, 6))
        tk.Label(frame_diag, text=f"• Razonamiento del Sistema Experto:\n  {self.ideal['estrategia']}", font=("Segoe UI", 9), bg="#181825", fg="#cdd6f4", justify="left", wraplength=640).pack(anchor="w")

        frame_opt = tk.LabelFrame(contenedor, text=" Configuración Gráfica Calculada (options.txt para .mrpack) ", font=("Segoe UI", 10, "bold"), bg="#181825", fg="#a6e3a1", padx=12, pady=10)
        frame_opt.pack(fill="both", expand=True, padx=15, pady=(6, 15))

        txt_opt = tk.Text(frame_opt, height=9, font=("Consolas", 9), bg="#11111b", fg="#a6e3a1", relief="flat", padx=10, pady=8)
        txt_opt.pack(fill="both", expand=True)
        txt_opt.insert(tk.END, self.experto.generar_options_txt_dinamico())
        txt_opt.config(state="disabled")

    def obtener_shaders_seleccionados(self):
        return [sh for var, sh in self.vars_shaders.values() if var.get()]

    def restaurar_ideal(self):
        self.var_version.set(self.ideal["version_ideal"])
        self.var_loader.set(self.ideal["loader_ideal"])
        self.actualizar_pantalla()

    def actualizar_pantalla(self):
        ver = self.var_version.get()
        loader = self.var_loader.get()
        shaders_sel = self.obtener_shaders_seleccionados()
        incluir_sh = len(shaders_sel) > 0

        porcentaje, color, fps_texto, estado = self.experto.evaluar_combinacion(ver, loader, self.ideal)
        
        self.lbl_porcentaje.config(text=f"Recomendación: {porcentaje}%", fg=color)
        self.lbl_fps.config(text=f"FPS estimados (juego solo): {fps_texto}", fg=color)
        self.lbl_indicador.config(text=estado, fg=color)

        self.mods_actuales, nota = self.experto.obtener_mods_experto(ver, loader, incluir_sh)
        self.lbl_nota.config(text=f"Consejo del Sistema: {nota}")

        self.txt_mods.config(state="normal")
        self.txt_mods.delete("1.0", tk.END)
        if not self.mods_actuales:
            self.txt_mods.insert(tk.END, nota)
        else:
            lineas = [f"• {m['nombre']} — {m['desc']}" for m in self.mods_actuales]
            if shaders_sel:
                lineas.append("\n✨ Shaders seleccionados:")
                for sh in shaders_sel:
                    lineas.append(f"• {sh['nombre']} [{sh['nivel']}]")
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
            "¿Quieres incluir la CONFIGURACIÓN GRÁFICA ÓPTIMA (options.txt) calculada por el Sistema Experto (puedes verla en la tercera pestaña)?\n\n"
            "• SÍ: Incluye los ajustes gráficos exactos ya aplicados.\n"
            "• NO: Crea el .mrpack solo con los mods.\n"
            "• CANCELAR: Cancela la operación."
        )
        if incluir_config is None:
            return

        ver = self.var_version.get()
        loader = self.var_loader.get()
        shaders_sel = self.obtener_shaders_seleccionados()
        etiqueta = "ConfiguradoExperto" if incluir_config else "SoloMods"
        ruta_archivo = filedialog.asksaveasfilename(
            defaultextension=".mrpack",
            initialfile=f"Optimizacion-{loader}-{ver}-{etiqueta}.mrpack",
            filetypes=[("Modrinth Modpack", "*.mrpack")]
        )
        if not ruta_archivo:
            return

        self.cambiar_estado_botones("disabled")
        threading.Thread(target=self.proceso_mrpack, args=(mods_validos, shaders_sel, ver, loader, ruta_archivo, incluir_config), daemon=True).start()

    def proceso_mrpack(self, mods, shaders, ver, loader, ruta_archivo, incluir_config):
        total = len(mods) + len(shaders)
        self.root.after(0, lambda: self.progreso.config(maximum=total, value=0))
        archivos_index, faltantes = [], []
        paso = 0

        for mod in mods:
            paso += 1
            self.root.after(0, lambda n=mod["nombre"], idx=paso: self.lbl_estado.config(text=f"Buscando mod en Modrinth ({idx}/{total}): {n}..."))
            try:
                info = consultar_recurso_modrinth(mod["slug"], ver, loader)
                if info:
                    archivos_index.append({
                        "path": f"mods/{info['filename']}",
                        "hashes": info["hashes"],
                        "env": {"client": "required", "server": "optional"},
                        "downloads": [info["url"]],
                        "fileSize": info["size"]
                    })
                else:
                    faltantes.append(mod["nombre"])
            except Exception:
                faltantes.append(mod["nombre"])
            self.root.after(0, lambda idx=paso: self.progreso.config(value=idx))

        for sh in shaders:
            paso += 1
            self.root.after(0, lambda n=sh["nombre"], idx=paso: self.lbl_estado.config(text=f"Buscando shader en Modrinth ({idx}/{total}): {n}..."))
            try:
                info = consultar_recurso_modrinth(sh["slug"], ver, None)
                if info:
                    archivos_index.append({
                        "path": f"shaderpacks/{info['filename']}",
                        "hashes": info["hashes"],
                        "env": {"client": "required", "server": "unsupported"},
                        "downloads": [info["url"]],
                        "fileSize": info["size"]
                    })
                else:
                    faltantes.append(f"Shader: {sh['nombre']}")
            except Exception:
                faltantes.append(f"Shader: {sh['nombre']}")
            self.root.after(0, lambda idx=paso: self.progreso.config(value=idx))

        if not archivos_index:
            self.root.after(0, lambda: self.lbl_estado.config(text="✖ No se encontraron archivos disponibles para esa versión o no hay internet."))
            self.root.after(0, lambda: messagebox.showerror("Sin archivos disponibles", f"No hay mods en Modrinth para Minecraft {ver} ({loader}) o no tienes internet."))
            self.root.after(0, lambda: self.cambiar_estado_botones("normal"))
            return

        loader_key, loader_ver = obtener_dependencia_loader(ver, loader)
        manifest = {
            "formatVersion": 1,
            "game": "minecraft",
            "versionId": "1.0.0",
            "name": f"Optimizacion Experta ({loader} {ver})",
            "summary": "Modpack generado por ModRecomenderMC Sistema Experto",
            "files": archivos_index,
            "dependencies": {"minecraft": ver, loader_key: loader_ver}
        }

        try:
            with zipfile.ZipFile(ruta_archivo, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("modrinth.index.json", json.dumps(manifest, indent=2))
                if incluir_config:
                    zf.writestr("overrides/options.txt", self.experto.generar_options_txt_dinamico())
            aviso = f"\n\n⚠ Omitidos (aún no disponibles en {ver}):\n• " + "\n• ".join(faltantes) if faltantes else ""
            self.root.after(0, lambda: self.lbl_estado.config(text=f"¡Listo! .mrpack creado con {len(archivos_index)} archivos."))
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
        carpeta = filedialog.askdirectory(title="Elige la carpeta donde guardar los mods (y shaders)")
        if not carpeta:
            return
        ver, loader = self.var_version.get(), self.var_loader.get()
        shaders_sel = self.obtener_shaders_seleccionados()
        self.cambiar_estado_botones("disabled")
        threading.Thread(target=self.proceso_descarga_carpeta, args=(mods_validos, shaders_sel, ver, loader, carpeta), daemon=True).start()

    def proceso_descarga_carpeta(self, mods, shaders, ver, loader, carpeta):
        total = len(mods) + len(shaders)
        self.root.after(0, lambda: self.progreso.config(maximum=total, value=0))
        exitosos, faltantes = 0, []
        headers = {"User-Agent": "OptimizadorMC-SE/7.0"}
        paso = 0

        for mod in mods:
            paso += 1
            self.root.after(0, lambda n=mod["nombre"], idx=paso: self.lbl_estado.config(text=f"Descargando mod ({idx}/{total}): {n}..."))
            try:
                info = consultar_recurso_modrinth(mod["slug"], ver, loader)
                if info:
                    req = urllib.request.Request(info["url"], headers=headers)
                    with urllib.request.urlopen(req, timeout=25) as resp:
                        with open(os.path.join(carpeta, info["filename"]), "wb") as f:
                            f.write(resp.read())
                    exitosos += 1
                else:
                    faltantes.append(mod["nombre"])
            except Exception:
                faltantes.append(mod["nombre"])
            self.root.after(0, lambda idx=paso: self.progreso.config(value=idx))

        if shaders:
            carpeta_sh = os.path.join(carpeta, "shaderpacks")
            os.makedirs(carpeta_sh, exist_ok=True)
            for sh in shaders:
                paso += 1
                self.root.after(0, lambda n=sh["nombre"], idx=paso: self.lbl_estado.config(text=f"Descargando shader ({idx}/{total}): {n}..."))
                try:
                    info = consultar_recurso_modrinth(sh["slug"], ver, None)
                    if info:
                        req = urllib.request.Request(info["url"], headers=headers)
                        with urllib.request.urlopen(req, timeout=25) as resp:
                            with open(os.path.join(carpeta_sh, info["filename"]), "wb") as f:
                                f.write(resp.read())
                        exitosos += 1
                    else:
                        faltantes.append(f"Shader: {sh['nombre']}")
                except Exception:
                    faltantes.append(f"Shader: {sh['nombre']}")
                self.root.after(0, lambda idx=paso: self.progreso.config(value=idx))

        if exitosos == 0:
            self.root.after(0, lambda: self.lbl_estado.config(text="✖ Error al descargar archivos o sin internet."))
            self.root.after(0, lambda: messagebox.showerror("Error", f"No hay archivos disponibles para {ver} ({loader}) o no hay internet."))
        else:
            aviso = f"\n\n⚠ No disponibles en {ver}:\n• " + "\n• ".join(faltantes) if faltantes else ""
            extra_ruta = "\n(Los shaders se guardaron en la subcarpeta 'shaderpacks')" if shaders else ""
            self.root.after(0, lambda: self.lbl_estado.config(text=f"¡Listo! Se descargaron {exitosos} de {total} archivos."))
            self.root.after(0, lambda: messagebox.showinfo("Descarga Completa", f"Se descargaron {exitosos} archivos en:\n{carpeta}{extra_ruta}{aviso}"))
        self.root.after(0, lambda: self.cambiar_estado_botones("normal"))

if __name__ == "__main__":
    root = tk.Tk()
    app = AppRecomendador(root)
    root.mainloop()

