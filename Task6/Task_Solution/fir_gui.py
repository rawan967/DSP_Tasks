import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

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


class FIRFilterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DSP Lab 9 - Time Domain: FIR Filtering")
        self.root.geometry("980x700")

        self.input_indices = None
        self.input_samples = None
        self.h_indices = None
        self.h_samples = None
        self.y_indices = None
        self.y_samples = None

        self._build_menu()
        self._build_ui()
        self._on_filter_type_change()

    def _build_menu(self):
        menubar = tk.Menu(self.root)
        time_menu = tk.Menu(menubar, tearoff=0)
        time_menu.add_command(label="FIR Filtering", command=self._reset_view)
        time_menu.add_separator()
        time_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="Time Domain", menu=time_menu)
        self.root.config(menu=menubar)

    def _reset_view(self):
        self.status_var.set("FIR Filtering ready. Enter specifications and click Compute / Filter.")

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left panel: inputs & controls
        left_frame = ttk.LabelFrame(main_frame, text="FIR Filter Specifications", padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        # Filter type
        ttk.Label(left_frame, text="Filter Type:").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.filter_type_var = tk.StringVar(value="Low pass")
        self.filter_combo = ttk.Combobox(
            left_frame,
            textvariable=self.filter_type_var,
            values=["Low pass", "High pass", "Band pass", "Band stop"],
            state="readonly",
            width=18,
        )
        self.filter_combo.grid(row=0, column=1, pady=4, padx=5)
        self.filter_combo.bind("<<ComboboxSelected>>", lambda e: self._on_filter_type_change())

        # Sampling Frequency
        ttk.Label(left_frame, text="Sampling Freq (fs):").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.fs_entry = ttk.Entry(left_frame, width=20)
        self.fs_entry.grid(row=1, column=1, pady=4, padx=5)

        # Stopband Attenuation
        ttk.Label(left_frame, text="Stop Attenuation (δs dB):").grid(row=2, column=0, sticky=tk.W, pady=4)
        self.atten_entry = ttk.Entry(left_frame, width=20)
        self.atten_entry.grid(row=2, column=1, pady=4, padx=5)

        # Transition Band
        ttk.Label(left_frame, text="Transition Band (Δf):").grid(row=3, column=0, sticky=tk.W, pady=4)
        self.tb_entry = ttk.Entry(left_frame, width=20)
        self.tb_entry.grid(row=3, column=1, pady=4, padx=5)

        # Cutoff fc (Low / High)
        ttk.Label(left_frame, text="Cutoff Freq (fc):").grid(row=4, column=0, sticky=tk.W, pady=4)
        self.fc_entry = ttk.Entry(left_frame, width=20)
        self.fc_entry.grid(row=4, column=1, pady=4, padx=5)

        # Cutoff f1, f2 (Band pass / Band stop)
        ttk.Label(left_frame, text="Cutoff Freq 1 (f1):").grid(row=5, column=0, sticky=tk.W, pady=4)
        self.f1_entry = ttk.Entry(left_frame, width=20)
        self.f1_entry.grid(row=5, column=1, pady=4, padx=5)

        ttk.Label(left_frame, text="Cutoff Freq 2 (f2):").grid(row=6, column=0, sticky=tk.W, pady=4)
        self.f2_entry = ttk.Entry(left_frame, width=20)
        self.f2_entry.grid(row=6, column=1, pady=4, padx=5)

        ttk.Separator(left_frame, orient=tk.HORIZONTAL).grid(row=7, column=0, columnspan=2, sticky="ew", pady=10)

        # Input signal selection
        ttk.Label(left_frame, text="Input Signal (optional):").grid(row=8, column=0, sticky=tk.W, pady=4)
        ttk.Button(left_frame, text="Load Signal File...", command=self._load_signal).grid(row=8, column=1, pady=4, sticky="ew", padx=5)

        self.signal_file_var = tk.StringVar(value="No signal loaded")
        ttk.Label(left_frame, textvariable=self.signal_file_var, wraplength=240, foreground="gray").grid(
            row=9, column=0, columnspan=2, sticky=tk.W, pady=(0, 8)
        )

        # Action buttons
        ttk.Button(left_frame, text="Compute Coefficients & Filter", command=self._run_fir).grid(
            row=10, column=0, columnspan=2, sticky="ew", pady=4
        )
        ttk.Button(left_frame, text="Save Coefficients (.txt)", command=self._save_coefficients).grid(
            row=11, column=0, columnspan=2, sticky="ew", pady=4
        )
        ttk.Button(left_frame, text="Save Filtered Signal (.txt)", command=self._save_filtered).grid(
            row=12, column=0, columnspan=2, sticky="ew", pady=4
        )
        ttk.Button(left_frame, text="Compare Output with Expected File", command=self._compare_with_file).grid(
            row=13, column=0, columnspan=2, sticky="ew", pady=4
        )

        # Result summary box
        ttk.Separator(left_frame, orient=tk.HORIZONTAL).grid(row=14, column=0, columnspan=2, sticky="ew", pady=10)
        self.info_var = tk.StringVar(value="Window: -\nN: -")
        ttk.Label(left_frame, textvariable=self.info_var, justify=tk.LEFT).grid(
            row=15, column=0, columnspan=2, sticky=tk.W
        )

        # Right panel: plots
        right_frame = ttk.LabelFrame(main_frame, text="Signal & Filter Plots", padding=5)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.fig = Figure(figsize=(6, 6), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Status bar
        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=4).pack(
            side=tk.BOTTOM, fill=tk.X
        )

    def _on_filter_type_change(self):
        ft = self.filter_type_var.get()
        if ft in ("Low pass", "High pass"):
            self.fc_entry.config(state="normal")
            self.f1_entry.config(state="disabled")
            self.f2_entry.config(state="disabled")
        else:
            self.fc_entry.config(state="disabled")
            self.f1_entry.config(state="normal")
            self.f2_entry.config(state="normal")

    def _load_signal(self):
        path = filedialog.askopenfilename(
            title="Select Input Signal File",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
        )
        if not path:
            return
        try:
            self.input_indices, self.input_samples = read_signal(path)
            self.signal_file_var.set(f"{os.path.basename(path)} ({len(self.input_samples)} samples)")
            self.status_var.set(f"Loaded input signal: {path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read signal file:\n{e}")

    def _run_fir(self):
        try:
            ft = self.filter_type_var.get()
            fs = float(self.fs_entry.get())
            atten = float(self.atten_entry.get())
            tb = float(self.tb_entry.get())

            fc = f1 = f2 = None
            if ft in ("Low pass", "High pass"):
                fc = float(self.fc_entry.get())
            else:
                f1 = float(self.f1_entry.get())
                f2 = float(self.f2_entry.get())

            self.h_indices, self.h_samples, info = design_fir_filter(
                filter_type=ft,
                fs=fs,
                stop_attenuation=atten,
                transition_band=tb,
                fc=fc,
                f1=f1,
                f2=f2,
            )

            info_text = f"Window: {info['window']}\nN (odd): {info['N']}"
            if info["fc_norm"] is not None:
                info_text += f"\nNormalized fc': {info['fc_norm']:.6f}"
            else:
                info_text += f"\nNormalized f1': {info['f1_norm']:.6f}\nNormalized f2': {info['f2_norm']:.6f}"
            self.info_var.set(info_text)

            if self.input_samples is not None:
                self.y_indices, self.y_samples = convolve_signals(
                    self.input_indices, self.input_samples, self.h_indices, self.h_samples
                )
            else:
                self.y_indices, self.y_samples = None, None

            self._update_plots()
            self.status_var.set("FIR filter computed successfully.")
        except Exception as e:
            messagebox.showerror("Input Error", f"Invalid specifications:\n{e}")

    def _update_plots(self):
        self.fig.clear()
        if self.y_samples is not None:
            ax1 = self.fig.add_subplot(3, 1, 1)
            ax1.plot(self.h_indices, self.h_samples, marker="o", markersize=3)
            ax1.set_title("FIR Filter Coefficients h(n)")
            ax1.grid(True)

            ax2 = self.fig.add_subplot(3, 1, 2)
            ax2.plot(self.input_indices, self.input_samples)
            ax2.set_title("Input Signal x(n)")
            ax2.grid(True)

            ax3 = self.fig.add_subplot(3, 1, 3)
            ax3.plot(self.y_indices, self.y_samples)
            ax3.set_title("Filtered Output Signal y(n) = x(n) * h(n)")
            ax3.grid(True)
        else:
            ax = self.fig.add_subplot(1, 1, 1)
            ax.plot(self.h_indices, self.h_samples, marker="o", markersize=4)
            ax.set_title("FIR Filter Coefficients h(n)")
            ax.set_xlabel("n")
            ax.set_ylabel("h(n)")
            ax.grid(True)

        self.fig.tight_layout()
        self.canvas.draw()

    def _save_coefficients(self):
        if self.h_samples is None:
            messagebox.showwarning("Warning", "Please compute the filter coefficients first.")
            return
        path = filedialog.asksaveasfilename(
            title="Save FIR Coefficients",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt")],
        )
        if path:
            save_signal(path, self.h_indices, self.h_samples)
            self.status_var.set(f"Saved coefficients to {path}")

    def _save_filtered(self):
        if self.y_samples is None:
            messagebox.showwarning("Warning", "No filtered signal available. Load an input signal and compute first.")
            return
        path = filedialog.asksaveasfilename(
            title="Save Filtered Signal",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt")],
        )
        if path:
            save_signal(path, self.y_indices, self.y_samples)
            self.status_var.set(f"Saved filtered signal to {path}")

    def _compare_with_file(self):
        if self.h_samples is None:
            messagebox.showwarning("Warning", "Compute the filter first.")
            return
        path = filedialog.askopenfilename(
            title="Select Expected Output File",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
        )
        if not path:
            return
        # Compare filtered signal if available, otherwise coefficients
        if self.y_samples is not None:
            Compare_Signals(path, self.y_indices, self.y_samples)
            self.status_var.set(f"Compared filtered signal with {os.path.basename(path)} (see console).")
        else:
            Compare_Signals(path, self.h_indices, self.h_samples)
            self.status_var.set(f"Compared coefficients with {os.path.basename(path)} (see console).")


if __name__ == "__main__":
    root = tk.Tk()
    app = FIRFilterApp(root)
    root.mainloop()
