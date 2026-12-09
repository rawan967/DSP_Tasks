import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LAB_FILES_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "Files"))
if LAB_FILES_DIR not in sys.path:
    sys.path.insert(0, LAB_FILES_DIR)

from fir_filter import parse_filter_specs, design_fir_filter, read_signal, convolve_signals
from CompareSignal import Compare_Signals


def tc_path(*parts):
    return os.path.abspath(os.path.join(BASE_DIR, "..", "FIR test cases", *parts))


def run_test_case(name, spec_file, expected_file, input_signal_file=None):
    print(f"--- Running {name} ---")
    specs = parse_filter_specs(spec_file)
    h_idx, h_val, info = design_fir_filter(
        filter_type=specs["filter_type"],
        fs=specs["fs"],
        stop_attenuation=specs["stop_attenuation"],
        transition_band=specs["transition_band"],
        fc=specs["fc"],
        f1=specs["f1"],
        f2=specs["f2"],
    )
    print(f"Filter: {specs['filter_type']} | Window: {info['window']} | N = {info['N']}")

    if input_signal_file is None:
        Compare_Signals(expected_file, h_idx, h_val)
    else:
        x_idx, x_val = read_signal(input_signal_file)
        y_idx, y_val = convolve_signals(x_idx, x_val, h_idx, h_val)
        Compare_Signals(expected_file, y_idx, y_val)


if __name__ == "__main__":
    run_test_case(
        "Test 1 - LPF Coefficients",
        spec_file=tc_path("Testcase 1", "Filter Specifications.txt"),
        expected_file=tc_path("Testcase 1", "LPFCoefficients.txt"),
    )

    run_test_case(
        "Test 2 - LPF ECG Filtered",
        spec_file=tc_path("Testcase 2", "Filter Specifications.txt"),
        input_signal_file=tc_path("Testcase 2", "ecg400.txt"),
        expected_file=tc_path("Testcase 2", "ecg_low_pass_filtered.txt"),
    )

    run_test_case(
        "Test 3 - HPF Coefficients",
        spec_file=tc_path("Testcase 3", "Filter Specifications.txt"),
        expected_file=tc_path("Testcase 3", "HPFCoefficients.txt"),
    )

    run_test_case(
        "Test 4 - HPF ECG Filtered",
        spec_file=tc_path("Testcase 4", "Filter Specifications.txt"),
        input_signal_file=tc_path("Testcase 4", "ecg400.txt"),
        expected_file=tc_path("Testcase 4", "ecg_high_pass_filtered.txt"),
    )

    run_test_case(
        "Test 5 - BPF Coefficients",
        spec_file=tc_path("Testcase 5", "Filter Specifications.txt"),
        expected_file=tc_path("Testcase 5", "BPFCoefficients.txt"),
    )

    run_test_case(
        "Test 6 - BPF ECG Filtered",
        spec_file=tc_path("Testcase 6", "Filter Specifications.txt"),
        expected_file=tc_path("Testcase 6", "ecg_band_pass_filtered.txt"),
        input_signal_file=tc_path("Testcase 6", "ecg400.txt"),
    )

    run_test_case(
        "Test 7 - BSF Coefficients",
        spec_file=tc_path("Testcase 7", "Filter Specifications.txt"),
        expected_file=tc_path("Testcase 7", "BSFCoefficients.txt"),
    )

    run_test_case(
        "Test 8 - BSF ECG Filtered",
        spec_file=tc_path("Testcase 8", "Filter Specifications.txt"),
        expected_file=tc_path("Testcase 8", "ecg_band_stop_filtered.txt"),
        input_signal_file=tc_path("Testcase 8", "ecg400.txt"),
    )