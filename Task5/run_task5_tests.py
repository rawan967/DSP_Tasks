"""Run all Task 5 test cases (Correlation same length, different length, Autocorrelation, Time Delay)."""
import io
import os
import sys
from contextlib import redirect_stdout

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

POINT1_DIR = os.path.join(BASE_DIR, "Point1 Correlation")
DIFFLEN_DIR = os.path.join(BASE_DIR, "Correlation (different  length)")

if POINT1_DIR not in sys.path:
    sys.path.insert(0, POINT1_DIR)

from CompareSignal import Compare_Signals
from dsp_correlation import (
    ReadSignalFile,
    NormalizedCrossCorrelation,
    NormalizedAutoCorrelation,
    TimeDelayAnalysis,
)


def run_all_tests():
    buf = io.StringIO()
    with redirect_stdout(buf):
        print("=== 1) Point1 Correlation (Same Length) ===")
        _, s1, _ = ReadSignalFile(os.path.join(POINT1_DIR, "Corr_input signal1.txt"))
        _, s2, _ = ReadSignalFile(os.path.join(POINT1_DIR, "Corr_input signal2.txt"))
        idx_out, corr_out = NormalizedCrossCorrelation(s1, s2)
        Compare_Signals(os.path.join(POINT1_DIR, "CorrOutput.txt"), idx_out, corr_out)

        print("\n=== 2) Correlation (Different Length) ===")
        _, d1, _ = ReadSignalFile(os.path.join(DIFFLEN_DIR, "Corr_input signal1.txt"))
        _, d2, _ = ReadSignalFile(os.path.join(DIFFLEN_DIR, "Corr_input signal2.txt"))
        idx_diff, corr_diff = NormalizedCrossCorrelation(d1, d2)
        Compare_Signals(os.path.join(DIFFLEN_DIR, "CorrOutput.txt"), idx_diff, corr_diff)

        print("\n=== 3) Normalized Autocorrelation ===")
        ac_idx, ac_vals = NormalizedAutoCorrelation(s1)
        assert ac_idx == list(range(len(s1))), "Autocorrelation indices mismatch"
        assert abs(ac_vals[0] - 1.0) < 1e-9, f"Expected r(0) == 1.0, got {ac_vals[0]}"
        print(f"Autocorrelation r(0) = {ac_vals[0]:.6f} (PASSED)")

        print("\n=== 4) Time Delay Analysis ===")
        # Shift s1 circularly by 2 samples -> x2(n) = x1((n - 2) mod N)
        # In r_12(j) = sum x1(n)*x2((n+j) mod N), peak occurs at j = 2
        shifted = s1[-2:] + s1[:-2]
        ts = 0.01  # 10 ms sampling period
        lag, delay, max_c, _, _ = TimeDelayAnalysis(s1, shifted, ts)
        assert lag == 2, f"Expected lag 2, got {lag}"
        assert abs(delay - 0.02) < 1e-9, f"Expected delay 0.02, got {delay}"
        assert abs(max_c - 1.0) < 1e-9, f"Expected max_corr 1.0, got {max_c}"
        print(f"Time Delay Analysis: lag = {lag}, delay = {delay:.4f} s, max_corr = {max_c:.6f} (PASSED)")

    return buf.getvalue()


if __name__ == "__main__":
    print(run_all_tests())
