* 6 GHz CMOS cascode LNA with inductive source degeneration (28 nm bulk CMOS)
.param VDD_SCALE=1.0
.temp 27

* ---------- Device models ----------
.model NM NMOS (LEVEL=1 VTO=0.45 KP=300u LAMBDA=0.02 CGSO=0.2n CGDO=0.2n)
.model PM PMOS (LEVEL=1 VTO=-0.45 KP=150u LAMBDA=0.02 CGSO=0.2n CGDO=0.2n)

* ---------- Power supply ----------
Vdd vdd 0 DC {1.8*VDD_SCALE}
Vsc sc 0 DC {VDD_SCALE}

* ---------- Bias network ----------
Ibias vdd bias 0 DC 3.3m
Rbias bias 0 10k
Cbias bias 0 1p

* ---------- LNA core ----------
* Input matching network (50 Ω source → inductive source degeneration)
Ls in n 0.65n          ; Ls ≈ 0.65 nH → X≈2π·6 GHz·Ls≈24.5 Ω
Rs in n 0.5            ; series resistance modelling Q≈10 (R= X/Q)

* Cascode stage: M1 (common-gate) / M2 (common-source with source degeneration)
M1 out n vdd vdd NM W=400u L=0.035u
M2 n src bias 0 NM W=400u L=0.035u

* Load inductance for output matching
Lload out vdd 0.45n
Rload out 0 1k

* ---------- Two‑port definition ----------
V1 in 0 DC 0 AC 1 portnum 1 z0 50
V2 out 0 DC 0 AC 0 portnum 2 z0 50

* ---------- S‑parameter analysis ----------
.sp lin 101 5g 7g

* ---------- Noise analysis ----------
.noise v(out) V1 lin 5g 7g 10

* ---------- Transient two‑tone stimulus ----------
Vt1 in 0 DC 0 AC 0 SIN(0 0.001 6.001g)
Vt2 in 0 DC 0 AC 0 SIN(0 0.001 5.999g)
.tran 0.02n 2u uic

.control
run

* ---- S‑parameter extraction (index 51 → 6 GHz) ----
let idx = 51
let s11_db = db(s_1_1[idx])
let s21_db = db(s_2_1[idx])
let s12_db = db(s_1_2[idx])
let s22_db = db(s_2_2[idx])

* ---- Rollett stability factor K (6 GHz) ----
let s11 = s_1_1[idx]
let s21 = s_2_1[idx]
let s12 = s_1_2[idx]
let s22 = s_2_2[idx]
let d = s11*s22 - s12*s21
let numK = 1 - mag(s11)^2 - mag(s22)^2 + mag(d)^2
let denK = 2*mag(s12*s21)
let stability_k_ratio = numK/denK

* ---- Noise figure at 6 GHz (TT corner) ----
setplot noise1
let nf_lin = inoise_spectrum[idx]^2/(4*1.380649e-23*300.15*50)
let nf_min_db = 10*log10(nf_lin)

* ---- Two‑tone IIP3 extraction ----
setplot tran1
fourier v(out) 6g start=1u stop=2u npoints=4096
let fund_idx = 301
let im3_idx = fund_idx + 3
let fund_mag = mag(v(out)[fund_idx])
let im3_mag = mag(v(out)[im3_idx])
let iip3_dbm = -60 + (fund_mag - im3_mag)/2

* ---- Output results ----
echo "RESULT nf_min_db = $&nf_min_db"
echo "RESULT s21_db = $&s21_db"
echo "RESULT s11_db = $&s11_db"
echo "RESULT iip3_dbm = $&iip3_dbm"
echo "RESULT stability_k_ratio = $&stability_k_ratio"
quit
.endc
.end
