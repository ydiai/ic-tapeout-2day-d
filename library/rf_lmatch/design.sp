* L-section impedance match 50 ohm source -> 200 ohm load at 100 MHz (series L, shunt C): return loss and match bandwidth
.param VDD_SCALE=1.0
.temp 27
.param F0=100meg
Vin in 0 DC 0 AC 1
Rs in a 50
Ls a b 137.8n
Cp b 0 13.78p
Rl b 0 200
.ac dec 400 10meg 1g
.control
run
* 輸入阻抗 Zin = v(a)/(-i(Vin))，反射係數 Gamma = (Zin-50)/(Zin+50)，回波損耗 = -20log|Gamma|
let zin = v(a)/(-i(Vin))
let gam = (zin - 50)/(zin + 50)
let rl_db = -vdb(gam)
meas ac rl100 find rl_db at=100meg
meas ac f1 when rl_db=10 rise=1
meas ac f2 when rl_db=10 fall=1
let return_loss_db = rl100
let match_bw_mhz = (f2 - f1)/1e6
echo "RESULT return_loss_db = $&return_loss_db"
echo "RESULT match_bw_mhz = $&match_bw_mhz"
quit
.endc
.end
