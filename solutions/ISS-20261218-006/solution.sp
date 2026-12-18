* 2nd‑order Sallen‑Key Butterworth LPF, 10 kHz f‑3 dB, ~4 dB passband gain
.param VDD_SCALE=1.0
.temp 27

*--- Supply -------------------------------------------------
Vdd vdd 0 DC {1.0*VDD_SCALE}

*--- Input source -------------------------------------------
Vin in 0 DC 0 AC 1

*--- Sallen‑Key network --------------------------------------
* R1,R2 set the op‑amp (ideal VCVS) gain K = 1+R2/R1 ≈ 1.58 (≈4 dB)
R1 in n1 10k
R2 n1 out 5.8k
* Equal RC values give ω0≈2π·10 kHz
C1 n1 0 1.6n
C2 out 0 1.6n

*--- Ideal non‑inverting buffer (VCVS) -----------------------
* Eamp: V(out) = K·V(n1) , K = 1+R2/R1
Eamp out 0 n1 0 {1+5.8k/10k}

*--- AC analysis --------------------------------------------
.ac dec 100 1 1meg

.control
run

* Low‑frequency gain (≈passband gain)
meas ac g0 find vdb(out) at=10
let tgt = g0 - 3.0103
* -3 dB frequency
meas ac f3 when vdb(out)=$&tgt cross=last
let f3db_khz = f3/1000

* Peak gain inside passband (0‑20 kHz)
meas ac pk max vdb(out) from=10 to=20k
let peaking_db = pk - g0

* Gain at 100 kHz
meas ac g100k find vdb(out) at=100k
let atten_100khz_db = g0 - g100k

* Output the required metrics
echo "RESULT f3db_khz = $&f3db_khz"
echo "RESULT passband_gain_db = $&g0"
echo "RESULT peaking_db = $&peaking_db"
echo "RESULT atten_100khz_db = $&atten_100khz_db"

quit
.endc
.end
