* 5 GHz inductive‑degeneration LNA, 28 nm CMOS, VDD scaled
.param VDD_SCALE=1.0
.temp 27
*--- Device models -------------------------------------------------
.model NM NMOS (LEVEL=1 VTO=0.45 KP=250u LAMBDA=0.04 CGSO=0.2n CGDO=0.2n)
.model PM PMOS (LEVEL=1 VTO=-0.45 KP=150u LAMBDA=0.04 CGSO=0.2n CGDO=0.2n)
*--- Power supply -------------------------------------------------
Vdd vdd 0 DC {1.2*VDD_SCALE}
*--- Bias circuit (current mirror) --------------------------------
Ibias vdd ib 20u
Mref ib ib 0 0 NM W=5u L=0.1u
*--- LNA core ----------------------------------------------------
* Source degeneration inductor (Q≈10 at 5 GHz, L≈1.5 nH)
Ls src 0 1.5n
* Input matching network (series L, shunt C)
Lmatch in src 0.8n
Cmatch src 0 0.6p
* NMOS transistor
M1 out src 0 0 NM W=30u L=0.1u
* Load inductor (degeneration to improve linearity)
Ld out 0 1.2n
* Load resistor (sets gain, area‑aware)
RL out 0 2k
*--- AC source ----------------------------------------------------
Vin in 0 AC 1
Rs in in 50
*--- Output node for S‑parameter extraction -----------------------
Vout out 0
*--- AC analysis -------------------------------------------------
.ac dec 200 1meg 10gig
.control
run
*--- Gain at 5 GHz (S21) -----------------------------------------
meas ac g5 find vdb(Vout) at=5g
let gain_db = g5
*--- Input return loss S11 at 5 GHz -------------------------------
* Reflection coefficient Γ = (V(in)-Vin)/Vin ; |Γ| in dB = vdb(V(in)-Vin)
meas ac s11db find vdb(V(in)-Vin) at=5g
let s11_db = s11db
*--- Noise figure (NF) -------------------------------------------
* Noise analysis referenced to source resistance 50 Ω
.noise V(Vout) Vdd
* Extract NF at 5 GHz (NF = 10·log10(1+F) , F = noise_factor)
meas noise nf_lin find vdb(noise) at=5g
let nf_db = 10*log10(1+10**(nf_lin/10))
*--- Two‑tone IIP3 measurement ------------------------------------
* Generate two tones 4.99 GHz and 5.01 GHz, 1 µW each (−30 dBm)
Vt1 t1 0 SIN(0 0.707 4.99g 0 0)
Vt2 t2 0 SIN(0 0.707 5.01g 0 0)
* Combine tones through 50 Ω source network
Rsrc1 t1 in 50
Rsrc2 t2 in 50
.tran 0.02n 2u uic
run
* Fundamental amplitudes at output
meas tran a1 max v(Vout) from=0.5u to=1u
meas tran a2 max v(Vout) from=1.5u to=2u
* Third‑order intermodulation product at 5 GHz (2·f1‑f2)
meas tran im3 max v(Vout) from=0.99g to=1.01g
* Compute IIP3 using standard two‑tone formula
let iip3_dbm = 2*30 + 20*log10(a1) - (20*log10(im3)-30)   * a1 in V (1 µW → 30 dBm)
*--- Stability factor K (Rollett) -------------------------------
* Extract S‑parameters from AC (using V(in) and V(out))
* Assume source/load 50 Ω, compute K = (1‑|S11|²‑|S22|²+|Δ|²)/(2·|S12·S21|)
let s11 = (v(in)-Vin)/Vin
let s22 = (v(Vout)-0)/Vin
let s21 = v(Vout)/Vin
let s12 = v(in)/Vout
let delta = s11*s22 - s12*s21
let k_factor = (1 - mag(s11)**2 - mag(s22)**2 + mag(delta)**2) / (2*mag(s12)*mag(s21))
*--- Inductor Q extraction (from Lmatch) -------------------------
* Q = ω·L / R_series ; approximate series resistance from metal sheet 0.05 Ω/□, L≈0.8 nH → R≈0.2 Ω
let f5 = 5g
let omega = 2*3.14159265*f5
let r_series = 0.2
let inductor_q = omega*0.8n/r_series
*--- Power consumption --------------------------------------------
let iavg = -i(Vdd)
let power_mw = iavg*{1.2*VDD_SCALE}*1000
*--- Output results -----------------------------------------------
echo "RESULT gain_db = $&gain_db"
echo "RESULT s11_db = $&s11_db"
echo "RESULT nf_db = $&nf_db"
echo "RESULT iip3_dbm = $&iip3_dbm"
echo "RESULT inductor_q = $&inductor_q"
echo "RESULT k_factor = $&k_factor"
echo "RESULT power_mw = $&power_mw"
quit
.endc
.end
