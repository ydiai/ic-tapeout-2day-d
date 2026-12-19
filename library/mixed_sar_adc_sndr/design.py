SEED = 1
# Behavioral 10-bit SAR ADC (binary-weighted cap DAC with random mismatch + comparator noise), coherent-sampling FFT test
import math, random

rng = random.Random(SEED)
N, BITS = 1024, 10
CYCLES = 127                       # coherent: CYCLES and N share no common factor
SIGMA_C = 0.002                    # relative capacitor mismatch (1-sigma of the unit cap)
SIGMA_COMP_LSB = 0.25              # comparator input-referred noise in LSB

weights = []
for b in range(BITS):              # MSB first; each weight = sum of 2^k unit caps with independent mismatch
    n_unit = 2 ** (BITS - 1 - b)
    weights.append(sum(1 + rng.gauss(0, SIGMA_C) for _ in range(n_unit)))
total = sum(weights) + 1.0         # + dummy unit cap
lsb = 1.0 / 2 ** BITS

def convert(vin):
    acc = 0.0
    code = 0
    for b in range(BITS):
        trial = acc + weights[b] / total
        noise = rng.gauss(0, SIGMA_COMP_LSB) * lsb
        if vin + noise >= trial:
            acc = trial
            code |= 1 << (BITS - 1 - b)
    return code

def fft(x):
    n = len(x)
    if n == 1:
        return x
    even, odd = fft(x[0::2]), fft(x[1::2])
    out = [0j] * n
    for k in range(n // 2):
        t = complex(math.cos(-2 * math.pi * k / n), math.sin(-2 * math.pi * k / n)) * odd[k]
        out[k], out[k + n // 2] = even[k] + t, even[k] - t
    return out

samples = []
for i in range(N):
    vin = 0.5 + 0.495 * math.sin(2 * math.pi * CYCLES * i / N)     # ~ -0.1 dBFS
    samples.append(convert(vin) / 2 ** BITS)
mean = sum(samples) / N
spec = fft([s - mean for s in samples])
power = [abs(spec[k]) ** 2 for k in range(1, N // 2)]               # bins 1..N/2-1
sig_idx = CYCLES - 1
p_sig = power[sig_idx]
p_noise = sum(power) - p_sig
sndr_db = 10 * math.log10(p_sig / p_noise)
enob_bits = (sndr_db - 1.76) / 6.02
spur = max(p for k, p in enumerate(power) if k != sig_idx)
sfdr_db = 10 * math.log10(p_sig / spur)
print(f"RESULT sndr_db = {sndr_db}")
print(f"RESULT enob_bits = {enob_bits}")
print(f"RESULT sfdr_db = {sfdr_db}")
