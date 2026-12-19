* NMOS common-source amplifier (level-1 model) with current-mirror bias (tracks supply/corners): gain, bandwidth, power
.param VDD_SCALE=1.0
.temp 27
.model NM NMOS (LEVEL=1 VTO=0.5 KP=200u LAMBDA=0.05 CGSO=0.3n CGDO=0.3n)
Vdd vdd 0 DC {1.8*VDD_SCALE}
Rref vdd gb 40k
M2 gb gb 0 0 NM W=10u L=0.5u
Rg gb g 1Meg
Cin in g 10p
Vin in 0 DC 0 AC 1
RD vdd d 5k
M1 d g 0 0 NM W=20u L=0.5u
CL d 0 100f
.ac dec 50 1k 10g
.control
op
let power_mw = -i(Vdd)*v(vdd)*1000
echo "RESULT power_mw = $&power_mw"
run
meas ac gmax max vdb(d) from=100k to=1meg
let gain_db = gmax
let tgt = gmax - 3.0103
meas ac fbw when vdb(d)=$&tgt cross=last
let f3db_mhz = fbw/1e6
echo "RESULT gain_db = $&gain_db"
echo "RESULT f3db_mhz = $&f3db_mhz"
quit
.endc
.end
