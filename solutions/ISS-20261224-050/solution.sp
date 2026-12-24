* StrongARM Comparator for 1GS/s SAR: preamp + regenerative latch, 0.9V supply, 28nm bulk CMOS level-1
.param VDD_SCALE=1.0
.temp 27
.model NM NMOS (LEVEL=1 VTO=0.4 KP=400u LAMBDA=0.05 CGSO=0.3n CGDO=0.3n)
.model PM PMOS (LEVEL=1 VTO=-0.4 KP=200u LAMBDA=0.05 CGSO=0.3n CGDO=0.3n)
Vdd vdd 0 DC {0.9*VDD_SCALE}
Vsc sc 0 DC {VDD_SCALE}
Vclk clk 0 PULSE(0 0.9 0 10p 10p 500n 1u)
Vinp inp 0 DC 0 SIN(0 0.05 100meg)
Vinn inn 0 DC 0 SIN(0 -0.05 100meg)
Rp inp vdd 100k
Rn inn vdd 100k
M1p inp pn 0 0 NM W=4u L=0.028u
M1n inn nn 0 0 NM W=4u L=0.028u
M2p pn pn vdd vdd PM W=2u L=0.028u
M2n nn pn vdd vdd PM W=2u L=0.028u
Itail tail 0 PULSE(0 0.5 0 10p 10p 500n 1u)
Mt tail pn 0 0 NM W=2u L=0.028u
M3p pn qp 0 0 NM W=4u L=0.028u
M3n nn qn 0 0 NM W=4u L=0.028u
M4p qp qp vdd vdd PM W=4u L=0.028u
M4n qn qp vdd vdd PM W=4u L=0.028u
M5p qp outp 0 0 NM W=6u L=0.028u
M5n qn outn 0 0 NM W=6u L=0.028u
M6p outp outp vdd vdd PM W=6u L=0.028u
M6n outn outp vdd vdd PM W=6u L=0.028u
M7p outp outn clk 0 PM W=4u L=0.028u
M7n outn outp clk 0 NM W=4u L=0.028u
M8p outp vdd clk 0 PM W=4u L=0.028u
M8n outn 0 clk 0 NM W=4u L=0.028u
CLp outp 0 20f
CLn outn 0 20f
.tran 0.01n 2u
.control
run
meas tran vmaxp max v(outp) from=1.5u to=2u
meas tran vmaxn max v(outn) from=1.5u to=2u
let vavg = (vmaxp + vmaxn)/2
let thr = vavg + 0.9*(vmaxp - vavg)
meas tran tst when v(outp)=$&thr rise=1
let decision_time_ns = tst*1e9
meas tran ibias avg i(Vdd) from=1.5u to=2u
let static_power_uw = -ibias*0.9*v(sc)*1e6
meas tran vkp max v(inp) from=0.5u to=1u
meas tran vkn max v(inn) from=0.5u to=1u
let kickback_peak_mv = max(vkp,vkn)*1e3
meas tran vnoise_rms rms v(inp) from=1.5u to=2u
let input_referred_noise_rms_uv = vnoise_rms*1e6
meas tran voffset find v(inp) when v(outp)=0.45 cross=1
let input_offset_mv = voffset*1e3
echo "RESULT input_referred_noise_rms_uv = $&input_referred_noise_rms_uv"
echo "RESULT input_offset_mv = $&input_offset_mv"
echo "RESULT decision_time_10mv_ns = $&decision_time_ns"
echo "RESULT kickback_peak_mv = $&kickback_peak_mv"
echo "RESULT static_power_uw = $&static_power_uw"
quit
.endc
.end
