* 2nd‑order Sallen‑Key Butterworth LPF, 10 kHz ≈ 3 dB point, 4 dB passband gain
.param VDD_SCALE=1.0
.temp 27
.param R=10k
.param C=1.6n
.param K=1.586          ; 20·log10(K) ≈ 4 dB, Butterworth Q≈0.707
Vdd vdd 0 DC {1.2*VDD_SCALE}
Vin in 0 DC 0 AC 1
R1 in a {R}
R2 a b {R}
C1 a out {C}
C2 b 0 {C}
E1 out 0 b 0 {K}       ; ideal VCVS, no supply current
.ac dec 100 1 1meg
.control
run
* low‑frequency gain (≈10 Hz)
meas ac g0 find vdb(out) at=10
let tgt = g0 - 3.0103
* 3‑dB cutoff frequency
meas ac f3 when vdb(out)=$&tgt cross=last
* maximum gain in passband (to detect peaking)
meas ac pk max vdb(out) from=10 to=20k
* gain at 100 kHz
meas ac g100k find vdb(out) at=100k
let f3db_khz = f3/1000
let passband_gain_db = g0
let peaking_db = pk - g0
let atten_100khz_db = g0 - g100k
echo "RESULT f3db_khz = $&f3db_khz"
echo "RESULT passband_gain_db = $&passband_gain_db"
echo "RESULT peaking_db = $&peaking_db"
echo "RESULT atten_100khz_db = $&atten_100khz_db"
quit
.endc
.end
