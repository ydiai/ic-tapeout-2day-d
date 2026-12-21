* LDO: behavioral error amp (VCVS, finite gain) + PMOS pass device + divider; line/load regulation and load-step droop
.param VDD_SCALE=1.0
.temp 27
.model PM PMOS (LEVEL=1 VTO=-0.5 KP=80u LAMBDA=0.05)
Vin vin 0 DC {2.0*VDD_SCALE}
Vref ref 0 DC 0.6
Eamp g 0 fb ref 200
M1 out g vin vin PM W=2000u L=0.5u
R1 out fb 10k
R2 fb 0 10k
Cout out 0 1u
Rload out 0 600
Iload out 0 PULSE(0 20m 20u 1u 1u 30u 100u)
.tran 0.1u 100u
.control
run
meas tran vpre avg v(out) from=15u to=19u
meas tran vmin min v(out) from=20u to=50u
meas tran vpost avg v(out) from=45u to=49u
let vout_v = vpre
let droop_mv = (vpre - vmin)*1000
let load_reg_mv = (vpre - vpost)*1000
echo "RESULT vout_v = $&vout_v"
echo "RESULT droop_mv = $&droop_mv"
echo "RESULT load_reg_mv = $&load_reg_mv"
quit
.endc
.end
