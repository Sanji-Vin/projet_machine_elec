# Simulation PSIM : commande vectorielle d'un moteur MSAP du VX-8

Le fichier schéma de PSIM (`.psimsch`) est binaire : il faut le dessiner **une fois** dans l'interface.
Les valeurs viennent de `parametres_psim.txt`. Ensuite, `lancer_psim.py` lance les simulations
en ligne de commande (`PsimCmd.exe`), trace les courbes et les compare au modèle Python.

Enregistrer le schéma sous : `simulation/psim/msap_evtol.psimsch`

---

## 1. Réglages de la simulation (Simulate > Simulation Control)

| Champ | Valeur |
|---|---|
| Time step | `1E-006` |
| Total time | `4.5` |
| Print time | `0` |
| Print step | `20` (garde 1 point sur 20, sinon le fichier de sortie est énorme) |

Placer l'élément **Parameter File** (Elements > Other) et lui donner le chemin de `parametres_psim.txt`.
Dans tous les champs ci-dessous, taper le **nom** de la variable (ex. `Rs`), pas sa valeur.

---

## 2. Partie puissance

```
 VBAT ─ RBAT ──┬───────────── bus + ──┐
               CBUS              Onduleur triphasé ──(a,b,c)── MSAP ══ capteur de couple ══ charge mécanique
 (masse) ──────┴───────────── bus − ──┘    6 IGBT                 ║
                                                                capteur de vitesse
```

| Élément PSIM | Où le trouver | Paramètres |
|---|---|---|
| DC voltage source | Elements > Sources > Voltage | `VBAT` |
| Resistor | Elements > Power > RLC | `RBAT` |
| Capacitor | Elements > Power > RLC | `CBUS` |
| 3-phase voltage source inverter (IGBT) | Elements > Power > Switches | interrupteurs idéaux |
| Permanent Magnet Synchronous Machine | Elements > Power > Motor Drive Module > Electric machines | Rs=`Rs`, Ld=`Ls`, Lq=`Ls`, Vpk/krpm=`KE_KRPM`, No. of Poles=`NPOLES`, Moment of Inertia=`J_MOT`, Master/Slave flag=`1` |
| Torque sensor | Motor Drive Module > Mechanical sensors | gain 1 |
| Speed sensor | Motor Drive Module > Mechanical sensors | gain 1 (sortie en tr/min) |
| Mechanical load (general type) | Motor Drive Module > Mechanical loads | Tc=`TC`, k1=0, k2=`K2`, k3=0, Moment of inertia=`J_ROT` |
| Current sensors | Elements > Other > Sensors | sur les phases a, b, c et sur le courant de batterie |

Remarque : PSIM calcule la charge générale avec la vitesse en **rad/s**, donc C = TC + K2·ω².
Au point stationnaire (1463 tr/min = 153.2 rad/s), on doit lire environ 130 N·m sur le capteur de couple.

---

## 3. Partie commande (blocs de Elements > Control)

1. **Consigne de vitesse** : additionner trois *Step voltage sources* (Sources > Voltage > Step) :
   - `N_HOVER` à t = 0 ;
   - `N_MAX-N_HOVER` à t = `T_MAN` ;
   - `-(N_MAX-N_HOVER)` à t = `T_RET`.

   Faire passer la somme par un **Gradient (dv/dt) Limiter** réglé à `DNDT`. La sortie s'appelle `N_ref`.
2. **Angle électrique** : sortie du capteur de vitesse (tr/min) → gain `2*3.14159/60` (rad/s) → gain `PP`
   → intégrateur → `theta`. Pas besoin de remettre l'angle à zéro chaque tour : seuls son sinus et son cosinus servent.
3. **Mesure dq** : bloc *abc-dqo transformation* (Control > Other functions), entrées ia, ib, ic et `theta`,
   sorties `Id` et `Iq`.
4. **Boucle de vitesse** : (N_ref − N_mes) × `2*3.14159/60` → **PI** (k=`KP_W`, T=`TI_W`) → **Limiter** ±`IQ_MAX` → `Iq_ref`.
5. **Boucles de courant** :
   - axe d : (0 − Id) → PI (k=`KP_I`, T=`TI_I`) → `Vd` ;
   - axe q : (Iq_ref − Iq) → PI (k=`KP_I`, T=`TI_I`) → `Vq`.
6. **Retour en abc** : bloc *dqo-abc transformation* (Vd, Vq, 0, `theta`) → Va*, Vb*, Vc*.
7. **MLI sinus-triangle** : diviser chaque tension par `VBAT/2` puis la limiter à ±1. La comparer (comparateur)
   à une porteuse triangulaire ±1 de fréquence `FPWM`. Les trois sorties pilotent les bras de l'onduleur
   (bras haut = signal, bras bas = signal inversé ; l'onduleur triphasé de PSIM fait l'inversion tout seul).

---

## 4. Sondes : noms à respecter exactement (le script les lit par leur nom)

| Nom | Grandeur |
|---|---|
| `N_ref` | consigne de vitesse (tr/min) |
| `N_mes` | vitesse mesurée (tr/min) |
| `Id`, `Iq` | courants dq (A) |
| `Iq_ref` | consigne de courant q (A) |
| `Ia`, `Ib`, `Ic` | courants de phase (A) |
| `Vd`, `Vq` | tensions de commande (V) |
| `Te` | couple mesuré par le capteur de couple (N·m) |
| `Vbus` | tension du bus continu (V) |
| `Ibat` | courant de batterie (A) |

Pour les sondes de tension, utiliser *Voltage probe* (Elements > Other > Probes) placée sur le fil, puis la renommer.

---

## 5. Première vérification (dans l'interface)

Lancer la simulation (F8). Dans Simview :

- `N_mes` suit `N_ref` : environ 1463 tr/min en stationnaire, puis 2069 tr/min pendant la manœuvre ;
- `Id` reste proche de 0 ; `Iq` vaut environ 107 A en stationnaire et 215 A pendant la manœuvre ;
- `Te` vaut environ 130 N·m puis 260 N·m.

**Si le moteur ne démarre pas ou tourne mal** (Id grand, Iq faible ou négatif), l'origine de l'angle n'est pas
la même dans le modèle de machine et dans la transformation abc-dqo. Ajouter `-3.14159/2` à `theta`
(sommateur avec une constante) et relancer. Si ça ne suffit pas, essayer `+3.14159/2`.

Une fois que c'est bon, enregistrer puis lancer : `python simulation/psim/lancer_psim.py`

---

## 6. Retour d'expérience : corrections faites lors de la construction (PSIM 9.1.4)

Le schéma `msap_evtol.psimsch` a été construit à partir de l'exemple
`examples\Motor Drive\pmsm-pwm.sch` (copié entièrement puis adapté). Points à connaître :

1. **Fichier de paramètres : fins de ligne Windows obligatoires.** `parametres_psim.txt` était en fins de ligne
   Unix (LF). PSIM 9.1 le lit alors comme une seule ligne : tout ce qui suit le premier `//` devient un
   commentaire et aucune variable n'est définie. Le fichier a été converti en CRLF (contenu inchangé).
   Le garder en CRLF si on le modifie (VS Code : « CRLF » en bas à droite).
2. **Emplacement des éléments dans les menus (différent du §2) :**
   - capteurs de couple / vitesse et charge générale : *Elements > Power > Mechanical Loads and Sensors* ;
   - capteurs de courant : *Elements > Other > Sensors > Current Sensor* ;
   - limiteur de pente : *Elements > Control > Other Function Blocks > dv/dt Limiter* ;
   - sommateur 3 entrées : *Elements > Control > Summer (3-input)* ;
   - Simulation Control : menu *Simulate > Simulation Control*.
   Les champs des boîtes de dialogue PSIM ne se sélectionnent pas par triple-clic : utiliser Fin puis Maj+Début.
3. **Capteur de vitesse :** sa sortie native est bien en tr/min (gain 1 → `N_mes`). L'exemple utilisait un gain
   2π/60 pour avoir des rad/s ; il a été remis à 1.
4. **Gains fusionnés (même résultat que le §3) :**
   - angle : un seul gain `PP*2*3.14159/60` entre `N_mes` et l'intégrateur ;
   - boucle de vitesse : le facteur 2π/60 est intégré au PI, k = `KP_W*2*3.14159/60`, T = `TI_W`.
5. **Convention dq de PSIM :** avec les blocs abc-dqo / dqo-abc de PSIM, l'axe q sort avec le signe opposé.
   Comme dans l'exemple, on garde un gain **−1** sur la sortie q du bloc abc-dqo (→ `Iq`) et un gain **−1**
   sur `Vq` avant le bloc dqo-abc. Avec cette convention, **aucun décalage de θ n'est nécessaire** (le moteur
   suit la consigne du premier coup). La sonde `Vq` est placée avant ce gain −1.
6. **Découplage :** l'exemple contient des termes de découplage / compensation de f.é.m. ; leurs gains ont été
   mis à 0 pour respecter la structure PI simple du §3.
7. **Partie puissance :** les deux sources 250 V à point milieu de l'exemple ont été remplacées par
   `VBAT` + `RBAT` + `CBUS` (tension initiale de `CBUS` = `VBAT` pour éviter l'appel de courant au démarrage),
   masse sur le bus −. Le capteur `Ibat` est sur le retour (bus − → batterie −), orienté pour que le courant de
   décharge soit positif.
8. **MLI :** gains `2/VBAT` après dqo-abc, limiteurs ±1, porteuse triangulaire 2 V crête-à-crête, décalage −1,
   fréquence `FPWM`.

### Résultats obtenus (F8, moyennes Simview)

| Fenêtre | N_mes (tr/min) | Iq (A) | Id (A) | Te (N·m) | Vbus (V) | Ibat (A) |
|---|---|---|---|---|---|---|
| Stationnaire 2,0–2,4 s | 1463,2 | 108,0 | 0,02 | 129,6 | 373,3 | 54,8 |
| Manœuvre 3,2–3,45 s | 1826,7 (consigne 2069) | 239 (saturé) | 0,4 | 286 | – | – |

Durée de calcul : environ 4 min. Rendement onduleur + moteur en stationnaire ≈ 19,9 kW / 20,4 kW ≈ 97 %
(interrupteurs idéaux).

**Limitation observée :** avec `IQ_MAX = 240` A, le couple maximal (≈ 290 N·m) ne laisse qu'une faible réserve
au-dessus du couple de charge. Le moteur ne peut donc pas suivre la pente de 1500 tr/min/s :
il atteint 1463 tr/min vers 1,65 s seulement, et pendant la manœuvre il est encore en accélération à
courant limité (≈ 1830 tr/min dans la fenêtre 3,2–3,45 s au lieu de 2069). Ce n'est pas une erreur de
schéma. Pour atteindre 2069 tr/min avant 3,2 s, il faut augmenter `IQ_MAX` (ordre de grandeur 350–400 A),
réduire `DNDT` ou allonger la manœuvre (`T_RET`). Le PI de vitesse n'a pas d'anti-windup : léger dépassement
de Iq (≈ 140 A) au retour au stationnaire vers 4,0 s.
