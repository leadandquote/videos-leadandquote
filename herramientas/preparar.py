"""Deja el entorno listo desde cero, en Windows, Mac o Linux.

Uso: python herramientas/preparar.py
Se puede repetir sin problema: solo instala lo que falta.
"""
import importlib.util
import pathlib
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LIBRERIAS = {"playwright": "playwright", "imageio_ffmpeg": "imageio-ffmpeg", "numpy": "numpy", "PIL": "pillow"}


def ejecutar(*orden):
    print(">", " ".join(orden), flush=True)
    return subprocess.run(orden).returncode


def chromium_funciona():
    prueba = ("from playwright.sync_api import sync_playwright as s\n"
              "with s() as p:\n b=p.chromium.launch(); b.new_page().set_content('ok'); b.close()")
    return subprocess.run([sys.executable, "-c", prueba], capture_output=True).returncode == 0


def main():
    faltan = [paquete for modulo, paquete in LIBRERIAS.items() if importlib.util.find_spec(modulo) is None]
    if faltan:
        orden = [sys.executable, "-m", "pip", "install", *faltan]
        # Algunos Linux protegen su Python y piden esta opción.
        if ejecutar(*orden) and ejecutar(*orden, "--break-system-packages"):
            sys.exit("No se han podido instalar las librerías: " + ", ".join(faltan))

    if not chromium_funciona():
        ejecutar(sys.executable, "-m", "playwright", "install", "chromium")
        if not chromium_funciona() and sys.platform.startswith("linux"):
            ejecutar(sys.executable, "-m", "playwright", "install-deps", "chromium")
        if not chromium_funciona():
            sys.exit("Chromium no arranca. Prueba: python -m playwright install --with-deps chromium")

    if sys.platform.startswith("linux"):
        fuentes = subprocess.run("fc-list", shell=True, capture_output=True, text=True).stdout
        if "Open Sans" not in fuentes:
            # En Linux no existe Segoe UI; Open Sans es la alternativa más parecida.
            ejecutar("sh", "-c", "(sudo -n apt-get install -y fonts-open-sans || apt-get install -y fonts-open-sans)")

    import imageio_ffmpeg
    print("ffmpeg:", imageio_ffmpeg.get_ffmpeg_exe())
    for carpeta in ("videos", "proyectos"):
        (RAIZ / carpeta).mkdir(exist_ok=True)
    print("Entorno listo.")


if __name__ == "__main__":
    main()
