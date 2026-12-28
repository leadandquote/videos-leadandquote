"""Control de calidad técnico. No sustituye a mirar los fotogramas: los prepara.

  python herramientas/revisar.py proyectos/AAAA-MM-DD-nicho [--video nombre-v2]

Crea en .trabajo/PROYECTO/: hoja-1.png, hoja-2.png (16 fotogramas con la zona segura marcada)
y comparar.png (este vídeo junto a los 3 anteriores).
"""
import argparse
import pathlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import imageio_ffmpeg
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
from crear import abrir  # noqa: E402

FF = imageio_ffmpeg.get_ffmpeg_exe()
IZQ, ARRIBA, DER, ABAJO = 0, 220, 950, 1500

# Mide los textos marcados con data-texto que se ven en ese instante.
MEDIR = """() => [...document.querySelectorAll('[data-texto]')].map(e => {
  let o = 1; for (let n = e; n && n.nodeType === 1; n = n.parentElement) {
    const c = getComputedStyle(n); if (c.visibility === 'hidden' || c.display === 'none') return null; o *= +c.opacity; }
  if (o < 0.9) return null;
  const g = document.createRange(); g.selectNodeContents(e); const r = g.getBoundingClientRect();
  return r.width ? [e.textContent.trim().slice(0, 50), r.left, r.top, r.right, r.bottom] : null;
}).filter(Boolean)"""


def ficha(video):
    texto = subprocess.run([FF, "-hide_banner", "-i", str(video)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace").stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", texto).groups()
    return int(h) * 3600 + int(m) * 60 + float(s), texto


def fotograma(video, t, ruta, ancho=360):
    subprocess.run([FF, "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                    "-vf", f"scale={ancho}:-1", str(ruta)], check=True)
    return Image.open(ruta).convert("RGB")


def hoja(imagenes, columnas, ruta, zona=False):
    w, h = imagenes[0][1].size
    filas = -(-len(imagenes) // columnas)
    lienzo = Image.new("RGB", (columnas * (w + 8), filas * (h + 8)), "#888")
    for i, (titulo, im) in enumerate(imagenes):
        im = im.copy()
        d = ImageDraw.Draw(im)
        if zona:
            k = w / 1080
            d.rectangle([IZQ * k, ARRIBA * k, DER * k, ABAJO * k], outline="#ff00ff")
        d.text((6, 6), titulo, fill="#ffff00")
        lienzo.paste(im, ((i % columnas) * (w + 8), (i // columnas) * (h + 8)))
    lienzo.save(ruta)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("proyecto", type=pathlib.Path)
    a.add_argument("--video")
    op = a.parse_args()
    proyecto = op.proyecto.resolve()
    trabajo = RAIZ / ".trabajo" / proyecto.name
    trabajo.mkdir(parents=True, exist_ok=True)
    video = RAIZ / "videos" / f"{op.video or proyecto.name}.mp4"
    fallos = []

    duracion, texto = ficha(video)
    megas = video.stat().st_size / 1e6
    volumen = subprocess.run([FF, "-hide_banner", "-i", str(video), "-af", "volumedetect", "-vn", "-f", "null", "-"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    media = float(re.search(r"mean_volume: (-?[\d.]+)", volumen).group(1)) if "mean_volume" in volumen else -99
    cabecera = video.read_bytes()[:400000]
    for bien, nombre in [
        (15 <= duracion <= 35, f"duración {duracion:.2f} s"),
        (megas < 50, f"tamaño {megas:.1f} MB"),
        ("1080x1920" in texto, "1080x1920"),
        ("30 fps" in texto, "30 fps"),
        ("Video: h264" in texto and "yuv420p" in texto, "H.264 yuv420p"),
        ("Audio: aac" in texto, "audio AAC"),
        (-30 < media < -8, f"volumen medio {media} dB"),
        (b"moov" in cabecera, "empieza a reproducirse sin descargarlo entero"),
    ]:
        print("OK   " if bien else "FALLO", nombre)
        if not bien:
            fallos.append(nombre)

    vistos = {}
    with sync_playwright() as p:
        navegador, pagina = abrir(p, proyecto)
        for i in range(int(duracion * 5)):
            t = i / 5
            pagina.evaluate("t => window.pinta(t)", t + 0.05)
            despues = {m[0]: m[1:] for m in pagina.evaluate(MEDIR)}
            pagina.evaluate("t => window.pinta(t)", t)
            for nombre, x0, y0, x1, y1 in pagina.evaluate(MEDIR):
                # Un texto en plena transición no cuenta: solo los que están quietos para leerse.
                if nombre not in despues or max(abs(a - b) for a, b in zip(despues[nombre], (x0, y0, x1, y1))) > 4:
                    continue
                if x1 <= 0 or x0 >= 1080 or y1 <= 0 or y0 >= 1920:
                    continue  # ya ha salido de la pantalla
                if x0 < 30 or x1 > DER + 1 or y0 < ARRIBA - 1 or y1 > ABAJO + 1:
                    vistos.setdefault(nombre, f"{t:.1f} s: x {x0:.0f}-{x1:.0f}, y {y0:.0f}-{y1:.0f}")
        navegador.close()
    for nombre, donde in vistos.items():
        print("FALLO fuera de la zona segura:", nombre, "|", donde)
        fallos.append(nombre)
    if not vistos:
        print("OK    textos dentro de la zona segura")

    tiempos = [duracion * (i + 0.5) / 16 for i in range(16)]
    with ThreadPoolExecutor(4) as grupo:
        imagenes = list(grupo.map(lambda par: fotograma(video, par[1], trabajo / f"q{par[0]:02d}.png"), enumerate(tiempos)))
    tomas = [(f"{t:.1f} s", im) for t, im in zip(tiempos, imagenes)]
    hoja(tomas[:8], 4, trabajo / "hoja-1.png", zona=True)
    hoja(tomas[8:], 4, trabajo / "hoja-2.png", zona=True)

    otros = sorted(v for v in (RAIZ / "videos").glob("*.mp4") if v.name < video.name)[-3:]
    filas = []
    for v in [*otros, video]:
        d = ficha(v)[0]
        filas += [(v.stem, fotograma(v, d * f, trabajo / "comparar-tmp.png", 200)) for f in (.05, .2, .4, .6, .8, .95)]
    hoja(filas, 6, trabajo / "comparar.png")
    print("Hojas en", trabajo)
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
