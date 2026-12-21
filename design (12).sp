* 2nd-order Sallen-Key Butterworth low-pass, fc ~ 4 kHz, ideal VCVS amplifier (K = 1.586)
.param VDD_SCALE=1.0
.temp 27
.param R=10k
.param C=3.979n
.param K=1.586
Vin in 0 DC 0 AC 1
R1 in a {R}
R2 a b {R}
C1 a out {C}
C2 b 0 {C}
E1 out 0 b 0 {K}
.ac dec 100 1 10meg
.control
run
meas ac g0 find vdb(out) at=1
let tgt = g0 - 3.0103
meas ac f3 when vdb(out)=$&tgt cross=last
meas ac pk max vdb(out) from=1 to=4k
meas ac g40k find vdb(out) at=40k
let f3db_khz = f3/1000
let passband_gain_db = g0
let peaking_db = pk - g0
let atten_10x_db = g0 - g40k
echo "RESULT f3db_khz = $&f3db_khz"
echo "RESULT passband_gain_db = $&passband_gain_db"
echo "RESULT peaking_db = $&peaking_db"
echo "RESULT atten_10x_db = $&atten_10x_db"
quit
.endc
.end
