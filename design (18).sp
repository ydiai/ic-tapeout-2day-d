* Sample-and-hold: clock-driven switch (ideal VCSW with Ron/Roff) + hold cap; acquisition error, droop and settling
.param VDD_SCALE=1.0
.temp 27
.model SW1 SW (Ron=200 Roff=1e10 Vt=0.9 Vh=0.05)
Vclk clk 0 PULSE(0 {1.8*VDD_SCALE} 1u 1n 1n 2u 10u)
Vsig in 0 DC 0.6
S1 in hold clk 0 SW1
Chold hold 0 5p
Rleak hold 0 1e9
.tran 0.5n 12u
.control
run
meas tran vacq find v(hold) at=2.9u
meas tran vh1 find v(hold) at=4u
meas tran vh2 find v(hold) at=10u
meas tran tsettle when v(hold)=0.5994 rise=1
let acq_error_mv = abs(vacq - 0.6)*1000
let droop_mv_per_us = (vh1 - vh2)*1000/6
let settle_ns = (tsettle - 1u)*1e9
echo "RESULT acq_error_mv = $&acq_error_mv"
echo "RESULT droop_mv_per_us = $&droop_mv_per_us"
echo "RESULT settle_ns = $&settle_ns"
quit
.endc
.end
