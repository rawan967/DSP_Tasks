"""Task 5 - DSP Framework GUI for Correlation & Time Delay Analysis."""
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

import dsp_correlation as ops
import run_task5_tests

# ---- colour palette: white / black / navy / gray (matches Task 4) ----
WHITE = "#FFFFFF"
BLACK = "#111111"
NAVY = "#14284B"
NAVY_HOVER = "#1F3A6E"
GRAY = "#6B7280"
GRAY_LIGHT = "#E5E7EB"
GRAY_BG = "#F4F5F7"


class CorrelationApp:
    """Main application window for Task 5: Correlation & Time Delay Analysis."""

    def __init__(self, root):
        self.root = root
        self.root.title("DSP Framework — Task 5: Correlation & Time Delay")
        self.root.geometry("1220x780")
        self.root.configure(bg=WHITE)

        self.sig1 = ([0, 1, 2, 3, 4], [2.0, 1.0, 0.0, 0.0, 3.0])
        self.sig2 = ([0, 1, 2, 3, 4], [3.0, 2.0, 1.0, 1.0, 5.0])
        self.result = None  # (indices, samples)

        self._setup_styles()
        self._build_menu()
        self._build_layout()
        self._refresh_signal_plots()

    # ------------------------------------------------------------ styles
    def _setup_styles(self):
        st = ttk.Style(self.root)
        st.theme_use("clam")
        st.configure(".", background=WHITE, foreground=BLACK, font=("Segoe UI", 10))
        st.configure("TFrame", background=WHITE)
        st.configure("TLabel", background=WHITE, foreground=BLACK)
        st.configure("TLabelframe", background=WHITE, bordercolor=GRAY_LIGHT, relief="solid")
        st.configure("TLabelframe.Label", background=WHITE, foreground=NAVY,
                     font=("Segoe UI", 10, "bold"))
        st.configure("TEntry", fieldbackground=WHITE, foreground=BLACK,
                     bordercolor=GRAY, lightcolor=WHITE, darkcolor=WHITE, padding=4)
        st.configure("Accent.TButton", background=NAVY, foreground=WHITE, bordercolor=NAVY,
                     focusthickness=0, padding=(10, 6), font=("Segoe UI", 10, "bold"))
        st.map("Accent.TButton", background=[("active", NAVY_HOVER), ("pressed", BLACK)])
        st.configure("Op.TButton", background=WHITE, foreground=NAVY, bordercolor=GRAY,
                     focusthickness=0, padding=(10, 5), anchor="w")
        st.map("Op.TButton", background=[("active", NAVY), ("pressed", BLACK)],
               foreground=[("active", WHITE)], bordercolor=[("active", NAVY)])

    def _menu(self, parent):
        return tk.Menu(parent, tearoff=0, bg=WHITE, fg=BLACK, activebackground=NAVY,
                       activeforeground=WHITE, bd=0, relief="flat")

    # ------------------------------------------------------------ menus
    def _build_menu(self):
        bar = tk.Menu(self.root)
        self.root.config(menu=bar)

        file_m = self._menu(bar)
        file_m.add_command(label="Load Signal 1...", command=lambda: self.load_file(1))
        file_m.add_command(label="Load Signal 2...", command=lambda: self.load_file(2))
        file_m.add_command(label="Save Result to File...", command=self.save_result)
        file_m.add_separator()
        file_m.add_command(label="Exit", command=self.root.destroy)
        bar.add_cascade(label="File", menu=file_m)

        corr_m = self._menu(bar)
        corr_m.add_command(label="Normalized Autocorrelation (Signal 1)",
                           command=self.do_autocorrelation)
        corr_m.add_command(label="Normalized Cross-Correlation (Signal 1 & 2)",
                           command=self.do_crosscorrelation)
        corr_m.add_command(label="Time Delay Analysis", command=self.do_time_delay)
        corr_m.add_separator()
        corr_m.add_command(label="Run Task 5 Test Suite", command=self.do_run_tests)
        bar.add_cascade(label="Correlation", menu=corr_m)

    # ----------------------------------------------------------- layout
    def _build_layout(self):
        header = tk.Frame(self.root, bg=NAVY)
        header.pack(side="top", fill="x")
        tk.Label(header, text="DSP Framework", bg=NAVY, fg=WHITE,
                 font=("Segoe UI", 15, "bold")).pack(side="left", padx=14, pady=8)
        tk.Label(header, text="Task 5 — Correlation & Time Delay Analysis", bg=NAVY, fg="#B8C0D0",
                 font=("Segoe UI", 10)).pack(side="left", pady=8)
        tk.Frame(self.root, bg=GRAY_LIGHT, height=2).pack(side="top", fill="x")

        left = ttk.Frame(self.root, padding=8)
        left.pack(side="left", fill="y")

        # ---- Signal 1 ----
        box1 = ttk.LabelFrame(left, text="1) Signal 1  x1(n)", padding=8)
        box1.pack(fill="x")
        row1 = ttk.Frame(box1)
        row1.pack(fill="x", pady=(0, 4))
        self.s1_var = tk.StringVar(value="2, 1, 0, 0, 3")
        ttk.Entry(row1, textvariable=self.s1_var, width=24).pack(side="left", fill="x", expand=True)
        ttk.Button(row1, text="Set", style="Accent.TButton",
                   command=lambda: self.load_manual(1)).pack(side="left", padx=(4, 0))
        ttk.Button(row1, text="File...", style="Op.TButton",
                   command=lambda: self.load_file(1)).pack(side="left", padx=(4, 0))
        self.info1_var = tk.StringVar(value="N = 5 samples, n from 0 to 4")
        ttk.Label(box1, textvariable=self.info1_var, foreground=NAVY).pack(anchor="w")

        # ---- Signal 2 ----
        box2 = ttk.LabelFrame(left, text="2) Signal 2  x2(n)", padding=8)
        box2.pack(fill="x", pady=6)
        row2 = ttk.Frame(box2)
        row2.pack(fill="x", pady=(0, 4))
        self.s2_var = tk.StringVar(value="3, 2, 1, 1, 5")
        ttk.Entry(row2, textvariable=self.s2_var, width=24).pack(side="left", fill="x", expand=True)
        ttk.Button(row2, text="Set", style="Accent.TButton",
                   command=lambda: self.load_manual(2)).pack(side="left", padx=(4, 0))
        ttk.Button(row2, text="File...", style="Op.TButton",
                   command=lambda: self.load_file(2)).pack(side="left", padx=(4, 0))
        self.info2_var = tk.StringVar(value="N = 5 samples, n from 0 to 4")
        ttk.Label(box2, textvariable=self.info2_var, foreground=NAVY).pack(anchor="w")

        # ---- Operations ----
        ops_box = ttk.LabelFrame(left, text="3) Correlation & Time Analysis", padding=8)
        ops_box.pack(fill="x", pady=4)
        ttk.Button(ops_box, text="Normalized Autocorrelation (Signal 1)",
                   style="Op.TButton", command=self.do_autocorrelation).pack(fill="x", pady=2)
        ttk.Button(ops_box, text="Normalized Cross-Correlation (Sig 1 & 2)",
                   style="Op.TButton", command=self.do_crosscorrelation).pack(fill="x", pady=2)

        ts_row = ttk.Frame(ops_box)
        ts_row.pack(fill="x", pady=(6, 2))
        ttk.Label(ts_row, text="Sampling Period Ts (s):").pack(side="left")
        self.ts_var = tk.StringVar(value="0.01")
        ttk.Entry(ts_row, textvariable=self.ts_var, width=10).pack(side="left", padx=6)
        ttk.Button(ops_box, text="Time Delay Analysis",
                   style="Accent.TButton", command=self.do_time_delay).pack(fill="x", pady=2)
        ttk.Button(ops_box, text="Run All Task 5 Tests",
                   style="Op.TButton", command=self.do_run_tests).pack(fill="x", pady=(6, 0))

        # ---- Result ----
        res = ttk.LabelFrame(left, text="4) Result", padding=8)
        res.pack(fill="both", expand=True, pady=(4, 0))
        self.res_title = tk.StringVar(value="(no operation yet)")
        ttk.Label(res, textvariable=self.res_title, font=("Segoe UI", 10, "bold"),
                  foreground=NAVY, wraplength=320).pack(anchor="w")
        self.res_text = tk.Text(res, width=38, height=10, state="disabled", bg=GRAY_BG, fg=BLACK,
                                relief="flat", bd=0, highlightthickness=1,
                                highlightbackground=GRAY_LIGHT, font=("Consolas", 9))
        self.res_text.pack(fill="both", expand=True, pady=4)
        ttk.Button(res, text="Save result to file...", style="Accent.TButton",
                   command=self.save_result).pack(fill="x")

        # ---- Plots ----
        right = ttk.Frame(self.root)
        right.pack(side="right", fill="both", expand=True)
        self.fig = Figure(figsize=(7, 6.5), dpi=100, facecolor=WHITE)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        NavigationToolbar2Tk(self.canvas, right).update()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    # ------------------------------------------------------ signal input
    def load_manual(self, which):
        var = self.s1_var if which == 1 else self.s2_var
        try:
            samples = [float(v) for v in var.get().replace(",", " ").split()]
            if not samples:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid input", "Samples must be space or comma-separated numbers.")
            return
        indices = list(range(len(samples)))
        self._update_signal(which, indices, samples)

    def load_file(self, which):
        initial_dir = os.path.dirname(os.path.abspath(__file__))
        path = filedialog.askopenfilename(
            title=f"Select Signal {which} File",
            initialdir=initial_dir,
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            indices, samples, _ = ops.ReadSignalFile(path)
        except Exception as exc:
            messagebox.showerror("File Error", str(exc))
            return
        var = self.s1_var if which == 1 else self.s2_var
        var.set(", ".join(f"{v:g}" for v in samples))
        self._update_signal(which, indices, samples)

    def _update_signal(self, which, indices, samples):
        if which == 1:
            self.sig1 = (list(indices), list(samples))
            self.info1_var.set(f"N = {len(samples)} samples, n from {indices[0]} to {indices[-1]}")
        else:
            self.sig2 = (list(indices), list(samples))
            self.info2_var.set(f"N = {len(samples)} samples, n from {indices[0]} to {indices[-1]}")
        self.result = None
        self.res_title.set("(inputs updated)")
        self._show_text("")
        self._refresh_signal_plots()

    # -------------------------------------------------------- operations
    def do_autocorrelation(self):
        try:
            idx, corr = ops.NormalizedAutoCorrelation(self.sig1[1])
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            return
        self.result = (idx, corr)
        self.res_title.set("Normalized Autocorrelation (Signal 1)")
        lines = [f"j={i:<4d}  r11={v:.8f}" for i, v in zip(idx, corr)]
        self._show_text("\n".join(lines))
        self._plot_all(corr_idx=idx, corr_vals=corr, corr_title="Normalized Autocorrelation r11(j)")

    def do_crosscorrelation(self):
        try:
            idx, corr = ops.NormalizedCrossCorrelation(self.sig1[1], self.sig2[1])
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            return
        self.result = (idx, corr)
        self.res_title.set("Normalized Cross-Correlation (Sig 1 & 2)")
        lines = [f"j={i:<4d}  r12={v:.8f}" for i, v in zip(idx, corr)]
        self._show_text("\n".join(lines))
        self._plot_all(corr_idx=idx, corr_vals=corr, corr_title="Normalized Cross-Correlation r12(j)")

    def do_time_delay(self):
        try:
            ts = float(self.ts_var.get())
            lag, delay, max_c, idx, corr = ops.TimeDelayAnalysis(self.sig1[1], self.sig2[1], ts)
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            return
        self.result = (idx, corr)
        self.res_title.set(f"Time Delay: {delay:.6g} s (lag = {lag})")
        header = (
            f"Peak Lag      : {lag} samples\n"
            f"Sampling Ts   : {ts} s\n"
            f"Time Delay    : {delay:.6g} s\n"
            f"Max |r12|     : {max_c:.8f}\n"
            + "-" * 32 + "\n"
        )
        lines = [f"j={i:<4d}  r12={v:.8f}" for i, v in zip(idx, corr)]
        self._show_text(header + "\n".join(lines))
        self._plot_all(
            corr_idx=idx,
            corr_vals=corr,
            corr_title=f"Time Delay Analysis (Peak lag={lag}, Delay={delay:.6g} s)",
            peak_lag=lag,
        )

    def do_run_tests(self):
        output = run_task5_tests.run_all_tests()
        self.res_title.set("Task 5 Test Suite Results")
        self._show_text(output)

    def save_result(self):
        if not self.result:
            messagebox.showinfo("Nothing to save", "Run an operation first.")
            return
        path = filedialog.asksaveasfilename(
            title="Save Correlation Result",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        ops.WriteSignalFile(path, self.result[0], self.result[1])
        messagebox.showinfo("Saved", f"Saved to {os.path.basename(path)}")

    # --------------------------------------------------------- helpers
    def _show_text(self, content):
        self.res_text.config(state="normal")
        self.res_text.delete("1.0", "end")
        self.res_text.insert("1.0", content)
        self.res_text.config(state="disabled")

    def _refresh_signal_plots(self):
        self._plot_all(corr_idx=None, corr_vals=None, corr_title="Correlation Output (run an operation)")

    def _style_ax(self, ax, title, xlabel="n"):
        ax.set_facecolor(WHITE)
        ax.set_title(title, fontsize=10, fontweight="bold", color=NAVY)
        ax.set_xlabel(xlabel, fontsize=8, color=GRAY)
        ax.grid(True, linestyle="--", alpha=0.35, color=GRAY)
        ax.tick_params(labelsize=8, colors=BLACK)

    def _plot_stem(self, ax, idx, vals, color):
        markerline, stemlines, baseline = ax.stem(idx, vals)
        markerline.set_color(color)
        markerline.set_markersize(5)
        stemlines.set_color(color)
        stemlines.set_linewidth(1.5)
        baseline.set_color(GRAY_LIGHT)

    def _plot_all(self, corr_idx, corr_vals, corr_title, peak_lag=None):
        self.fig.clear()
        ax1 = self.fig.add_subplot(3, 1, 1)
        ax2 = self.fig.add_subplot(3, 1, 2)
        ax3 = self.fig.add_subplot(3, 1, 3)

        self._plot_stem(ax1, self.sig1[0], self.sig1[1], NAVY)
        self._style_ax(ax1, "Signal 1  x1(n)")

        self._plot_stem(ax2, self.sig2[0], self.sig2[1], GRAY)
        self._style_ax(ax2, "Signal 2  x2(n)")

        if corr_idx is not None and corr_vals is not None:
            self._plot_stem(ax3, corr_idx, corr_vals, NAVY)
            if peak_lag is not None:
                peak_val = corr_vals[corr_idx.index(peak_lag)]
                ax3.plot([peak_lag], [peak_val], "o", color="#DC2626", markersize=8,
                         label=f"Peak (lag={peak_lag})")
                ax3.legend(fontsize=8, loc="upper right")
        else:
            ax3.text(0.5, 0.5, "Choose an operation on the left", ha="center", va="center",
                     transform=ax3.transAxes, color=GRAY, fontsize=9)
        self._style_ax(ax3, corr_title, xlabel="lag j")

        self.fig.tight_layout(pad=1.4)
        self.canvas.draw()


def main():
    root = tk.Tk()
    CorrelationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
