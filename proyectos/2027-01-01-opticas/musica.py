"""Gabinete de óptica a 120 pulsos por minuto: cuerda pulsada, metrónomo y clics de lente.

La música también se gradúa: suena desafinada con la web antigua y limpia con la nueva.
"""
import numpy as np
from audio import SR, silencio, tiempo, hz, envolvente, poner, ruido, filtrar, eco

PULSO = 0.5


def pulsada(nota, dur=.7, brillo=1.0, desafina=0.0):
    t = tiempo(dur)
    f = hz(nota) * (1 + desafina * np.sin(2 * np.pi * 3.1 * t))
    fase = 2 * np.pi * np.cumsum(f) / SR
    s = sum(np.sin(fase * k) / k ** 1.5 * np.exp(-t * (4 + 3.2 * k)) * (brillo if k > 1 else 1) for k in range(1, 7))
    return s * envolvente(len(t), .003, .05)


def bajo(nota, dur=.42):
    t = tiempo(dur)
    f = hz(nota)
    return (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3.5) * envolvente(len(t), .006, .08)


def colchon(notas, dur):
    t = tiempo(dur)
    s = sum(np.sin(2 * np.pi * hz(n) * t * d) for n in notas for d in (.998, 1.002))
    return s / len(notas) * envolvente(len(t), .35, .5)


def bombo():
    t = tiempo(.28)
    return np.sin(2 * np.pi * (48 * t + 3.6 * (1 - np.exp(-t * 34)))) * np.exp(-t * 13)


def clic(fuerte=1.0):
    t = tiempo(.09)
    metal = sum(np.sin(2 * np.pi * f * t) for f in (2350, 3710, 5230)) * np.exp(-t * 75) * .35
    golpe = np.sin(2 * np.pi * 310 * t) * np.exp(-t * 55)
    return (metal + golpe) * fuerte


def efecto(tipo):
    if tipo == 'letra':
        return pulsada(86, .5) * .5, .55
    if tipo == 'clic':
        return clic(), .85
    if tipo == 'interruptor':
        return np.concatenate([clic(), clic(.5), clic(.8)]), .7
    if tipo == 'vuelo':
        n = ruido(.55, 7)
        return filtrar(n, 500, 3500) * np.sin(np.linspace(0, np.pi, len(n))) ** 2, .5
    if tipo == 'golpe':
        return bombo(), .9
    if tipo == 'zoom':
        t = tiempo(.4)
        return np.sin(2 * np.pi * (300 * t + 700 * t ** 2)) * np.sin(np.pi * t / .4) ** 2, .32
    if tipo == 'error':
        t = tiempo(.34)
        return np.sign(np.sin(2 * np.pi * np.where(t < .16, 155, 123) * t)) * envolvente(len(t), .01, .08), .10
    if tipo == 'toque':
        t = tiempo(.12)
        return np.sin(2 * np.pi * 880 * t) * np.exp(-t * 40), .5
    if tipo == 'bien':
        s = np.zeros(int(1.1 * SR))
        for i, n in enumerate((81, 85, 88)):
            p = pulsada(n, .8)
            k = int(i * .085 * SR)
            s[k:k + len(p)] += p
        return s, .5
    raise ValueError(f"Efecto sin sonido: {tipo}")


def componer(duracion, eventos):
    m = silencio(duracion + 1)
    # Re mayor. Un acorde por segundo.
    acordes = [(50, (62, 66, 69)), (47, (62, 66, 71)), (43, (62, 67, 71)), (45, (61, 64, 69))]

    # 0-5: consulta a oscuras. Notas sueltas, como quien va leyendo letras.
    for i, n in enumerate((74, 69, 66, 69, 74, 78, 74, 69)):
        poner(m, pulsada(n, .6), i * .5 + .25, .22, (-1) ** i * .4)
    poner(m, colchon((50, 57, 62), 5.3), 0, .13)

    def ritmo(a, b, desafina=0.0, lleno=True):
        t, i = a, 0
        while t < b - .01:
            raiz, notas = acordes[int((t - a) // 1) % 4]
            if i % 4 == 0:
                poner(m, bajo(raiz), t, .5)
                poner(m, colchon(notas, 1.15), t, .08)
            if i % 4 == 3:
                poner(m, bajo(raiz + 7), t, .32)
            patron = (0, 2, 1, 2)
            poner(m, pulsada(notas[patron[i % 4]] + (12 if i % 8 in (2, 5) else 0), .5, desafina=desafina), t, .27, (-1) ** i * .35)
            if lleno:
                if i % 4 == 0:
                    poner(m, bombo(), t, .55)
                h = filtrar(ruido(.05, i + 3), 5000) * np.exp(-tiempo(.05) * 80)
                poner(m, h, t, .16 if i % 2 else .07, .3)
                if i % 4 == 2:
                    c = filtrar(ruido(.14, i + 90), 1200, 6500) * np.exp(-tiempo(.14) * 32)
                    poner(m, c, t, .28)
            t += PULSO / 2
            i += 1

    ritmo(5.5, 8.5)                                  # el barrio, nítido
    ritmo(8.5, 13.0, desafina=.022, lleno=False)     # la web antigua, desafinada

    # 13,5-17,5: solo metrónomo y tensión mientras eliges lente.
    poner(m, colchon((45, 57, 62, 64), 4.2), 13.4, .17)
    for i in range(16):
        poner(m, clic(.5), 13.5 + i * .25, .12 if i % 2 else .22, (-1) ** i * .5)
        poner(m, bajo(45, .2), 13.5 + i * .25, .12 + i * .012)

    ritmo(17.5, 24.0)                                # la 2: entra todo
    for i, n in enumerate((74, 76, 78, 81, 78, 81, 83, 86, 83, 81, 78, 81, 86)):
        poner(m, pulsada(n, .7), 17.5 + i * .5, .26, .2)

    # Cierre: acorde final y tres notas.
    for n in (38, 50, 57, 62, 66, 69):
        poner(m, pulsada(n, 2.6, .8), 24.5, .25)
    poner(m, colchon((50, 57, 62, 66), 2.5), 24.4, .22)
    for i, n in enumerate((81, 78, 86)):
        poner(m, pulsada(n, 1.1), 25 + i * .25, .24, .3)

    m = eco(m, .375, .2, 3)
    for e in eventos:
        s, v = efecto(e['tipo'])
        poner(m, s, e['t'], v)
    return m
