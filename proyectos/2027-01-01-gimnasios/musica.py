"""Sala de pesas a 100 pulsos por minuto: bombo pesado, bajo rugoso y hierro que choca.

Mientras se acumulan mensajes la base va cargándose; cuando llega el agente, pasa a mayor y se aligera.
"""
import numpy as np
from audio import SR, silencio, tiempo, hz, envolvente, poner, ruido, filtrar, eco

P = 0.6


def bombo(dur=.5):
    t = tiempo(dur)
    return np.sin(2 * np.pi * (44 * t + 5.5 * (1 - np.exp(-t * 26)))) * np.exp(-t * 7.5) * envolvente(len(t), .001, .05)


def palmada(semilla):
    t = tiempo(.22)
    s = filtrar(ruido(.22, semilla), 900, 5200)
    golpes = sum(np.exp(-np.maximum(t - d, 0) * 38) * (t >= d) for d in (0, .012, .026))
    return s * golpes * .6


def charles(semilla, dur=.05):
    return filtrar(ruido(dur, semilla), 7000) * np.exp(-tiempo(dur) * 70)


def rugido(nota, dur):
    """Bajo de sierra saturado, con el filtro cerrándose."""
    t = tiempo(dur)
    f = hz(nota)
    s = sum(np.sin(2 * np.pi * f * k * t) / k * np.exp(-t * k * .9) for k in range(1, 14))
    return np.tanh(s * 1.8) * envolvente(len(t), .005, .06) * .7


def hierro(tono=1.0, dur=1.1):
    """Disco contra disco: parciales inarmónicos."""
    t = tiempo(dur)
    parciales = ((311, 5, 1), (487, 6, .8), (823, 7, .7), (1293, 9, .55), (2117, 13, .4), (3391, 20, .25))
    s = sum(a * np.sin(2 * np.pi * f * tono * t) * np.exp(-t * c) for f, c, a in parciales)
    return (s * .32 + filtrar(ruido(dur, 5), 1500, 8000) * np.exp(-t * 60) * .5) * envolvente(len(t), .001, .1)


def campana(nota, dur=.9):
    t = tiempo(dur)
    f = hz(nota)
    return np.sin(2 * np.pi * f * t + 1.6 * np.exp(-t * 9) * np.sin(2 * np.pi * f * 3 * t)) * np.exp(-t * 5) * envolvente(len(t), .002, .1)


def metal(notas, dur):
    """Golpe de viento sintético para el tramo del agente."""
    t = tiempo(dur)
    s = sum(np.sin(2 * np.pi * hz(n) * k * t * d) / k for n in notas for k in range(1, 7) for d in (.997, 1.003))
    return s / len(notas) * np.exp(-t * 3.2) * envolvente(len(t), .012, .08) * .5


def efecto(tipo):
    if tipo == 'caida':
        s = hierro(.55, 1.6)
        b = bombo(.6)
        s[:len(b)] += b * 1.5
        return s, 1.0
    if tipo == 'sello':
        s = bombo(.3) + filtrar(ruido(.3, 8), 300, 2500) * np.exp(-tiempo(.3) * 40) * .5
        return s, .6
    if tipo == 'persiana':
        t = tiempo(.8)
        s = filtrar(ruido(.8, 21), 250, 3500) * (np.sin(2 * np.pi * 27 * t) > 0) * np.exp(-t * 5)
        b = hierro(.42, .8)
        return s * .5 + b, .8
    if tipo == 'aviso':
        s = np.zeros(int(.7 * SR))
        for i, n in enumerate((84, 79)):
            c = campana(n, .45)
            k = int(i * .1 * SR)
            s[k:k + len(c)] += c
        return s, .5
    if tipo == 'disco':
        return hierro(1.0), .75
    if tipo == 'esfuerzo':
        t = tiempo(1.15)
        f = 62 + 46 * t
        s = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * (.6 + .4 * np.sin(2 * np.pi * 14 * t))
        return s * np.linspace(.15, 1, len(t)) * envolvente(len(t), .05, .04), .32
    if tipo == 'subida':
        n = ruido(.6, 33)
        t = tiempo(.6)
        return (filtrar(n, 600, 5000) * .5 + np.sin(2 * np.pi * (220 * t + 620 * t ** 2)) * .3) * np.sin(np.pi * t / .6) ** 2, .55
    if tipo == 'enganche':
        return hierro(1.8, .5), .5
    if tipo == 'respuesta':
        s = np.zeros(int(.9 * SR))
        for i, n in enumerate((76, 80, 83)):
            c = campana(n, .6)
            k = int(i * .07 * SR)
            s[k:k + len(c)] += c
        return s, .45
    if tipo == 'suelta':
        return hierro(1.45, .7), .4
    raise ValueError(f"Efecto sin sonido: {tipo}")


def componer(duracion, eventos):
    m = silencio(duracion + 1)

    def base(a, b, raices, capas, corto=False):
        n = round((b - a) / P)
        for i in range(n):
            t = a + i * P
            raiz = raices[(i // 4) % len(raices)]
            if i % 2 == 0 or (capas > 2 and i % 4 == 3):
                poner(m, bombo(), t, .85)
            if i % 2 and capas > 0:
                poner(m, palmada(i + 40), t, .5)
            for j in range(4):
                if capas > 1 or j % 2 == 0:
                    poner(m, charles(i * 4 + j), t + j * P / 4, .2 if j == 2 else .1, .35 if j % 2 else -.2)
            figura = ((0, 0, .28), (.3, 0, .14), (.45, 12, .13)) if i % 2 == 0 else ((.15, 0, .2), (.45, 3 if not corto else 7, .14))
            for d, salto, dur in figura:
                poner(m, rugido(raiz + salto, dur), t + d, .42)

    base(.6, 4.8, (28,), 1)
    # Persiana echada: casi silencio, solo el pulso grave.
    for i in range(4):
        poner(m, rugido(28, .5), 4.8 + i * P, .3)
        poner(m, charles(i + 300, .09), 4.8 + i * P + .3, .16)
    base(7.2, 9.6, (28,), 1)
    base(9.6, 12.0, (31,), 2)
    base(12.0, 13.2, (33,), 3)
    # Esfuerzo: todo calla menos un latido.
    for i in range(3):
        poner(m, bombo(), 13.2 + i * P, .6)
        poner(m, bombo(), 13.2 + i * P + .17, .4)

    # El agente: mi mayor, viento sintético a contratiempo.
    acordes = ((64, 68, 71), (61, 64, 69), (59, 66, 71), (64, 68, 73))
    base(16.2, 22.8, (28, 33, 35), 3, corto=True)
    for i in range(11):
        t = 16.2 + i * P
        a = acordes[(i // 2) % 4]
        poner(m, metal(a, .32), t + .3, .3, -.3)
        poner(m, metal([x + 12 for x in a], .2), t + .45, .16, .4)
    for i, n in enumerate((76, 80, 83, 88, 85, 83, 80, 83, 85, 88, 92)):
        poner(m, campana(n, .7), 16.2 + i * P, .2, .25)

    # Cierre: tres golpes, uno por línea, y acorde final.
    poner(m, metal((52, 59, 64, 68), 1.4), 23.4, .5)
    poner(m, metal((57, 61, 64, 69), 1.2), 24.0, .4)
    poner(m, metal((52, 59, 64, 68, 76), 2.2), 24.6, .7)
    poner(m, rugido(28, 1.6), 24.6, .45)
    poner(m, bombo(), 24.6, 1)
    for i, n in enumerate((88, 92, 95)):
        poner(m, campana(n, 1.2), 25.2 + i * .15, .25, .2)

    m = eco(m, .45, .14, 2)
    for e in eventos:
        s, v = efecto(e['tipo'])
        poner(m, s, e['t'], v)
    return m
