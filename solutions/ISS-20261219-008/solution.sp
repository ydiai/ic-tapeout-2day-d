* 2nd‑order Sallen‑Key Butterworth LPF, 10 kHz f3dB, 3.5‑4.5 dB gain, ≥38 dB @100 kHz
.param VDD_SCALE=1.0
.temp 27
*--- Supply (ideal) -------------------------------------------------------
Vdd vdd 0 DC {1.0*VDD_SCALE}
*--- Input source ---------------------------------------------------------
Vin in 0 AC 1
*--- Sallen‑Key network ---------------------------------------------------
* component values (rounded to E‑12 series)
R1 in n1 2.8k
R2 n1 out 2.8k
C1 n1 0 3.3n
C2 out 0 10n
* ideal non‑inverting VCVS, gain K = 2.2
Eamp out 0 in n1 2.2
*--- AC analysis ---------------------------------------------------------
.ac dec 100 1 1meg
.control
run
* low‑frequency gain (≈1 Hz)
meas ac g_low find vdb(out) at=1
* 3‑dB cutoff frequency (must be inside sweep range)
let tgt = g_low - 3.0103
meas ac f3 when vdb(out)=$&tgt cross=last
let f3db_khz = f3/1000
* peak gain inside pass‑band (search 1 Hz‑9 kHz)
meas ac g_pk max vdb(out) from=1 to=9k
let peaking_db = g_pk - g_low
* attenuation at 100 kHz
meas ac g_100k find vdb(out) at=100k
let atten_100khz_db = g_low - g_100k
* output results
echo "RESULT f3db_khz = $&f3db_khz"
echo "RESULT passband_gain_db = $&g_low"
echo "RESULT peaking_db = $&peaking_db"
echo "RESULT atten_100khz_db = $&atten_100khz_db"
quit
.endc
.end
