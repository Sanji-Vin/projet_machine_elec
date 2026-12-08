"""
Convertit les résultats PSIM (resultats_psim.txt, export texte de Simview ou sortie de PsimCmd)
en données légères pour la présentation : presentation/data/psim.js

Lancer :  python simulation/psim/exporter_presentation.py
(à relancer après chaque nouvelle simulation PSIM)
"""
import json
import os
import sys

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
SORTIE_PSIM = os.path.join(ICI, "resultats_psim.txt")
CIBLE = os.path.join(RACINE, "presentation", "data", "psim.js")

sys.path.insert(0, os.path.dirname(ICI))
import simulation_evtol as ref  # noqa: E402  (modèle Python, pour la comparaison)


def lire():
    with open(SORTIE_PSIM, encoding="latin-1") as f:
        noms = f.readline().split()
    d = np.loadtxt(SORTIE_PSIM, skiprows=1)
    return {n: d[:, i] for i, n in enumerate(noms)}


def moyenne_bloc(x, n):
    """Moyenne par blocs de n points : lisse l'ondulation MLI et allège le fichier."""
    k = len(x) // n
    return x[: k * n].reshape(k, n).mean(axis=1)


def moy(d, nom, t0, t1):
    m = (d["Time"] >= t0) & (d["Time"] < t1)
    return float(np.mean(d[nom][m]))


def arrondi(a, dec):
    return [round(float(v), dec) for v in a]


def main():
    d = lire()
    t = d["Time"]
    n = max(1, len(t) // 1500)  # ~1500 points par courbe

    lent = {"t": arrondi(moyenne_bloc(t, n), 4)}
    for nom, dec in (("N_ref", 1), ("N_mes", 1), ("Iq_ref", 1), ("Iq", 1), ("Id", 2), ("Te", 1)):
        lent[nom] = arrondi(moyenne_bloc(d[nom], n), dec)
    lent["P_bat"] = arrondi(moyenne_bloc(d["Vbus"] * d["Ibat"] / 1e3, n), 2)

    # zoom sur 3 périodes électriques en stationnaire (courants de phase bruts, MLI visible)
    f_e = 1463 / 60 * 14
    m = (t >= 2.0) & (t < 2.0 + 3 / f_e)
    zoom = {"t_ms": arrondi((t[m] - 2.0) * 1e3, 3)}
    for nom in ("Ia", "Ib", "Ic"):
        zoom[nom] = arrondi(d[nom][m], 1)

    p_bat = moy(d, "Vbus", 2.0, 2.4) * moy(d, "Ibat", 2.0, 2.4)
    mm = (t >= 2.0) & (t < 2.4)
    p_meca = float(np.mean(d["Te"][mm] * d["N_mes"][mm] * 2 * np.pi / 60))
    stat = {
        "N": moy(d, "N_mes", 2.0, 2.4), "Iq": moy(d, "Iq", 2.0, 2.4), "Id": moy(d, "Id", 2.0, 2.4),
        "Te": moy(d, "Te", 2.0, 2.4), "Vbus": moy(d, "Vbus", 2.0, 2.4), "Ibat": moy(d, "Ibat", 2.0, 2.4),
        "P_bat": p_bat, "P_meca": p_meca, "eta": p_meca / p_bat, "f_e": f_e,
    }
    man = {"N": moy(d, "N_mes", 3.2, 3.45), "Iq": moy(d, "Iq", 3.2, 3.45), "Te": moy(d, "Te", 3.2, 3.45)}
    comp = [
        ["Vitesse stationnaire", "tr/min", ref.W_STAT * ref.RPM, stat["N"]],
        ["Couple stationnaire", "N·m", ref.C_STAT, stat["Te"]],
        ["Courant i<sub>q</sub> stationnaire", "A", ref.C_STAT / ref.KT, stat["Iq"]],
        ["Vitesse manœuvre", "tr/min", ref.W_MAXI * ref.RPM, man["N"]],
        ["Couple manœuvre", "N·m", ref.C_MAXI, man["Te"]],
    ]

    out = {"lent": lent, "zoom": zoom, "stat": stat, "man": man, "comparaison": comp,
           "pas": float(t[1] - t[0]), "duree": float(t[-1])}
    os.makedirs(os.path.dirname(CIBLE), exist_ok=True)
    with open(CIBLE, "w", encoding="utf-8") as f:
        f.write("// Généré par simulation/psim/exporter_presentation.py — ne pas modifier à la main\n")
        f.write("window.PSIM = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"{CIBLE} écrit ({os.path.getsize(CIBLE) / 1e3:.0f} ko)")
    for nom, u, a, b in comp:
        print(f"  {nom:32s} Python {a:8.1f}  PSIM {b:8.1f} {u}")


if __name__ == "__main__":
    main()
