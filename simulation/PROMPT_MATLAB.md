MATLAB is installed. The professor wants a MATLAB simulation for our project n°9 (taxi-drone eVTOL, moteur synchrone à aimants permanents). Please build it.

**Before writing code**
1. Find MATLAB on this machine (`where matlab`, or look under `C:\Program Files\MATLAB\`), note the release, and run `matlab -batch "ver"` to see which toolboxes I have (Simulink, Simscape Electrical, Control System Toolbox...). Tell me what you found.
2. Read `simulation/simulation_evtol.py`. It is the reference model. Reuse **exactly** the same parameters (drone VX-8 950 kg, 8 rotors Ø2 m, MSAP 14 paires de pôles, λ = 0.0575 Wb, Rs = 0.025 Ω, Ls = 100 µH, batterie 108S 60 kWh, etc.) so the MATLAB results match the figures already in the presentation.

**What to build** (in `simulation/matlab/`, everything in French: comments, plot titles, axis labels, legends)
1. `parametres_evtol.m`: all parameters in one script, plus the derived values (KT, hover point, max point).
2. `msap_commande_vectorielle.m`: a dq-model of the PMSM with field-oriented control (commande vectorielle) driving one rotor:
   - Park/Clarke transforms, current loops on id/iq (id = 0), speed loop, PI tuning by pole placement / compensation with the tuning explained in comments;
   - onduleur modelled as an average model (moyen) with voltage saturation at Vdc/√3;
   - propeller load C = CQ·ρ·n²·D⁵ + friction;
   - scenario: start-up → hover → step to 2× thrust (manœuvre) → return to hover.
   - Plots: speed (consigne vs mesure), id/iq, phase currents ia/ib/ic, Vd/Vq, couple électromagnétique vs charge, puissance et rendement.
3. `mission_evtol.m`: the full mission (décollage → croisière → atterrissage) like `simuler_mission` in Python: battery SOC, voltage, power, motor temperature.
4. `panne_moteur.m`: one-motor failure in hover with reallocation of thrust across the 7 remaining rotors (same `B_ALLOC` logic as the Python).
5. If Simulink is available: also a Simulink model `msap_foc.slx` of point 2 (built programmatically from a `.m` script so it can be regenerated), with a scope screenshot. If Simulink is not available, skip it and tell me.
6. `main_evtol.m`: runs everything and saves the figures as PNG into `figures/matlab/`.

**Checks**
- Run everything with `matlab -batch` and fix all errors and warnings.
- Compare key numbers with the Python version (hover speed in tr/min, hover torque, power per motor, mission energy). Give me a small table; any gap over ~5% must be explained.
- Look at the generated PNGs yourself to check they are readable.

**Then**
- Add one or two slides to the presentation (`presentation/index.html`) for the "commande & dimensionnement" part showing the MATLAB results (keep the `data-speaker` attributes, ask me which speaker presents them).
- Give me a short French explanation (5–6 bullet points) of the FOC simulation that I can say out loud to the professor, and the command to run the demo live in MATLAB.
- Do not commit until I've looked at the results.
