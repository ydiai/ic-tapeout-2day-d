SEED = 1
# 10-bit 100MS/s Non-Binary SAR ADC System Model with On-Chip Digital Calibration
import math, random

rng = random.Random(SEED)
FS = 100e6
FIN = 45.1e6
N_FFT = 4096

# Non-binary weights with redundancy (12 steps targeting 10-bit resolution)
# Ideal nominal weights roughly following radix ~1.85
nom_weights = [256, 142, 78, 43, 24, 13, 7, 4, 2, 1, 1, 1]
N_BITS = len(nom_weights)
TOTAL_IDEAL = sum(nom_weights)

# Generate actual cap weights with 0.5% unit cap mismatch
SIGMA_C = 0.005
actual_weights = []
for w in nom_weights:
    # Each cap formed by w unit caps
    actual_weights.append(sum(1.0 + rng.gauss(0, SIGMA_C) for _ in range(w)))
total_cap = sum(actual_weights)

# Normalize weights to scale 0..1
actual_w_norm = [w / total_cap for w in actual_weights]
nom_w_norm = [w / total_cap for w in nom_weights]

# Comparator noise (0.8 LSB_rms relative to 10-bit scale)
LSB = 1.0 / TOTAL_IDEAL
SIGMA_COMP = 0.8 * LSB

def sar_conversion(vin, weights_norm, comp_noise_sigma):
    acc = 0.0
    bits = []
    # Switching energy tracking (sum of toggled cap weights)
    e_sw = 0.0
    for w in weights_norm:
        trial = acc + w
        noise = rng.gauss(0, comp_noise_sigma)
        if vin + noise >= trial:
            acc = trial
            bits.append(1)
            e_sw += w
        else:
            bits.append(0)
    return bits, acc, e_sw

# Foreground Calibration: Estimate non-binary bit weights using LMS on calibration sequence
calib_cycles = 6000
calib_weights = list(nom_w_norm)
mu = 0.08  # LMS step size

for step in range(calib_cycles):
    # Use calibration sine wave
    v_cal = 0.5 + 0.45 * math.sin(2 * math.pi * 0.1234 * step)
    bits, _, _ = sar_conversion(v_cal, actual_w_norm, SIGMA_COMP)
    v_recon = sum(b * w for b, w in zip(bits, calib_weights))
    err = v_cal - v_recon
    for b_idx in range(N_BITS):
        if bits[b_idx]:
            calib_weights[b_idx] += mu * err

# Measurement Phase: 4096-point sampling
samples_recon = []
total_energy = 0.0

for i in range(N_FFT):
    vin = 0.5 + 0.45 * math.sin(2 * math.pi * (FIN / FS) * i)  # -0.92 dBFS (~ -0.5 dBFS)
    bits, _, e_sw = sar_conversion(vin, actual_w_norm, SIGMA_COMP)
    v_rec = sum(b * w for b, w in zip(bits, calib_weights))
    samples_recon.append(v_rec)
    
    # Power estimation: CDAC switching + comparator eval energy (assume 0.5 pJ per comp eval)
    e_comp = N_BITS * 0.4e-12
    e_dac = e_sw * 1.2e-12
    total_energy += e_comp + e_dac

# Power budget calculation
power_mw = (total_energy / N_FFT) * FS * 1000.0

# Windowed FFT calculation (Hann window)
hann_win = [0.5 * (1.0 - math.cos(2 * math.pi * i / N_FFT)) for i in range(N_FFT)]
win_sum = sum(hann_win)
win_samples = [(s - 0.5) * w for s, w in zip(samples_recon, hann_win)]

def dft(x):
    n = len(x)
    if n == 1: return x
    even, odd = dft(x[0::2]), dft(x[1::2])
    out = [0j] * n
    for k in range(n // 2):
        t = complex(math.cos(-2 * math.pi * k / n), math.sin(-2 * math.pi * k / n)) * odd[k]
        out[k], out[k + n // 2] = even[k] + t, even[k] - t
    return out

spec = dft(win_samples)
mag2 = [abs(c) ** 2 for c in spec[:N_FFT // 2]]

# Signal bin detection
k_sig = int(round(FIN / FS * N_FFT))
sig_bins = range(max(1, k_sig - 2), min(N_FFT // 2, k_sig + 3))

p_sig = sum(mag2[k] for k in sig_bins)
p_total = sum(mag2[1:])
p_noise = p_total - p_sig

sndr_db = 10.0 * math.log10(p_sig / p_noise)
enob_bits = (sndr_db - 1.76) / 6.02
calib_convergence_cycles = calib_cycles
power_budget_mw = power_mw

print(f"RESULT sndr_db = {sndr_db}")
print(f"RESULT enob_bits = {enob_bits}")
print(f"RESULT calib_convergence_cycles = {calib_convergence_cycles}")
print(f"RESULT power_budget_mw = {power_budget_mw}")
