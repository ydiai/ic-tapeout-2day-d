* 8-bit binary-weighted capacitor DAC (charge redistribution), ideal switches: MSB transition 0x7F -> 0x80
.param VDD_SCALE=1.0
.temp 27
.model SWM SW (VT=0.5 VH=0.1 RON=1k ROFF=1e12)
Vref vref 0 DC 1.0
* top plate reset switch (closed while rst=1)
Vrst rst 0 PWL(0 1 10n 1 10.1n 0)
Srst top 0 rst 0 SWM
C0 top b0 10f
C1 top b1 20f
C2 top b2 40f
C3 top b3 80f
C4 top b4 160f
C5 top b5 320f
C6 top b6 640f
C7 top b7 1280f
Cdummy top 0 10f
Vh0 h0 0 PWL(0 0 20n 0 20.1n 1 100n 1 100.1n 0)
Vl0 l0 0 PWL(0 1 20n 1 20.1n 0 100n 0 100.1n 1)
Sh0 b0 vref h0 0 SWM
Sl0 b0 0 l0 0 SWM
Vh1 h1 0 PWL(0 0 20n 0 20.1n 1 100n 1 100.1n 0)
Vl1 l1 0 PWL(0 1 20n 1 20.1n 0 100n 0 100.1n 1)
Sh1 b1 vref h1 0 SWM
Sl1 b1 0 l1 0 SWM
Vh2 h2 0 PWL(0 0 20n 0 20.1n 1 100n 1 100.1n 0)
Vl2 l2 0 PWL(0 1 20n 1 20.1n 0 100n 0 100.1n 1)
Sh2 b2 vref h2 0 SWM
Sl2 b2 0 l2 0 SWM
Vh3 h3 0 PWL(0 0 20n 0 20.1n 1 100n 1 100.1n 0)
Vl3 l3 0 PWL(0 1 20n 1 20.1n 0 100n 0 100.1n 1)
Sh3 b3 vref h3 0 SWM
Sl3 b3 0 l3 0 SWM
Vh4 h4 0 PWL(0 0 20n 0 20.1n 1 100n 1 100.1n 0)
Vl4 l4 0 PWL(0 1 20n 1 20.1n 0 100n 0 100.1n 1)
Sh4 b4 vref h4 0 SWM
Sl4 b4 0 l4 0 SWM
Vh5 h5 0 PWL(0 0 20n 0 20.1n 1 100n 1 100.1n 0)
Vl5 l5 0 PWL(0 1 20n 1 20.1n 0 100n 0 100.1n 1)
Sh5 b5 vref h5 0 SWM
Sl5 b5 0 l5 0 SWM
Vh6 h6 0 PWL(0 0 20n 0 20.1n 1 100n 1 100.1n 0)
Vl6 l6 0 PWL(0 1 20n 1 20.1n 0 100n 0 100.1n 1)
Sh6 b6 vref h6 0 SWM
Sl6 b6 0 l6 0 SWM
Vh7 h7 0 PWL(0 0 100n 0 100.1n 1 400n 1 400.1n 0)
Vl7 l7 0 PWL(0 1 100n 1 100.1n 0 400n 0 400.1n 1)
Sh7 b7 vref h7 0 SWM
Sl7 b7 0 l7 0 SWM
.tran 0.05n 300n
.control
run
meas tran v1 find v(top) at=95n
meas tran v2 find v(top) at=250n
let lsb_v = v2 - v1
let dev = abs(v(top) - v2)
let thr = 0.5*lsb_v
meas tran tset when dev=$&thr fall=last td=100n
let lsb_mv = lsb_v*1000
let settle_ns = (tset - 100n)*1e9
echo "RESULT lsb_mv = $&lsb_mv"
echo "RESULT settle_ns = $&settle_ns"
quit
.endc
.end
