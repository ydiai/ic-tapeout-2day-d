* Bandgap Reference with Startup Latch-Up Immunity and Load Transient
.param VDD_SCALE=1.0
.temp 27
.model NM NMOS (LEVEL=1 VTO=0.4 KP=100u LAMBDA=0.05)
.model PM PMOS (LEVEL=1 VTO=-0.4 KP=60u LAMBDA=0.05)
.model QN NPN (IS=1e-15 BF=150 VAF=100)
Vdd vdd 0 PULSE(0 {1.8*VDD_SCALE} 0 1n 1n 1u 200u)
Vsc sc 0 DC {VDD_SCALE}
Q1 c1 b1 e1 QN
Q2 c2 b2 e2 QN
R1 c1 b1 10k
R2 c2 b2 10k
R3 e1 0 1k
R4 e2 0 8k
Eamp g 0 b2 b1 500
Rpole g 0 1Meg
Cpole g 0 100p
Mp vref g vdd vdd PM W=50u L=0.5u
Cout vref 0 100p
Rdiv1 vref fb 100k
Rdiv2 fb 0 100k
Mstart vref start 0 0 NM W=10u L=0.5u
Rstart vdd start 1Meg
Cstart start 0 1p
Vkick start 0 PULSE(0 100u 0 1n 1n 10n 100n)
Iload vref 0 PWL(0 0 10n 0 20n 1m 100u 1m)
Vac vdd 0 AC 1 SIN(0 0.1 1meg)
.ac dec 100 100k 10meg
.tran 1n 200u
.control
op
run
meas tran vref_dc avg v(vref) from=150u to=200u
let vref_nom_mv = vref_dc*1000
echo "RESULT vref_nom_mv = $&vref_nom_mv"
meas ac psrr_1mhz find vdb(vref) at=1meg
let psrr_1mhz_db = -psrr_1mhz
echo "RESULT psrr_1mhz_db = $&psrr_1mhz_db"
meas tran vpre avg v(vref) from=15u to=19u
meas tran vmin min v(vref) from=20u to=50u
let load_reg_mv = (vpre - vmin)*1000
echo "RESULT load_reg_mv = $&load_reg_mv"
meas tran tstart when v(vref)=0.9*vref_dc rise=1
let startup_time_us = tstart*1e6
echo "RESULT startup_time_us = $&startup_time_us"
quit
.endc
.end
