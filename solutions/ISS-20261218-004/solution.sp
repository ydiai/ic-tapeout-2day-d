* Sallen-Key 2nd-order Butterworth low-pass filter design
.param VDD_SCALE=1.0
.temp 27

*--- Component values (ideal) ---
* Desired cutoff ~10 kHz, Butterworth Q=0.707, gain≈1.5 (3.5 dB)
* Choose C1=C2=10 nF → ω0=1/RC → R = 1/(ω0·C) = 1/(2π·10k·10n)=1.59 kΩ
* Use R1=R2=1.59k, Rf=R3=R4=2.39k to set non‑inverting gain =1+Rf/R3≈1.5
R1 n1 0 1.59k
R2 out n2 1.59k
R3 n2 0 2.39k
R4 out n3 2.39k
C1 n1 n3 10n
C2 n2 out 10n

* Ideal voltage‑controlled voltage source (non‑inverting buffer)
Eamp out 0 n1 0 1.5

* Power supply (not used by ideal VCVS but kept for completeness)
Vdd vdd 0 DC 5

*--- AC analysis ---
.ac dec 100 1 1Meg
.control
run

* Low‑frequency gain (at 10 Hz)
meas ac gain_dc find vdb(out) at=10
let gain_target = gain_dc

* 3‑dB cutoff frequency
let tgt3db = gain_dc - 3.0103
meas ac f3db_khz find vdb(out) at=$&tgt3db cross=last
let f3db_khz = f3db_khz/1e3

* Passband peak (max gain in 10 Hz‑9.5 kHz)
meas ac pk_max max vdb(out) from=10 to=9500
let peaking_db = pk_max - gain_dc

* Attenuation at 100 kHz
meas ac att_100khz_db find vdb(out) at=100k
let atten_100khz_db = gain_dc - att_100khz_db

* Output results
echo "RESULT f3db_khz = $&f3db_khz"
echo "RESULT passband_gain_db = $&gain_dc"
echo "RESULT peaking_db = $&peaking_db"
echo "RESULT atten_100khz_db = $&atten_100khz_db"
quit
.endc
