* Parallel-LC band-pass between 50 ohm source and 50 ohm load (centre ~100 MHz): centre frequency, -3 dB bandwidth, insertion loss
.param VDD_SCALE=1.0
.temp 27
.param L=10n
.param C=253.3p
Vin in 0 DC 0 AC 1
Rs in b 50
Lp b m {L}
Rser m 0 0.5
Cp b 0 {C}
Rl b 0 50
.ac dec 400 10meg 1g
.control
run
meas ac pk max vdb(b) from=30meg to=300meg
meas ac fpk max_at vdb(b) from=30meg to=300meg
let tgt = pk - 3.0103
meas ac f1 when vdb(b)=$&tgt rise=1
meas ac f2 when vdb(b)=$&tgt fall=1
let fc_mhz = fpk/1e6
let bw_mhz = (f2 - f1)/1e6
let insertion_loss_db = -(pk + 6.0206)
echo "RESULT fc_mhz = $&fc_mhz"
echo "RESULT bw_mhz = $&bw_mhz"
echo "RESULT insertion_loss_db = $&insertion_loss_db"
quit
.endc
.end
