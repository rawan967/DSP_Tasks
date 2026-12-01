"""Task 5 - Correlation and Time Delay Analysis.

A signal = (indices, samples): two python lists (indices are ints, samples are floats).
All functions return NEW lists (the input is never modified).
"""
import math


def ReadSignalFile(file_path):
    """Read a signal file: 3 header lines (SignalType, IsPeriodic, N) then 'index value' lines."""
    indices, samples = [], []
    with open(file_path, "r") as f:
        lines = f.read().splitlines()
    if len(lines) < 3:
        raise ValueError("Invalid signal file: expected at least 3 header lines.")
    is_periodic = int(lines[1].strip())
    for line in lines[3:]:
        parts = line.replace(",", " ").split()
        if len(parts) >= 2:
            indices.append(int(float(parts[0])))
            samples.append(float(parts[1]))
    return indices, samples, is_periodic


def WriteSignalFile(file_path, indices, samples, is_periodic=1):
    """Save a signal in the standard 3-header-line format."""
    with open(file_path, "w") as f:
        f.write("0\n%d\n%d\n" % (int(is_periodic), len(indices)))
        for i, v in zip(indices, samples):
            f.write("%d %.8f\n" % (i, v))


def NormalizedCrossCorrelation(samples1, samples2):
    """Compute normalized cross-correlation of two signals.

    - If len(samples1) == len(samples2) == N:
      computes N-point circular normalized cross-correlation.
    - If len(samples1) != len(samples2):
      zero-pads both signals to N = len(samples1) + len(samples2) - 1
      and computes N-point circular normalized cross-correlation.

    Returns (indices, corr_values) where indices = [0, 1, ..., N - 1].
    """
    n1 = len(samples1)
    n2 = len(samples2)
    if n1 == 0 or n2 == 0:
        raise ValueError("Input signals must not be empty.")

    n = n1 if n1 == n2 else n1 + n2 - 1
    x1 = list(samples1) + [0.0] * (n - n1)
    x2 = list(samples2) + [0.0] * (n - n2)

    energy1 = sum(v * v for v in x1)
    energy2 = sum(v * v for v in x2)
    denom = math.sqrt(energy1 * energy2)
    if denom == 0.0:
        raise ValueError("Cannot compute normalized correlation for an all-zero signal.")

    corr = []
    for j in range(n):
        acc = 0.0
        for i in range(n):
            acc += x1[i] * x2[(i + j) % n]
        corr.append(acc / denom)

    return list(range(n)), corr


def NormalizedAutoCorrelation(samples):
    """Compute normalized autocorrelation of a single signal."""
    return NormalizedCrossCorrelation(samples, samples)


def TimeDelayAnalysis(samples1, samples2, ts):
    """Estimate the time delay between two periodic signals given sampling period Ts.

    Finds the lag j that maximizes |r_12(j)| and computes delay = j * Ts.
    Returns (lag, delay, max_corr, corr_indices, corr_values).
    """
    ts = float(ts)
    if ts <= 0:
        raise ValueError("Sampling period Ts must be positive.")

    corr_idx, corr_vals = NormalizedCrossCorrelation(samples1, samples2)
    best_i = max(range(len(corr_vals)), key=lambda i: abs(corr_vals[i]))
    lag = corr_idx[best_i]
    delay = lag * ts
    return lag, delay, corr_vals[best_i], corr_idx, corr_vals
