"""Piezas sueltas para componer con código. La música la escribe cada proyecto en su musica.py."""
import wave

import numpy as np

SR = 48000


def silencio(segundos):
    return np.zeros((int(segundos * SR), 2))


def tiempo(segundos):
    return np.arange(int(segundos * SR)) / SR


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def envolvente(n, ataque, caida):
    e = np.ones(n)
    a, c = min(n, int(ataque * SR)), min(n, int(caida * SR))
    if a:
        e[:a] = np.linspace(0, 1, a)
    if c:
        e[-c:] *= np.linspace(1, 0, c)
    return e


def poner(pista, sonido, cuando, volumen=1.0, pan=0.0):
    """Suma un sonido mono a la pista. pan: -1 izquierda, 1 derecha."""
    i = int(cuando * SR)
    if i < 0 or i >= len(pista):
        return
    trozo = sonido[: len(pista) - i] * volumen
    angulo = (pan + 1) * np.pi / 4
    pista[i:i + len(trozo), 0] += trozo * np.cos(angulo) * 1.414
    pista[i:i + len(trozo), 1] += trozo * np.sin(angulo) * 1.414


def ruido(segundos, semilla=1):
    return np.random.default_rng(semilla).standard_normal(int(segundos * SR))


def filtrar(senal, grave=None, agudo=None):
    """Deja pasar solo entre grave y agudo, en Hz."""
    espectro = np.fft.rfft(senal)
    f = np.fft.rfftfreq(len(senal), 1 / SR)
    if grave:
        espectro *= 1 / (1 + (grave / np.maximum(f, 1e-6)) ** 4)
    if agudo:
        espectro *= 1 / (1 + (f / agudo) ** 4)
    return np.fft.irfft(espectro, len(senal))


def eco(pista, retardo, fuerza=0.3, veces=4):
    salida = pista.copy()
    for k in range(1, veces + 1):
        d = int(retardo * k * SR)
        if d < len(pista):
            salida[d:] += pista[:-d][:, ::-1 if k % 2 else 1] * fuerza ** k
    return salida


def guardar(pista, duracion, ruta):
    n = int(duracion * SR)
    pista = np.vstack([pista[:n], np.zeros((max(0, n - len(pista)), 2))])
    pista = np.tanh(pista / max(1e-9, np.abs(pista).max()) * 1.1) * 0.85
    borde = int(0.03 * SR)
    pista[-borde:] *= np.linspace(1, 0, borde)[:, None]
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((pista * 32767).astype("<i2").tobytes())
