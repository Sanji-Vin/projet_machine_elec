Use computer use to build a PSIM simulation for my school project (taxi-drone eVTOL, moteur synchrone à aimants permanents, commande vectorielle).

**Context: read these files first**
- `D:\projet_machine_elec\simulation\psim\GUIDE_PSIM.md`: the full build guide (blocks, where to find them in the PSIM menus, parameters, wiring, probe names, checks). Follow it exactly.
- `D:\projet_machine_elec\simulation\psim\parametres_psim.txt`: the parameter file. Type the variable **names** (e.g. `Rs`, `KP_I`) in the block fields, never the numbers.
- `D:\projet_machine_elec\simulation\psim\lancer_psim.py`: the script that runs the finished schematic. Probe names must match the ones it expects.
- Reference PSIM examples, useful to see how the blocks look and connect: `D:\PSIM\PSIM9.1.4_softkey\examples\Motor Drive\pmsm-pwm.sch` and `...\Motor Drive\position sensors\Absolute Encoder PMSM Drive.sch`.

**Software**
PSIM 9.1.4: `D:\PSIM\PSIM9.1.4_softkey\PSIM.exe`. Windows 11. Interface in English.

**How to work**
1. Open PSIM, create a new schematic and save it right away as `D:\projet_machine_elec\simulation\psim\msap_evtol.psimsch`. Save again (Ctrl+S) after each section.
2. Build in this order and check each stage before moving on:
   a. Simulation Control + Parameter File.
   b. Power stage (battery, RBAT, CBUS, 3-phase inverter, PMSM, torque sensor, speed sensor, mechanical load). Zoom in before wiring; check every wire actually connects to a pin (PSIM shows unconnected pins as small circles).
   c. Control (speed reference, angle θ, abc→dq, the 3 PI controllers, dq→abc, sine-triangle PWM).
   d. Probes with the exact names in the guide §4.
3. Run with F8. Read the warnings/errors and fix them. Open Simview and check the values in guide §5 (hover ≈1463 tr/min, Iq ≈107 A, Te ≈130 N·m, Id ≈0). If the motor doesn't follow the speed reference, apply the θ offset fix from §5.
4. When it works, close PSIM and run in a terminal: `python D:\projet_machine_elec\simulation\psim\lancer_psim.py`, then show me the comparison table and look at the figures in `D:\projet_machine_elec\figures\psim\`.

**Rules**
- Only work inside PSIM, the terminal and the project folder `D:\projet_machine_elec`. Do not touch other apps or files.
- If a menu or block is not where the guide says, look in the PSIM element menus or in the reference examples (you can copy a block from an example with copy/paste) instead of guessing.
- If you are stuck on the same step for more than ~5 attempts, stop and ask me; describe what you see.
- Keep everything in French in the schematic (labels/comments), but talk to me in English.
- Do not commit anything to git.
- At the end, give me a short summary: what was built, the check values, any change you had to make compared to the guide (update `GUIDE_PSIM.md` with those fixes).
