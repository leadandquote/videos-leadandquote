"""Convierte un proyecto en vídeo: captura fotogramas, compone el sonido y exporta.

  python herramientas/crear.py proyectos/AAAA-MM-DD-nicho --prueba 1 5 12   imágenes sueltas
  python herramientas/crear.py proyectos/AAAA-MM-DD-nicho                   vídeo completo
  python herramientas/crear.py proyectos/AAAA-MM-DD-nicho --solo-audio      rehace solo el sonido
  Opción --salida nombre-v2 para guardar con otro nombre.
"""
import argparse
import base64
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import audio  # noqa: E402

FPS, ANCHO, ALTO = 30, 1080, 1920
PROCESOS = max(2, min(6, (os.cpu_count() or 4) - 2))  # deja libre parte del equipo


def abrir(p, proyecto):
    navegador = p.chromium.launch()
    pagina = navegador.new_page(viewport={"width": ANCHO, "height": ALTO}, device_scale_factor=1)
    errores = []
    pagina.on("pageerror", lambda e: errores.append(str(e)))
    pagina.goto((proyecto / "escena.html").as_uri())
    try:
        pagina.wait_for_function("window.LISTO === true", timeout=20000)
    except Exception:
        raise RuntimeError(f"La escena no carga: {errores or 'no pone window.LISTO = true'}")
    return navegador, pagina


def datos(proyecto):
    with sync_playwright() as p:
        navegador, pagina = abrir(p, proyecto)
        resultado = pagina.evaluate("({duracion: window.DURACION, eventos: window.EVENTOS || []})")
        navegador.close()
    return resultado


def capturar_tramo(proyecto, carpeta, indices):
    with sync_playwright() as p:
        navegador, pagina = abrir(p, proyecto)
        cdp = pagina.context.new_cdp_session(pagina)
        for i in indices:
            pagina.evaluate("t => window.pinta(t)", i / FPS)
            foto = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 96, "optimizeForSpeed": True})
            (carpeta / f"{i:05d}.jpg").write_bytes(base64.b64decode(foto["data"]))
        navegador.close()
    return len(indices)


def capturar(proyecto, carpeta, total):
    shutil.rmtree(carpeta, ignore_errors=True)
    carpeta.mkdir(parents=True)
    # Reparto alterno: así ningún proceso se queda con todas las escenas pesadas.
    tramos = [list(range(k, total, PROCESOS)) for k in range(PROCESOS)]
    with ProcessPoolExecutor(PROCESOS) as grupo:
        hechos = sum(f.result() for f in [grupo.submit(capturar_tramo, proyecto, carpeta, t) for t in tramos])
    if hechos != total:
        raise RuntimeError(f"Faltan fotogramas: {hechos} de {total}")


def componer(proyecto, info, destino):
    ficha = importlib.util.spec_from_file_location("musica", proyecto / "musica.py")
    musica = importlib.util.module_from_spec(ficha)
    ficha.loader.exec_module(musica)
    audio.guardar(musica.componer(info["duracion"], info["eventos"]), info["duracion"], destino)


def exportar(carpeta, wav, destino, duracion):
    destino.parent.mkdir(exist_ok=True)
    provisional = destino.with_suffix(".parcial.mp4")
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
        "-framerate", str(FPS), "-i", str(carpeta / "%05d.jpg"), "-i", str(wav),
        "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
        "-t", f"{duracion:.3f}", "-movflags", "+faststart", str(provisional)], check=True)
    provisional.replace(destino)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("proyecto", type=pathlib.Path)
    a.add_argument("--prueba", nargs="+", type=float)
    a.add_argument("--solo-audio", action="store_true")
    a.add_argument("--salida")
    op = a.parse_args()
    proyecto = op.proyecto.resolve()
    trabajo = RAIZ / ".trabajo" / proyecto.name
    trabajo.mkdir(parents=True, exist_ok=True)

    if op.prueba:
        with sync_playwright() as p:
            navegador, pagina = abrir(p, proyecto)
            for t in op.prueba:
                pagina.evaluate("t => window.pinta(t)", t)
                pagina.screenshot(path=str(trabajo / f"prueba-{t:05.2f}.png"))
            navegador.close()
        print("Pruebas en", trabajo)
        return

    info = datos(proyecto)
    (trabajo / "datos.json").write_text(json.dumps(info), encoding="utf-8")
    total = round(info["duracion"] * FPS)
    carpeta = trabajo / "fotogramas"
    wav = trabajo / "sonido.wav"
    componer(proyecto, info, wav)  # antes que la captura: si falla, se sabe enseguida
    if not op.solo_audio:
        capturar(proyecto, carpeta, total)
    destino = RAIZ / "videos" / f"{op.salida or proyecto.name}.mp4"
    exportar(carpeta, wav, destino, info["duracion"])
    print(f"{destino}  {info['duracion']:.1f} s  {destino.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
