* 2nd‑order Sallen‑Key Butterworth low‑pass filter targeting 10 kHz 3 dB point
.param VDD_SCALE=1.0
.param GAIN=10**(4/20)   ; 4 dB low‑frequency gain
.param R=10k
.param C=1.6n
.temp 27

* Power supply (scaled by VDD_SCALE)
Vdd vdd 0 DC {0.8*VDD_SCALE}
Vss vss 0 DC {0}

* Input source (small‑signal AC)
Vin in 0 AC 1 SIN(0 1 10)   ; 10 Hz test tone, AC amplitude = 1 V

* Ideal Sallen‑Key network
R1 in n1 {R}
R2 n1 out {R}
C1 n1 0 {C}
C2 out 0 {C}

* Ideal voltage‑controlled voltage source (non‑inverting buffer)
Eamp out 0 in 0 VALUE={GAIN*V(in)}

* AC analysis
.ac lin 100 1 1Meg

* Find 3‑dB cutoff (|Vout| = 1/√2)
.meas ac f3db find v(out) when mag(v(out))=0.7071

* Peak gain in the pass‑band (max |Vout| before f3db)
.meas ac peak max mag(v(out)) when freq < $&f3db
.meas ac peaking_db param 20*log10($&peak)

* Attenuation at 100 kHz
.meas ac atten_100khz param 20*log10(1/mag(v(out) at 100k))

.control
run
echo "RESULT f3db = $&f3db"
echo "RESULT passband_gain_db = $&peak"
echo "RESULT peaking_db = $&peaking_db"
echo "RESULT atten_100khz_db = $&atten_100khz"
quit
.endc
