import math


def read_signal(file_path):
    """Read a signal text file in the lab format (3 header lines, then 'index value')."""
    indices = []
    samples = []
    with open(file_path, 'r') as f:
        # Skip the 3 header lines (SignalType, IsPeriodic, N)
        f.readline()
        f.readline()
        f.readline()
        for line in f:
            parts = line.strip().split()
            if len(parts) == 2:
                indices.append(int(parts[0]))
                samples.append(float(parts[1]))
    return indices, samples


def save_signal(file_path, indices, samples):
    """Save indices and samples in the lab text file format (compatible with CompareSignal.py)."""
    with open(file_path, 'w') as f:
        f.write("0\n")
        f.write("0\n")
        f.write(f"{len(indices)}\n")
        for idx, val in zip(indices, samples):
            f.write(f"{idx} {val}\n")


def choose_window(stop_attenuation):
    """Select window name and transition width numerator from Table 3 (t2.png)."""
    if stop_attenuation <= 21:
        return "Rectangular", 0.9
    elif stop_attenuation <= 44:
        return "Hanning", 3.1
    elif stop_attenuation <= 53:
        return "Hamming", 3.3
    else:
        return "Blackman", 5.5


def compute_window_value(window_name, n, N):
    """Compute w(n) for |n| <= (N-1)/2 using Table 3 (t2.png)."""
    if window_name == "Rectangular":
        return 1.0
    elif window_name == "Hanning":
        return 0.5 + 0.5 * math.cos((2 * math.pi * n) / N)
    elif window_name == "Hamming":
        return 0.54 + 0.46 * math.cos((2 * math.pi * n) / N)
    elif window_name == "Blackman":
        return (
            0.42
            + 0.5 * math.cos((2 * math.pi * n) / (N - 1))
            + 0.08 * math.cos((4 * math.pi * n) / (N - 1))
        )
    else:
        raise ValueError(f"Unknown window: {window_name}")


def compute_hd(filter_type, n, fc=None, f1=None, f2=None):
    """Compute ideal impulse response h_D(n) using Table 2 (t1.png)."""
    ft = filter_type.strip().lower().replace(" ", "")

    if ft in ("lowpass", "low"):
        if n == 0:
            return 2 * fc
        wc = 2 * math.pi * fc
        return 2 * fc * (math.sin(n * wc) / (n * wc))

    elif ft in ("highpass", "high"):
        if n == 0:
            return 1 - 2 * fc
        wc = 2 * math.pi * fc
        return -2 * fc * (math.sin(n * wc) / (n * wc))

    elif ft in ("bandpass", "bp"):
        if n == 0:
            return 2 * (f2 - f1)
        w1 = 2 * math.pi * f1
        w2 = 2 * math.pi * f2
        return (
            2 * f2 * (math.sin(n * w2) / (n * w2))
            - 2 * f1 * (math.sin(n * w1) / (n * w1))
        )

    elif ft in ("bandstop", "bs"):
        if n == 0:
            return 1 - 2 * (f2 - f1)
        w1 = 2 * math.pi * f1
        w2 = 2 * math.pi * f2
        return (
            2 * f1 * (math.sin(n * w1) / (n * w1))
            - 2 * f2 * (math.sin(n * w2) / (n * w2))
        )

    else:
        raise ValueError(f"Unknown filter type: {filter_type}")


def design_fir_filter(filter_type, fs, stop_attenuation, transition_band, fc=None, f1=None, f2=None):
    """
    Design a Type I (odd N, symmetric) FIR filter using the Window Method.

    Returns:
        indices: list of integers from -(N-1)//2 to +(N-1)//2
        coefficients: list of float filter coefficients h(n)
        info: dict with chosen window name, N, and normalized adjusted frequencies
    """
    ft = filter_type.strip().lower().replace(" ", "")

    # 1. Choose window and compute odd N
    window_name, width_factor = choose_window(stop_attenuation)
    delta_f_norm = transition_band / fs
    N = math.ceil(width_factor / delta_f_norm)
    if N % 2 == 0:
        N += 1

    # 2. Adjust cutoff frequencies by half transition band and normalize by fs
    fc_norm = None
    f1_norm = None
    f2_norm = None

    if ft in ("lowpass", "low"):
        fc_norm = (fc + transition_band / 2.0) / fs
    elif ft in ("highpass", "high"):
        fc_norm = (fc - transition_band / 2.0) / fs
    elif ft in ("bandpass", "bp"):
        f1_norm = (f1 - transition_band / 2.0) / fs
        f2_norm = (f2 + transition_band / 2.0) / fs
    elif ft in ("bandstop", "bs"):
        f1_norm = (f1 + transition_band / 2.0) / fs
        f2_norm = (f2 - transition_band / 2.0) / fs
    else:
        raise ValueError(f"Unknown filter type: {filter_type}")

    # 3. Compute symmetric coefficients h(n) = h_D(n) * w(n) for n = 0 .. half_n
    half_n = (N - 1) // 2
    positive_h = []
    for n in range(0, half_n + 1):
        hd_val = compute_hd(ft, n, fc=fc_norm, f1=f1_norm, f2=f2_norm)
        w_val = compute_window_value(window_name, n, N)
        positive_h.append(hd_val * w_val)

    # Mirror for negative indices: h(-n) = h(n)
    indices = list(range(-half_n, half_n + 1))
    coefficients = positive_h[:0:-1] + positive_h

    info = {
        "window": window_name,
        "N": N,
        "fc_norm": fc_norm,
        "f1_norm": f1_norm,
        "f2_norm": f2_norm,
    }
    return indices, coefficients, info


def convolve_signals(x_indices, x_samples, h_indices, h_samples):
    """Perform direct discrete linear convolution of signal x with filter h."""
    len_x = len(x_samples)
    len_h = len(h_samples)
    len_y = len_x + len_h - 1

    start_index = x_indices[0] + h_indices[0]
    y_indices = [start_index + k for k in range(len_y)]
    y_samples = [0.0] * len_y

    for i in range(len_x):
        for j in range(len_h):
            y_samples[i + j] += x_samples[i] * h_samples[j]

    return y_indices, y_samples
