* Sallen‑Key 2nd‑order low‑pass filter for AI‑accelerator supply noise suppression
.param VDD_SCALE=1.0
.temp 27
* Power supply
Vdd VDD 0 DC 1.0*VDD_SCALE
* Input source (1 V AC)
Vin in 0 DC 0 AC 1
* Ideal op‑amp (very high open‑loop gain)
Eop out 0 in_op 0 1e6
* Feedback network to set gain K = 1 + Rfb/Rg = 1.5 (≈3.5 dB)
Rg in_op out 10k
Rfb out in_op 5k
* Sallen‑Key RC network (R1 = R2 = 1.6 kΩ, C1 = C2 = 10 nF → ω0 ≈ 2π·10 kHz)
R1 in node1 1.6k
R2 node1 out 1.6k
C1 node1 0 10n
C2 out 0 10n
* AC analysis
.ac dec 100 1 1meg
.control
run
* Low‑frequency gain (≈10 Hz)
meas ac g0 find vdb(out) at=10
* –3 dB cutoff frequency
let tgt = g0 - 3.0103
meas ac f3 when vdb(out)=$&tgt cross=last
let f3db_khz = f3/1000
* Pass‑band peak (max gain between 10 Hz and 20 kHz)
meas ac pk max vdb(out) from=10 to=20k
let peaking_db = pk - g0
* Attenuation at 100 kHz
meas ac g100k find vdb(out) at=100k
let atten_100khz_db = g0 - g100k
* Output results
echo "RESULT f3db_khz = $&f3db_khz"
echo "RESULT passband_gain_db = $&g0"
echo "RESULT peaking_db = $&peaking_db"
echo "RESULT atten_100khz_db = $&atten_100khz_db"
quit
.endc
.end
