* Sallen‑Key 2nd‑order Butterworth LPF – 10 kHz 3 dB cutoff, ~4 dB passband gain
.param VDD_SCALE=1.0
.temp 27
*--- design parameters -------------------------------------------------
.param GAIN=1.58          ; ≈4 dB low‑frequency gain
.param R1=12.6k          ; chosen for area/power trade‑off
.param R2=12.6k
.param C1=1.27n
.param C2=1.27n
*--- ideal voltage‑controlled voltage source (op‑amp) ------------------
Eamp out 0 inp inn {GAIN}
*--- Sallen‑Key network -----------------------------------------------
Vin inp 0 DC 0 AC 1
R1 inp n1 {R1}
R2 n1 out {R2}
C1 n1 0 {C1}
C2 out 0 {C2}
*--- AC analysis ------------------------------------------------------
.ac dec 100 1 1meg
.control
run
* low‑frequency gain (10 Hz)
meas ac g_low find vdb(out) at=10
* 3 dB cutoff frequency
meas ac g0 find vdb(out) at=10k
let tgt = g0 - 3.0103
meas ac f3 when vdb(out)=$&tgt cross=last
let f3db_khz = f3/1000
* passband peak (10 Hz → 20 kHz)
meas ac pk max vdb(out) from=10 to=20k
let peaking_db = pk - g_low
* attenuation at 100 kHz
meas ac g100k find vdb(out) at=100k
let atten_100khz_db = g_low - g100k
*--- output results ----------------------------------------------------
echo "RESULT f3db_khz = $&f3db_khz"
echo "RESULT passband_gain_db = $&g_low"
echo "RESULT peaking_db = $&peaking_db"
echo "RESULT atten_100khz_db = $&atten_100khz_db"
quit
.endc
.end
