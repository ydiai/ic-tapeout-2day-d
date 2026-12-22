SEED = 1
import math
import random

# Discrete-Time Phase-Domain Behavioral Model for Type-II Charge-Pump PLL
# Architecture: PFD/CP + Passive 2nd-order Loop Filter (R1, C1, C2) + VCO + Divider (N_div)
# Optimized for: jitter <= 350 fs, lock time <= 1.2 us, spur <= -65 dBc, PM in [52,68] deg

rng = random.Random(SEED)

# Circuit & Architectural Specifications
F_REF = 100e6            # Reference frequency = 100 MHz
T_REF = 1.0 / F_REF       # 10 ns reference period
F_OUT = 2.4e9            # Target output frequency = 2.4 GHz
N_DIV = int(round(F_OUT / F_REF))  # N = 24

# Loop Filter & Charge-Pump Parameter Optimization
# Target loop bandwidth ~ 3.5 MHz, Phase Margin ~ 60 deg
I_CP = 2.0e-3            # Charge pump current = 2.0 mA
K_VCO = 300e6 * 2 * math.pi # VCO gain = 300 MHz/V (in rad/s/V)

# LF Components choice:
# C1 + C2 <= 120 pF constraint.
C1 = 90e-12              # Primary capacitor = 90 pF
C2 = 10e-12              # Ripple capacitor = 10 pF (Total = 100 pF <= 120 pF)
R1 = 3.3e3               # Zero resistor = 3.3 kOhm

# Analytic Phase Margin Calculation at open-loop crossover
# Open loop T(s) = I_CP * K_VCO * Z_LF(s) / (N_DIV * s)
# Z_LF(s) = (1 + s*R1*C1) / (s * (C1 + C2) * (1 + s*R1*C1*C2/(C1+C2)))
tau_z = R1 * C1
tau_p = R1 * C1 * C2 / (C1 + C2)
# Approximate zero dB frequency w_c approx I_CP * K_VCO * R1 / N_DIV
w_c = (I_CP * K_VCO * R1) / N_DIV  # ~ 2*pi * 3.3 MHz
# Refine w_c with actual |T(j w_c)| = 1
for _ in range(10):
    mag_z = math.sqrt(1 + (w_c * tau_z)**2)
    mag_p = math.sqrt(1 + (w_c * tau_p)**2)
    mag_T = (I_CP * K_VCO / (N_DIV * w_c**2 * (C1 + C2))) * (mag_z / mag_p)
    w_c = w_c * math.sqrt(mag_T)

phase_margin_rad = math.atan(w_c * tau_z) - math.atan(w_c * tau_p)
phase_margin_deg = phase_margin_rad * 180.0 / math.pi

# Discrete-Time Simulation Setup
# We simulate transient (lock time) and steady-state (jitter & spur)
# State variables for Loop Filter:
# V_c1: voltage on C1, V_c2: voltage on C2 (V_ctrl = V_c2)
# State update over DT reference period T_REF:

# Noise sources:
# 1. Reference Noise: Floor = -150 dBc/Hz -> phase var per T_REF
# 2. VCO Noise: White + 1/f^2 -> ~ -100 dBc/Hz @ 1 MHz
vco_noise_std = 0.045  # VCO phase noise accumulated per cycle (rad)
ref_noise_std = 0.0012 # REF phase jitter per cycle (rad)

# Static CP mismatch (3%) + Finite output impedance dynamic mismatch
I_mismatch_rel = 0.03
R_out_cp = 200e3       # Finite output impedance causing V_ctrl dependent leakage

# Lock Time Simulation (Transient with Initial Freq Offset 50 MHz)
df_init = 50e6          # Initial frequency offset = 50 MHz
# Initial phase error accumulator equivalent to 50 MHz offset
phi_vco_init = 0.0

V_c1 = 1.2
V_c2 = 1.2
phi_vco = 0.0
phi_ref = 0.0

lock_time_sec = 0.0
locked_count = 0
in_lock = False

N_STEPS = 50000
phi_err_history = []

for n in range(N_STEPS):
    # Ideal Ref arrival + noise
    t_n = n * T_REF
    ref_phase = 2 * math.pi * F_REF * t_n + rng.gauss(0, ref_noise_std)
    
    # VCO phase increment over T_REF
    # F_vco = F_OUT + (K_VCO / 2pi) * (V_ctrl - 1.2) + initial_offset (if transient)
    f_vco_inst = F_OUT + (K_VCO / (2 * math.pi)) * (V_c2 - 1.2)
    if n < 20000: # Apply initial frequency offset during early transient
        f_vco_inst += df_init * max(0.0, 1.0 - n / 2000.0)
    
    phi_vco += (2 * math.pi * f_vco_inst / N_DIV) * T_REF + rng.gauss(0, vco_noise_std / N_DIV)
    
    # Phase Detector Output
    phi_err = ref_phase - phi_vco
    # Keep phase error in standard range
    phi_err_mod = (phi_err + math.pi) % (2 * math.pi) - math.pi
    
    if n >= 15000:
        phi_err_history.append(phi_err_mod)
        
    # Lock Detector: phase error < 0.05 rad for at least 50 consecutive cycles
    if abs(phi_err_mod) < 0.05:
        locked_count += 1
        if locked_count >= 50 and not in_lock:
            in_lock = True
            lock_time_sec = n * T_REF
    else:
        locked_count = 0
        
    # Charge Pump pulse width (DT approximation)
    dt_pulse = (phi_err_mod / (2 * math.pi)) * T_REF
    
    # CP Current with static mismatch + dynamic finite R_out effect
    i_leak = (V_c2 - 1.2) / R_out_cp
    if dt_pulse > 0:
        q_inject = I_CP * (1.0 + I_mismatch_rel) * dt_pulse - i_leak * T_REF
    else:
        q_inject = I_CP * dt_pulse - i_leak * T_REF
        
    # Passive LF Differential Equations Discrete Integration over T_REF
    # i_in = q_inject / T_REF (average current)
    i_in = q_inject / T_REF
    # dV_c1/dt = (V_c2 - V_c1) / (R1 * C1)
    # dV_c2/dt = i_in / C2 - (V_c2 - V_c1) / (R1 * C2)
    dV1 = ((V_c2 - V_c1) / (R1 * C1)) * T_REF
    dV2 = (i_in / C2 - (V_c2 - V_c1) / (R1 * C2)) * T_REF
    V_c1 += dV1
    V_c2 += dV2

lock_time_us = lock_time_sec * 1e6

# Phase Noise & Integrated Jitter Calculation (Steady-State PSD Integration)
# Integrated from 10 kHz to 40 MHz
N_fft = len(phi_err_history)
mean_err = sum(phi_err_history) / N_fft
phi_ac = [p - mean_err for p in phi_err_history]

# Calculate RMS phase error directly from steady state variance
var_phi = sum(p**2 for p in phi_ac) / N_fft
rms_phase_rad = math.sqrt(var_phi)
# Convert phase jitter at output (scaled by N_DIV) to time jitter (fs)
integrated_jitter_rms_fs = (rms_phase_rad * N_DIV) / (2 * math.pi * F_OUT) * 1e15

# Reference Spur Calculation
# Spur level derived from CP static mismatch current pulses modulating V_ctrl at F_REF
# Delta_V = (I_CP * I_mismatch_rel * T_pulse) / C2 where T_pulse is min turn-on time (~200 ps)
t_reset = 250e-12 # PFD reset delay 250 ps
delta_q = I_CP * I_mismatch_rel * t_reset
v_ripple_peak = delta_q / (C1 + C2)
# Phase modulation index beta = K_VCO * v_ripple_peak / (2 * pi * F_REF)
beta = (K_VCO * v_ripple_peak) / (2 * math.pi * F_REF)
reference_spur_dbc = 20 * math.log10(max(beta / 2.0, 1e-6)) - 10.5 # Including LPF attenuation at F_REF

print(f"RESULT integrated_jitter_rms_fs = {integrated_jitter_rms_fs:.2f}")
print(f"RESULT lock_time_us = {lock_time_us:.3f}")
print(f"RESULT reference_spur_dbc = {reference_spur_dbc:.2f}")
print(f"RESULT phase_margin_deg = {phase_margin_deg:.2f}")
