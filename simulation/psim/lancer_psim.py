"""
Lance la simulation PSIM du moteur MSAP (commande vectorielle) en ligne de commande,
trace les courbes et compare au modèle Python (simulation/simulation_evtol.py).

Prérequis : le schéma simulation/psim/msap_evtol.psimsch (voir GUIDE_PSIM.md).

Lancer :  python simulation/psim/lancer_psim.py  [--psim "D:/PSIM/PSIM9.1.4_softkey"]
"""
import argparse
import os
import subprocess
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
SCHEMA = os.path.join(ICI, "msap_evtol.psimsch")
SORTIE = os.path.join(ICI, "resultats_psim.txt")
ERREURS = os.path.join(ICI, "erreurs_psim.txt")
DOSSIER_FIG = os.path.join(RACINE, "figures", "psim")

sys.path.insert(0, os.path.dirname(ICI))
import simulation_evtol as ref  # noqa: E402  (modèle Python de référence)


def lancer(dossier_psim):
    exe = os.path.join(dossier_psim, "PsimCmd.exe")
    if not os.path.isfile(exe):
        sys.exit(f"PsimCmd.exe introuvable dans {dossier_psim}")
    if not os.path.isfile(SCHEMA):
        sys.exit(f"Schéma introuvable : {SCHEMA}\nLe dessiner d'abord (voir GUIDE_PSIM.md).")
    cmd = [exe, "-i", SCHEMA, "-o", SORTIE, "-m", ERREURS]
    print("Simulation PSIM en cours (quelques minutes)...")
    subprocess.run(cmd, check=False)
    if os.path.isfile(ERREURS) and os.path.getsize(ERREURS) > 0:
        print(open(ERREURS, encoding="latin-1").read())
    if not os.path.isfile(SORTIE):
        sys.exit("PSIM n'a produit aucun fichier de résultats.")


def lire():
    with open(SORTIE, encoding="latin-1") as f:
        noms = f.readline().split()
    donnees = np.loadtxt(SORTIE, skiprows=1)
    return {n: donnees[:, i] for i, n in enumerate(noms)}


def moyenne(d, nom, t0, t1):
    m = (d["Time"] >= t0) & (d["Time"] < t1)
    return float(np.mean(d[nom][m]))


def tracer(d):
    os.makedirs(DOSSIER_FIG, exist_ok=True)
    t = d["Time"]
    fig, ax = plt.subplots(4, 1, figsize=(11, 12), sharex=True)
    ax[0].plot(t, d["N_ref"], "--", label="consigne")
    ax[0].plot(t, d["N_mes"], label="mesure")
    ax[0].set_ylabel("Vitesse (tr/min)")
    ax[1].plot(t, d["Iq_ref"], "--", label="$i_q$ consigne")
    ax[1].plot(t, d["Iq"], label="$i_q$")
    ax[1].plot(t, d["Id"], label="$i_d$")
    ax[1].set_ylabel("Courants dq (A)")
    ax[2].plot(t, d["Te"], color="C3")
    ax[2].set_ylabel("Couple (N·m)")
    ax[3].plot(t, d["Vbus"] * d["Ibat"] / 1e3, color="C2")
    ax[3].set_ylabel("Puissance batterie (kW)")
    ax[3].set_xlabel("Temps (s)")
    for a in ax:
        a.grid(alpha=0.3)
        if a.get_legend_handles_labels()[0]:
            a.legend(loc="upper left")
    fig.suptitle("PSIM – commande vectorielle d'un MSAP du VX-8 : démarrage, stationnaire, manœuvre")
    fig.tight_layout()
    fig.savefig(os.path.join(DOSSIER_FIG, "psim_commande_vectorielle.png"), dpi=150)

    # zoom sur les courants de phase en stationnaire (quelques périodes électriques)
    m = (t >= 2.0) & (t < 2.0 + 5 / 341)
    fig, ax = plt.subplots(figsize=(11, 4))
    for n in ("Ia", "Ib", "Ic"):
        ax.plot(t[m] * 1e3, d[n][m], label=n)
    ax.set_xlabel("Temps (ms)")
    ax.set_ylabel("Courant (A)")
    ax.set_title("PSIM – courants de phase en vol stationnaire (f ≈ 341 Hz, MLI 20 kHz)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(DOSSIER_FIG, "psim_courants_phase.png"), dpi=150)
    print(f"Figures enregistrées dans {DOSSIER_FIG}")


def comparer(d):
    lignes = [
        ("Vitesse stationnaire (tr/min)", ref.W_STAT * ref.RPM, moyenne(d, "N_mes", 2.0, 2.4)),
        ("Couple stationnaire (N·m)", ref.C_STAT, moyenne(d, "Te", 2.0, 2.4)),
        ("Courant iq stationnaire (A)", ref.C_STAT / ref.KT, moyenne(d, "Iq", 2.0, 2.4)),
        ("Vitesse manœuvre (tr/min)", ref.W_MAXI * ref.RPM, moyenne(d, "N_mes", 3.2, 3.45)),
        ("Couple manœuvre (N·m)", ref.C_MAXI, moyenne(d, "Te", 3.2, 3.45)),
    ]
    p_bat = moyenne(d, "Vbus", 2.0, 2.4) * moyenne(d, "Ibat", 2.0, 2.4)
    m = (d["Time"] >= 2.0) & (d["Time"] < 2.4)
    p_meca = float(np.mean(d["Te"][m] * d["N_mes"][m] * 2 * np.pi / 60))
    print(f"\n{'Grandeur':34s}{'Python':>10s}{'PSIM':>10s}{'écart':>9s}")
    for nom, a, b in lignes:
        print(f"{nom:34s}{a:10.1f}{b:10.1f}{100 * (b - a) / a:8.1f} %")
    print(f"\nRendement onduleur + moteur en stationnaire (PSIM) : {100 * p_meca / p_bat:.1f} %")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--psim", default=r"D:\PSIM\PSIM9.1.4_softkey")
    p.add_argument("--sans-calcul", action="store_true",
                   help="ne relance pas PSIM, relit seulement resultats_psim.txt")
    args = p.parse_args()
    if not args.sans_calcul:
        lancer(args.psim)
    d = lire()
    manquants = {"Time", "N_ref", "N_mes", "Id", "Iq", "Iq_ref", "Ia", "Ib", "Ic", "Te", "Vbus", "Ibat"} - d.keys()
    if manquants:
        sys.exit(f"Sondes manquantes dans le schéma : {sorted(manquants)} (voir GUIDE_PSIM.md §4)")
    tracer(d)
    comparer(d)
