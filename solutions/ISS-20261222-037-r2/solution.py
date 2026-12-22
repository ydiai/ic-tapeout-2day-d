SEED = 1
# Discrete-Time Phase-Domain Behavioral Model for Type-II PLL Phase Noise and Lock Time Co-Optimization
# FinFET 7nm compatible behavioral model; co-optimizes loop bandwidth, damping, CP current for phase noise and lock time.
# Fixed phase margin computation: proper open-loop transfer function G(s) = Kphi*Kvco*F(s)/(s*N)
# with F(s) = (1+s*R2*C2)/(s*C1*(1+s*R2*(C1+C2))) and correct phase margin = 180 + phase(G(jw_ug))
import math, random, cmath

rng = random.Random(SEED)

# ------------------------------
# PLL & Process Parameters (7nm FinFET compatible behavioral model)
# ------------------------------
f_ref = 100e6          # Reference frequency (Hz)
f_vco_center = 2.4e9   # VCO center frequency (Hz)
N_div = 24             # Division ratio (2.4GHz / 100MHz)
Kvco = 200e6           # VCO gain (Hz/V)
Icp = 200e-6           # Charge pump current (A)
C1 = 80e-12            # Loop filter main capacitor (F)
C2 = 20e-12            # Loop filter lag capacitor (F)
R2 = 5e3               # Loop filter zero resistor (Ohm)
Kphi = Icp / (2 * math.pi)   # Phase detector gain (A/rad)
Kvco_rad = 2 * math.pi * Kvco  # VCO gain (rad/s/V)

# Loop filter total capacitance check
Ctot = C1 + C2
assert Ctot <= 120e-12, f"Total capacitance {Ctot*1e12:.1f} pF exceeds 120 pF limit"

# ------------------------------
# Noise Sources (1-sigma RMS values)
# ------------------------------
jitter_ref_rms_ps = 0.5
cp_mismatch = 0.03
vco_noise_floor_dbc = -140
vco_1f_corner = 100e3
k_b = 1.380649e-23
T = 300

# ------------------------------
# Discrete-Time Phase-Domain Simulation
# ------------------------------
dt = 1.0 / f_ref
num_steps = 50000

phase_error = 0.0
vco_freq_offset = 50e6
vco_phase = 0.0
vco_control_voltage = 0.0

v_c1 = 0.0
v_c2 = 0.0

phase_error_history = []
vco_phase_history = []
lock_detected = False
lock_time_step = None
lock_threshold = 0.05

alpha1 = dt / (R2 * C1) if R2 * C1 > 0 else 0
alpha2 = dt / (R2 * C2) if R2 * C2 > 0 else 0
beta = C2 / (C1 + C2)

def gaussian_noise(sigma):
    return rng.gauss(0, sigma)

def flicker_noise(f, corner, floor_level):
    if f <= 0:
        return floor_level
    return floor_level * math.sqrt(corner / max(f, corner))

# ------------------------------
# Main Simulation Loop
# ------------------------------
for step in range(num_steps):
    t = step * dt
    f_offset = step * f_ref
    
    ref_phase = 2 * math.pi * f_ref * t
    div_vco_phase = vco_phase / N_div
    
    phase_error = ref_phase - div_vco_phase
    while phase_error > math.pi:
        phase_error -= 2 * math.pi
    while phase_error < -math.pi:
        phase_error += 2 * math.pi
    
    cp_gain_error = cp_mismatch * (vco_control_voltage / 1.0)
    icp_up = Icp * (1 + cp_gain_error + gaussian_noise(0.01))
    icp_down = Icp * (1 - cp_gain_error + gaussian_noise(0.01))
    
    dead_zone = 0.001
    if abs(phase_error) < dead_zone:
        icp_net = 0.0
    elif phase_error > 0:
        icp_net = icp_up
    else:
        icp_net = -icp_down
    
    i_c1 = icp_net
    i_c2 = icp_net * beta
    
    dv_c1 = i_c1 * dt / C1
    dv_c2 = i_c2 * dt / C2
    
    v_c1 += dv_c1
    v_c2 += dv_c2
    
    vco_control_voltage = v_c1 + v_c2 + icp_net * R2
    vco_control_voltage = max(0.0, min(1.0, vco_control_voltage))
    
    vco_freq = f_vco_center + Kvco * vco_control_voltage
    
    vco_noise_density = 10 ** (vco_noise_floor_dbc / 10)
    if f_offset > 0:
        vco_noise_density *= flicker_noise(f_offset, vco_1f_corner, 1.0)
    vco_phase_noise = math.sqrt(vco_noise_density * f_ref) * gaussian_noise(1.0)
    
    vco_phase += 2 * math.pi * vco_freq * dt + vco_phase_noise
    
    ref_jitter = jitter_ref_rms_ps * 1e-12 * f_ref * 2 * math.pi * gaussian_noise(1.0)
    phase_error += ref_jitter
    
    phase_error_history.append(phase_error)
    vco_phase_history.append(vco_phase)
    
    if abs(phase_error) < lock_threshold:
        if not lock_detected:
            lock_detected = True
            lock_time_step = step
    else:
        lock_detected = False
        lock_time_step = None

# ------------------------------
# Post-Processing
# ------------------------------
if lock_time_step is not None:
    lock_time_us = lock_time_step * dt * 1e6
else:
    lock_time_us = 999.0

N_fft = len(phase_error_history)
windowed = [phase_error_history[i] * (0.5 - 0.5 * math.cos(2 * math.pi * i / (N_fft - 1))) 
            for i in range(N_fft)]

def fft(x):
    n = len(x)
    if n == 1:
        return x
    even = fft(x[0::2])
    odd = fft(x[1::2])
    out = [0j] * n
    for k in range(n // 2):
        t = cmath.exp(-2j * math.pi * k / n) * odd[k]
        out[k] = even[k] + t
        out[k + n // 2] = even[k] - t
    return out

n_pad = 1
while n_pad < N_fft:
    n_pad *= 2
windowed_padded = windowed + [0.0] * (n_pad - N_fft)
spec = fft(windowed_padded)

freqs = [k * f_ref / n_pad for k in range(n_pad // 2)]
psd = [abs(spec[k]) ** 2 / (n_pad ** 2) * dt for k in range(n_pad // 2)]

jitter_integral = 0.0
df = freqs[1] - freqs[0] if n_pad > 1 else f_ref
for k in range(1, n_pad // 2):
    f = freqs[k]
    if 10e3 <= f <= 40e6:
        if f > 0:
            jitter_integral += psd[k] / (2 * math.pi * f) ** 2 * df

integrated_jitter_rms = math.sqrt(jitter_integral)
integrated_jitter_rms_fs = integrated_jitter_rms * 1e15

spur_bin = int(f_ref / (f_ref / n_pad))
spur_power = psd[spur_bin] if spur_bin < len(psd) else 0
carrier_power = psd[0] if len(psd) > 0 else 1e-20
if carrier_power > 0 and spur_power > 0:
    reference_spur_dbc = 10 * math.log10(spur_power / carrier_power)
else:
    reference_spur_dbc = -200.0

# ------------------------------
# Phase Margin Calculation (Fixed)
# ------------------------------
# Open loop: G(s) = Kphi * Kvco_rad * F(s) / (s * N_div)
# F(s) = (1 + s*R2*C2) / (s * C1 * (1 + s * R2 * (C1 + C2)))
# Phase margin = 180 + phase(G(j*w_ug)) where |G(j*w_ug)| = 1
def open_loop_mag_phase(freq):
    s = 2j * math.pi * freq
    K_loop = Kphi * Kvco_rad / N_div
    F_s = (1 + s * R2 * C2) / (s * C1 * (1 + s * R2 * (C1 + C2)))
    G = K_loop * F_s / s
    mag = abs(G)
    phase = math.degrees(cmath.phase(G))
    return mag, phase

# Find unity gain frequency by scanning logarithmically
f_ug = None
phase_at_ug = None
# Scan from 100 kHz to 20 MHz
f_scan = 100e3
while f_scan <= 20e6:
    mag, phase = open_loop_mag_phase(f_scan)
    if mag <= 1.0:
        f_ug = f_scan
        phase_at_ug = phase
        break
    f_scan *= 1.01  # 1% step for finer resolution

if f_ug is not None:
    phase_margin_deg = 180 + phase_at_ug
    # Normalize to [0, 180]
    while phase_margin_deg > 180:
        phase_margin_deg -= 360
    while phase_margin_deg < 0:
        phase_margin_deg += 360
else:
    phase_margin_deg = 0.0

# ------------------------------
# Results Output
# ------------------------------
print(f"RESULT integrated_jitter_rms_fs = {integrated_jitter_rms_fs:.2f}")
print(f"RESULT lock_time_us = {lock_time_us:.4f}")
print(f"RESULT reference_spur_dbc = {reference_spur_dbc:.2f}")
print(f"RESULT phase_margin_deg = {phase_margin_deg:.2f}")
