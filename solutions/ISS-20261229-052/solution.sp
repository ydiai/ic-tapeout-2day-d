* 2.4GHz Robust Class-E Power Amplifier for Inter-Chip RF Link
.param VDD_SCALE=1.0
.temp 27
.model NMOS_RF NMOS (LEVEL=1 VTO=0.45 KP=250u GAMMA=0.4 LAMBDA=0.05 CJ=1.0e-3 CJSW=2.0e-10 TOX=4e-9 CGSO=2.5e-10 CGDO=2.5e-10)

Vdd1 vdd1 0 DC {1.8*VDD_SCALE}
Vdd2 vdd2 0 DC {1.8*VDD_SCALE}
Vsc sc 0 DC {VDD_SCALE}

* 2.4GHz Driver Input Signal
Vin in 0 PULSE(0 {1.8*VDD_SCALE} 0 20p 20p 188.33p 416.67p)

* Nominal Load Circuit (50 Ohm)
M1 vd1 in 0 0 NMOS_RF W=360u L=0.18u
Lrfc1 vdd1 vd1 3.2n
Csh1 vd1 0 0.55p
Lres1 vd1 vx1 5.8n
Cres1 vx1 out1 0.85p
RL1 out1 0 50

* Mismatched Load Circuit (VSWR 1.5:1 worst phase: R=75, C_offset=0.4pF)
M2 vd2 in 0 0 NMOS_RF W=360u L=0.18u
Lrfc2 vdd2 vd2 3.2n
Csh2 vd2 0 0.55p
Lres2 vd2 vx2 5.8n
Cres2 vx2 out2 0.85p
RL2 out2 0 75
CL2 out2 0 0.4p

.tran 5p 10n

.control
run
* Meas Nominal
meas tran vdrain_pk_nom max v(vd1) from=7.9167n to=10.0n
meas tran vout1_rms rms v(out1) from=7.9167n to=10.0n
meas tran idc1_avg avg i(Vdd1) from=7.9167n to=10.0n

let pout_mw = (vout1_rms^2 / 50) * 1000
let p_out_dbm = 10 * (ln(pout_mw) / ln(10))
let pdc1_mw = (-idc1_avg) * 1.8 * v(sc) * 1000
let drain_efficiency_pct = (pout_mw / pdc1_mw) * 100

* Meas Mismatched
meas tran vdrain_pk_mis max v(vd2) from=7.9167n to=10.0n
meas tran vout2_rms rms v(out2) from=7.9167n to=10.0n
meas tran idc2_avg avg i(Vdd2) from=7.9167n to=10.0n

let pout2_mw = (vout2_rms^2 / 75) * 1000
let pdc2_mw = (-idc2_avg) * 1.8 * v(sc) * 1000
let mismatched_de_pct = (pout2_mw / pdc2_mw) * 100

let v_drain_peak_v = vdrain_pk_nom
if vdrain_pk_mis > vdrain_pk_nom
  let v_drain_peak_v = vdrain_pk_mis
end

echo "RESULT p_out_dbm = $&p_out_dbm"
echo "RESULT drain_efficiency_pct = $&drain_efficiency_pct"
echo "RESULT mismatched_de_pct = $&mismatched_de_pct"
echo "RESULT v_drain_peak_v = $&v_drain_peak_v"
quit
.endc
.end
