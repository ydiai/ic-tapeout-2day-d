SEED = 1
# Discrete-Time Phase-Domain Behavioral Model for Type-II PLL
# 2nd-order active loop filter (CP -> R2,C2 -> C1 to ground), VCO KVCO, PFD/CP at FREF
# Metrics: integrated jitter (10k-40M), lock time (50MHz freq offset), ref spur (3% CP mismatch), phase margin
import math, random, cmath

rng = random.Random(SEED)

# ---------------- PLL / technology parameters ----------------
FREF      = 100e6          # reference frequency
Fvco0     = 2.4e9          # free-running VCO frequency
KVCO      = 200e6          # VCO gain (Hz/V)
ICP       = 100e-6         # charge pump current
Ndiv      = 24             # divide ratio (2.4GHz/100MHz)
KPD       = ICP / (2*math.pi)   # phase detector gain (A/rad)
KVCO_RAD  = 2*math.pi*KVCO      # VCO gain (rad/s/V)

# Loop filter: series R2-C2 in parallel with C1 (type-II, 2nd order)
C1 = 60e-12
C2 = 40e-12
R2 = 4.0e3                 # zero resistor
CTOT = C1 + C2             # <= 120 pF

# Loop natural frequency & damping (continuous-time approx for initial guess)
wn = math.sqrt(KPD*KVCO_RAD/(Ndiv*CTOT))          # rad/s
zeta = R2*C2*wn/2.0
fclk = wn/(2*math.pi)                               # loop bandwidth approx

# ---------------- Noise sources ----------------
# CP current mismatch (static) -> reference spur
MISMATCH = 0.03

# VCO phase noise: Leeson-like (flat floor + 1/f^2 region)
VCO_FLOOR = 1e-12          # rad^2/Hz at high offset
VCO_FLICKER_CORNER = 1e6   # Hz
VCO_K = 1e-6               # rad^2 (for 1/f^2 term: K/f^2)

# CP shot noise (white current noise)
CP_SHOT = 2*1.602e-19*ICP  # A^2/Hz

# LPF resistor thermal noise (R2)
R2_NOISE = 4*1.38e-23*300*R2  # V^2/Hz

# Reference clock phase noise (white)
REF_PHASE_NOISE = 1e-13    # rad^2/Hz

# ---------------- Discrete-time simulation ----------------
TREF = 1.0/FREF
STEPS = 50000
dt = TREF

# State variables
phase_err = 0.0            # radians (theta_ref - theta_div)
freq_err  = 2*math.pi*50e6 # initial frequency offset (rad/s)
vctrl     = 0.0            # control voltage
vcap2     = 0.0            # voltage across C2 (zero resistor drop)

# Integrators for phase (VCO)
vco_phase = 0.0

# Data logging
phase_err_hist = []
vctrl_hist = []
t_hist = []

# Precompute filter coefficients (backward Euler)
# C1 dvc1/dt = icp - vcap2/R2  ;  C2 dvcap2/dt = vcap2/R2 ... actually current split
# Simplified: icp flows into parallel of (R2+C2) and C1
# vctrl = vcap1 ; vcap2 = vctrl - icp*R2 (when CP on)
# Use discrete update:
# i_c1 = icp - (vctrl - vcap2)/R2  -> dvctrl = i_c1/C1 * dt
# dvcap2 = (vctrl - vcap2)/R2 / C2 * dt

for step in range(STEPS):
    t = step*dt
    
    # PFD output: up/down pulses (ideal, no dead zone)
    # phase error drives frequency correction
    # CP current: +ICP if phase_err > 0 else -ICP (simplified bang-bang from sign)
    # For linear model use proportional: icp = KPD * phase_err (but limited)
    icp = ICP if phase_err > 0 else -ICP
    
    # Add CP mismatch (static offset)
    icp_mismatch = ICP * MISMATCH * (1 if step % 2 == 0 else -1)  # periodic at FREF/2
    
    # Loop filter update (discrete)
    i_r2 = (vctrl - vcap2)/R2
    dvctrl = (icp + icp_mismatch - i_r2)/C1 * dt
    dvcap2 = i_r2/C2 * dt
    vctrl += dvctrl
    vcap2 += dvcap2
    
    # VCO: frequency = Fvco0 + KVCO*vctrl + freq_err (initial offset)
    # phase increment
    dtheta = (2*math.pi*(Fvco0 + KVCO*vctrl) + freq_err)*dt/Ndiv
    vco_phase += dtheta
    
    # Reference phase
    ref_phase = 2*math.pi*FREF*t
    
    # Phase error (modulo 2pi)
    phase_err = ref_phase - vco_phase
    # wrap to [-pi, pi]
    while phase_err > math.pi: phase_err -= 2*math.pi
    while phase_err < -math.pi: phase_err += 2*math.pi
    
    # Add noise sources to control voltage (discrete injection)
    # CP shot noise -> voltage noise on C1
    vnoise_cp = rng.gauss(0, math.sqrt(CP_SHOT*dt)/C1)
    vctrl += vnoise_cp
    
    # VCO phase noise (integrated frequency noise)
    # phase noise PSD -> frequency noise -> phase increment noise
    df_vco = rng.gauss(0, math.sqrt(VCO_FLOOR*dt))  # simplified
    vco_phase += 2*math.pi*df_vco*dt
    
    # Reference phase noise
    ref_phase += rng.gauss(0, math.sqrt(REF_PHASE_NOISE*dt))
    phase_err = ref_phase - vco_phase
    while phase_err > math.pi: phase_err -= 2*math.pi
    while phase_err < -math.pi: phase_err += 2*math.pi
    
    if step > 1000:  # skip initial transient for logging
        phase_err_hist.append(phase_err)
        vctrl_hist.append(vctrl)
        t_hist.append(t)

# ---------------- Lock time detection ----------------
# Find time when |phase_err| < 0.05 rad persistently (last 1000 cycles)
lock_threshold = 0.05
lock_window = 1000
lock_time_us = None
for i in range(len(phase_err_hist)-lock_window, 0, -1):
    window = phase_err_hist[i:i+lock_window]
    if all(abs(x) < lock_threshold for x in window):
        lock_time_us = t_hist[i]*1e6
        break
if lock_time_us is None:
    lock_time_us = t_hist[-1]*1e6

# ---------------- Integrated jitter (10kHz - 40MHz) ----------------
# Use VCO phase noise model integrated over offset range
f1 = 10e3
f2 = 40e6
# Integrate VCO 1/f^2 + floor
# Closed phase noise transfer: high freq -> VCO passes, low freq -> suppressed
# Approximate: integrate open-loop VCO noise weighted by closed-loop HPF
n_points = 10000
jitter_var = 0.0
for i in range(n_points):
    f = f1 * (f2/f1)**(i/(n_points-1))  # log scale
    df = f * (f2/f1)**(1/(n_points-1)) - f
    # Closed-loop transfer for VCO noise (approx 2nd order HPF)
    s = 2*math.pi*f
    h_vco = abs(s**2 / (s**2 + 2*zeta*wn*s + wn**2))**2
    psd_vco = VCO_FLOOR + VCO_K/(f**2 + VCO_FLICKER_CORNER**2)
    jitter_var += psd_vco * h_vco * df
# Add reference and CP noise contributions (simplified)
jitter_var += REF_PHASE_NOISE * (f2 - f1)
integrated_jitter_rms_fs = math.sqrt(jitter_var)/(2*math.pi*Fvco0) * 1e15

# ---------------- Reference spur (dBc) ----------------
# CP mismatch creates periodic current at FREF -> spur at carrier offset
# Spur level approx: 20*log10(mismatch * ICP * |Z(j*2pi*FREF)| / (2*pi*Fvco0 * Ndiv))
s_ref = 2*math.pi*FREF
z_filter = R2/(1 + 1j*s_ref*R2*C2) + 1/(1j*s_ref*C1)  # simplified impedance
spur_voltage = MISMATCH * ICP * abs(z_filter)
# Phase modulation index
beta = spur_voltage * KVCO_RAD / (2*math.pi*FREF*Ndiv)
ref_spur_dbc = 20*math.log10(beta/2)  # small angle approx: spur/carrier = beta/2

# ---------------- Phase margin ----------------
# Open loop transfer: G(s) = KPD*KVCO/(Ndiv*s) * (1+s*R2*C2)/(s*(C1+C2+s*R2*C1*C2))
# Find unity gain crossover
def open_loop_mag_phase(f):
    s = 1j*2*math.pi*f
    num = (1 + s*R2*C2)
    den = s * (s*(C1+C2) + s**2*R2*C1*C2)  # simplified
    g = KPD*KVCO_RAD/Ndiv * num/den
    return abs(g), math.degrees(cmath.phase(g))

# Binary search for 0 dB crossover
f_lo, f_hi = 1e3, 10e6
for _ in range(100):
    f_mid = (f_lo+f_hi)/2
    mag, _ = open_loop_mag_phase(f_mid)
    if mag > 1:
        f_lo = f_mid
    else:
        f_hi = f_mid
fc = (f_lo+f_hi)/2
_, phase_at_fc = open_loop_mag_phase(fc)
phase_margin_deg = 180 + phase_at_fc

# ---------------- Output ----------------
print(f"RESULT integrated_jitter_rms_fs = {integrated_jitter_rms_fs:.2f}")
print(f"RESULT lock_time_us = {lock_time_us:.4f}")
print(f"RESULT reference_spur_dbc = {ref_spur_dbc:.2f}")
print(f"RESULT phase_margin_deg = {phase_margin_deg:.2f}")
