* Bandgap Reference: PTAT + CTAT, 0.6V, 28nm HPC, PSRR, Startup
.param VDD_SCALE=1.0
.temp 27
.model NM NMOS (LEVEL=1 VTO=0.5 KP=200u LAMBDA=0.05 CGSO=0.3n CGDO=0.3n)
.model PM PMOS (LEVEL=1 VTO=-0.5 KP=80u LAMBDA=0.05)

* Supply
Vdd vdd 0 DC {1.8*VDD_SCALE}

* Startup Kick (prevents latch-up)
Ikick 0 vdd PULSE(0 1u 0 1n 1n 5n 1)

* Bias Current Source (tracks supply)
Ibias vdd ibias 10u
Mbias ibias ibias 0 0 NM W=1u L=0.5u

* PTAT Generator (Widlar style)
* Vbe1 - Vbe2 = Iptat * Rptat
* Iptat = Ibias * (1 + Rptat/Rtail)
Rtail vdd tail 10k
Rptat tail ptat 5k
Mptat ptat ptat 0 0 NM W=10u L=0.5u
Mptat2 ptat ptat 0 0 NM W=10u L=0.5u

* CTAT Generator (Diode)
* Vbe_ctat = Vbe of Mctat
Mctat ctat ctat 0 0 NM W=1u L=0.5u

* Summing Amplifier (Current Summing)
* Isum = Iptat + Ictat
* Vref = Isum * Rsum
Rsum sum ref 10k
Msum sum sum 0 0 NM W=10u L=0.5u

* Output Buffer (High Impedance)
Rout ref out 1Meg

* AC Analysis: Inject ripple at supply, measure output
Vin ripple vdd 0 DC {1.8*VDD_SCALE} AC 1
.ac dec 100 1 100meg
.control
run
meas ac psrr_1mhz find vdb(out) at=1meg
echo "RESULT psrr_1mhz = $&psrr_1mhz"
quit
.endc

* Transient Analysis: Startup & Ripple
.tran 0.1u 10u
.control
run
meas tran vref_nominal_mv max v(out) from=8u to=10u
meas tran startup_time_us when v(out)=0.6 rise=1
echo "RESULT vref_nominal_mv = $&vref_nominal_mv"
echo "RESULT startup_time_us = $&startup_time_us"
quit
.endc
.end
