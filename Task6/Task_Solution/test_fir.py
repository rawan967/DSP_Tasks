import math
import os
import sys
import tempfile

from fir_filter import (
    design_fir_filter,
    convolve_signals,
    read_signal,
    save_signal,
)

# Import CompareSignal from Lab 9/Files
LAB_FILES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Files"))
if LAB_FILES_DIR not in sys.path:
    sys.path.insert(0, LAB_FILES_DIR)
from CompareSignal import Compare_Signals


def assert_close(actual, expected, tol=1e-4, msg=""):
    if abs(actual - expected) > tol:
        raise AssertionError(f"{msg}: expected {expected}, got {actual} (diff={abs(actual - expected)})")


def assert_symmetric_and_odd(indices, coeffs):
    N = len(coeffs)
    assert N % 2 == 1, f"N must be odd, got {N}"
    half = (N - 1) // 2
    assert indices == list(range(-half, half + 1)), "Indices must be -half..+half"
    for i in range(half):
        assert_close(coeffs[i], coeffs[N - 1 - i], tol=1e-12, msg=f"Symmetry check at index {indices[i]}")


def test_pdf_example_1_lowpass():
    """FIR.pdf Example 1: Lowpass, fc=1.5 kHz, df=0.5 kHz, ds=50 dB (>50), fs=8 kHz."""
    print("=== Test 1: FIR.pdf Example 1 (Lowpass, Hamming) ===")
    idx, h, info = design_fir_filter(
        filter_type="Low pass",
        fs=8000,
        stop_attenuation=50,
        transition_band=500,
        fc=1500,
    )
    assert info["window"] == "Hamming", f"Expected Hamming, got {info['window']}"
    assert info["N"] == 53, f"Expected N=53, got {info['N']}"
    assert_close(info["fc_norm"], 0.21875, tol=1e-9, msg="fc_norm")
    assert_symmetric_and_odd(idx, h)

    mid = idx.index(0)
    assert_close(h[mid], 0.4375, tol=1e-5, msg="h(0)")
    assert_close(h[mid + 1], 0.31118, tol=1e-4, msg="h(1)")
    assert_close(h[mid - 1], 0.31118, tol=1e-4, msg="h(-1)")
    print(f"PASSED (Window={info['window']}, N={info['N']}, h(0)={h[mid]:.5f}, h(1)={h[mid+1]:.5f})\n")


def test_pdf_example_2_bandpass():
    """FIR.pdf Example 2: Bandpass, f1=150 Hz, f2=250 Hz, df=50 Hz, ds=60 dB, fs=1000 Hz."""
    print("=== Test 2: FIR.pdf Example 2 (Bandpass, Blackman) ===")
    idx, h, info = design_fir_filter(
        filter_type="Band pass",
        fs=1000,
        stop_attenuation=60,
        transition_band=50,
        f1=150,
        f2=250,
    )
    assert info["window"] == "Blackman", f"Expected Blackman, got {info['window']}"
    assert info["N"] == 111, f"Expected N=111 (odd Type I), got {info['N']}"
    assert_close(info["f1_norm"], 0.125, tol=1e-9, msg="f1_norm")
    assert_close(info["f2_norm"], 0.275, tol=1e-9, msg="f2_norm")
    assert_symmetric_and_odd(idx, h)

    mid = idx.index(0)
    assert_close(h[mid], 2 * (0.275 - 0.125), tol=1e-9, msg="h(0)")
    print(f"PASSED (Window={info['window']}, N={info['N']}, h(0)={h[mid]:.5f})\n")


def test_highpass_rectangular():
    """Highpass with Rectangular window (ds <= 21 dB)."""
    print("=== Test 3: Highpass (Rectangular) ===")
    idx, h, info = design_fir_filter(
        filter_type="High pass",
        fs=8000,
        stop_attenuation=20,
        transition_band=500,
        fc=1500,
    )
    assert info["window"] == "Rectangular"
    # 0.9 / (500/8000) = 14.4 -> ceil = 15 (odd)
    assert info["N"] == 15, f"Expected N=15, got {info['N']}"
    fc_norm = (1500 - 250) / 8000  # 0.15625
    assert_close(info["fc_norm"], fc_norm, tol=1e-9, msg="fc_norm")
    assert_symmetric_and_odd(idx, h)
    mid = idx.index(0)
    assert_close(h[mid], 1 - 2 * fc_norm, tol=1e-9, msg="h(0)")
    print(f"PASSED (Window={info['window']}, N={info['N']}, h(0)={h[mid]:.5f})\n")


def test_bandstop_hanning():
    """Bandstop with Hanning window (21 < ds <= 44 dB)."""
    print("=== Test 4: Bandstop (Hanning) ===")
    idx, h, info = design_fir_filter(
        filter_type="Band stop",
        fs=1000,
        stop_attenuation=40,
        transition_band=50,
        f1=150,
        f2=250,
    )
    assert info["window"] == "Hanning"
    # 3.1 / (50/1000) = 62.0 -> even -> 63 (odd)
    assert info["N"] == 63, f"Expected N=63, got {info['N']}"
    f1_norm = (150 + 25) / 1000  # 0.175
    f2_norm = (250 - 25) / 1000  # 0.225
    assert_close(info["f1_norm"], f1_norm, tol=1e-9, msg="f1_norm")
    assert_close(info["f2_norm"], f2_norm, tol=1e-9, msg="f2_norm")
    assert_symmetric_and_odd(idx, h)
    mid = idx.index(0)
    assert_close(h[mid], 1 - 2 * (f2_norm - f1_norm), tol=1e-9, msg="h(0)")
    print(f"PASSED (Window={info['window']}, N={info['N']}, h(0)={h[mid]:.5f})\n")


def test_convolution_and_compare_signal():
    """Verify convolution and CompareSignal.py integration."""
    print("=== Test 5: Convolution & CompareSignal.py Compatibility ===")
    idx, h, _ = design_fir_filter(
        filter_type="Low pass",
        fs=8000,
        stop_attenuation=50,
        transition_band=500,
        fc=1500,
    )

    # Convolving impulse delta(n) at n=0 with h(n) must reproduce h(n)
    y_idx, y_val = convolve_signals([0], [1.0], idx, h)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        save_signal(tmp_path, idx, h)
        # Verify using the lab's Compare_Signals function
        Compare_Signals(tmp_path, y_idx, y_val)

        # Verify read_signal reads back the same values
        r_idx, r_val = read_signal(tmp_path)
        assert r_idx == idx
        for a, b in zip(r_val, h):
            assert_close(a, b, tol=1e-9, msg="read_signal round-trip")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    # Known discrete convolution check: [1, 2, 3] (idx 0..2) * [1, 1] (idx -1..0)
    c_idx, c_val = convolve_signals([0, 1, 2], [1.0, 2.0, 3.0], [-1, 0], [1.0, 1.0])
    assert c_idx == [-1, 0, 1, 2], f"Unexpected indices: {c_idx}"
    assert c_val == [1.0, 3.0, 5.0, 3.0], f"Unexpected values: {c_val}"
    print("PASSED\n")


def run_lab_testcase(filter_type, fs, stop_attenuation, transition_band,
                     expected_coeff_file=None, fc=None, f1=None, f2=None,
                     input_signal_file=None, expected_filtered_file=None):
    """Helper to run any external lab test case file directly with Compare_Signals."""
    h_idx, h_val, info = design_fir_filter(
        filter_type=filter_type,
        fs=fs,
        stop_attenuation=stop_attenuation,
        transition_band=transition_band,
        fc=fc,
        f1=f1,
        f2=f2,
    )
    print(f"Designed {filter_type}: Window={info['window']}, N={info['N']}")
    if expected_coeff_file:
        Compare_Signals(expected_coeff_file, h_idx, h_val)
    if input_signal_file and expected_filtered_file:
        x_idx, x_val = read_signal(input_signal_file)
        y_idx, y_val = convolve_signals(x_idx, x_val, h_idx, h_val)
        Compare_Signals(expected_filtered_file, y_idx, y_val)


if __name__ == "__main__":
    test_pdf_example_1_lowpass()
    test_pdf_example_2_bandpass()
    test_highpass_rectangular()
    test_bandstop_hanning()
    test_convolution_and_compare_signal()
    print("ALL BUILT-IN TESTS PASSED SUCCESSFULLY!")
