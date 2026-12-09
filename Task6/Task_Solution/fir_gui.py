"""DSP Framework GUI - Merged Time Domain Operations (Task 4) + FIR Filtering (Task 7)."""
import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DSP_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
for folder, _, files in os.walk(DSP_ROOT):
    if "dsp_operations.py" in files and folder not in sys.path:
        sys.path.insert(0, folder)
        break

import dsp_operations as ops
import fir_filter as fir

# Import CompareSignal from current folder or ../Files
for candidate in (
    os.path.dirname(os.path.abspath(__file__)),
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Files")),
):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)
try:
    from CompareSignal import Compare_Signals
except ImportError:
    Compare_Signals = None

# ---- colour palette: white / black / navy / gray ----
WHITE = "#FFFFFF"
BLACK = "#111111"
NAVY = "#14284B"
NAVY_HOVER = "#1F3A6E"
GRAY = "#6B7280"
GRAY_LIGHT = "#E5E7EB"
GRAY_BG = "#F4F5F7"


class ShiftDialog(simpledialog.Dialog):
    """Ask for k and for delay / advance."""

    def __init__(self, parent, title):
        self.k = None
        self.direction = None
        super().__init__(parent, title)

    def body(self, master):
        self.configure(bg=WHITE)
        master.configure(bg=WHITE)
        ttk.Label(master, text="Number of steps (k):").grid(row=0, column=0, sticky="w", pady=4)
        self.k_var = tk.StringVar(value="1")
        self.entry = ttk.Entry(master, textvariable=self.k_var, width=10)
        self.entry.grid(row=0, column=1, padx=6)
        self.dir_var = tk.StringVar(value="delay")
        ttk.Radiobutton(master, text="Delay   (y(n) = x(n-k))", variable=self.dir_var,
                        value="delay").grid(row=1, column=0, columnspan=2, sticky="w")
        ttk.Radiobutton(master, text="Advance (y(n) = x(n+k))", variable=self.dir_var,
                        value="advance").grid(row=2, column=0, columnspan=2, sticky="w")
        return self.entry

    def validate(self):
        try:
            self.k = int(self.k_var.get())
            if self.k < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid input", "k must be a non-negative integer.", parent=self)
            return False
        return True

    def apply(self):
        self.direction = self.dir_var.get()


class SecondSignalDialog(simpledialog.Dialog):
    """Ask for the second signal h(n): typed by hand or loaded from a file."""

    def __init__(self, parent, title):
        self.file_path = None
        self.signal = None
        super().__init__(parent, title)

    def body(self, master):
        self.configure(bg=WHITE)
        master.configure(bg=WHITE)
        self.mode = tk.StringVar(value="manual")
        self.values_var = tk.StringVar(value="1, 1, 1")
        self.start_var = tk.StringVar(value="0")
        self.path_var = tk.StringVar(value="(no file chosen)")

        ttk.Radiobutton(master, text="Type samples:", variable=self.mode,
                        value="manual").grid(row=0, column=0, sticky="w")
        self.values_entry = ttk.Entry(master, textvariable=self.values_var, width=30)
        self.values_entry.grid(row=0, column=1, columnspan=2, padx=6, pady=3)
        ttk.Label(master, text="First index n:").grid(row=1, column=0, sticky="e")
        ttk.Entry(master, textvariable=self.start_var, width=8).grid(row=1, column=1, sticky="w", padx=6)

        ttk.Separator(master).grid(row=2, column=0, columnspan=3, sticky="ew", pady=8)

        ttk.Radiobutton(master, text="Load from file:", variable=self.mode,
                        value="file").grid(row=3, column=0, sticky="w")
        ttk.Label(master, textvariable=self.path_var, foreground=GRAY,
                  width=22).grid(row=3, column=1, sticky="w", padx=6)
        ttk.Button(master, text="Browse...", style="Accent.TButton",
                   command=self._browse).grid(row=3, column=2)
        return self.values_entry

    def _browse(self):
        path = filedialog.askopenfilename(parent=self, title="Open second signal",
                                          filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if path:
            self.file_path = path
            self.path_var.set(os.path.basename(path))
            self.mode.set("file")

    def validate(self):
        try:
            if self.mode.get() == "file":
                if not self.file_path:
                    raise ValueError("Choose a signal file first.")
                idx, s = ops.ReadSignalFileM(self.file_path)
                if not s:
                    raise ValueError("No samples found in the file.")
            else:
                s = [float(v) for v in self.values_var.get().replace(",", " ").split()]
                if not s:
                    raise ValueError("Enter at least one sample.")
                n0 = int(self.start_var.get())
                idx = list(range(n0, n0 + len(s)))
        except Exception as e:
            messagebox.showerror("Invalid input", str(e), parent=self)
            return False
        self.signal = (idx, s)
        return True


class FIRFilterDialog(simpledialog.Dialog):
    """Task 7 Dialog: Load Filter Specifications.txt or enter specs manually."""

    def __init__(self, parent, has_signal_file=False):
        self.has_signal_file = has_signal_file
        self.result_data = None
        super().__init__(parent, "FIR Filter Design & Filtering")

    def body(self, master):
        self.configure(bg=WHITE)
        master.configure(bg=WHITE)

        # Quick load button for Filter Specifications.txt
        ttk.Button(
            master,
            text="Load Filter Specifications File...",
            style="Accent.TButton",
            command=self._load_specs_file,
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        ttk.Separator(master).grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)

        ttk.Label(master, text="Filter Type:").grid(row=2, column=0, sticky="w", pady=4)
        self.ft_var = tk.StringVar(value="Low pass")
        self.ft_combo = ttk.Combobox(
            master,
            textvariable=self.ft_var,
            values=["Low pass", "High pass", "Band pass", "Band stop"],
            state="readonly",
            width=20,
        )
        self.ft_combo.grid(row=2, column=1, padx=6, pady=4)
        self.ft_combo.bind("<<ComboboxSelected>>", lambda e: self._update_fields())

        fields = [
            ("Sampling Freq (fs):", "fs"),
            ("Stop Attenuation (δs):", "atten"),
            ("Transition Band (Δf):", "tb"),
            ("Cutoff Freq (fc):", "fc"),
            ("Cutoff Freq 1 (f1):", "f1"),
            ("Cutoff Freq 2 (f2):", "f2"),
        ]
        self.entries = {}
        for row_idx, (label, key) in enumerate(fields, start=3):
            ttk.Label(master, text=label).grid(row=row_idx, column=0, sticky="w", pady=4)
            ent = ttk.Entry(master, width=22)
            ent.grid(row=row_idx, column=1, padx=6, pady=4)
            self.entries[key] = ent

        ttk.Separator(master).grid(row=9, column=0, columnspan=2, sticky="ew", pady=6)

        # Checkbox: Convolve with input signal vs return coefficients h(n) only
        self.apply_var = tk.BooleanVar(value=self.has_signal_file)
        ttk.Checkbutton(
            master,
            text="Apply filter to loaded input signal x(n) (Convolution)",
            variable=self.apply_var,
        ).grid(row=10, column=0, columnspan=2, sticky="w", pady=2)

        self.save_coeff_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            master,
            text="Save filter coefficients h(n) to .txt file",
            variable=self.save_coeff_var,
        ).grid(row=11, column=0, columnspan=2, sticky="w", pady=2)

        self._update_fields()
        return self.entries["fs"]

    def _update_fields(self):
        ft = self.ft_var.get()
        if ft in ("Low pass", "High pass"):
            self.entries["fc"].config(state="normal")
            self.entries["f1"].config(state="disabled")
            self.entries["f2"].config(state="disabled")
        else:
            self.entries["fc"].config(state="disabled")
            self.entries["f1"].config(state="normal")
            self.entries["f2"].config(state="normal")

    def _set_entry(self, key, val):
        ent = self.entries[key]
        ent.config(state="normal")
        ent.delete(0, tk.END)
        if val is not None:
            ent.insert(0, str(val))

    def _load_specs_file(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Select Filter Specifications File",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            specs = fir.parse_filter_specs(path)
            self.ft_var.set(specs["filter_type"])
            self._set_entry("fs", specs["fs"])
            self._set_entry("atten", specs["stop_attenuation"])
            self._set_entry("tb", specs["transition_band"])
            self._set_entry("fc", specs["fc"])
            self._set_entry("f1", specs["f1"])
            self._set_entry("f2", specs["f2"])
            self._update_fields()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to parse specifications file:\n{e}", parent=self)

    def validate(self):
        try:
            ft = self.ft_var.get()
            fs = float(self.entries["fs"].get())
            atten = float(self.entries["atten"].get())
            tb = float(self.entries["tb"].get())
            fc = float(self.entries["fc"].get()) if ft in ("Low pass", "High pass") else None
            f1 = float(self.entries["f1"].get()) if ft in ("Band pass", "Band stop") else None
            f2 = float(self.entries["f2"].get()) if ft in ("Band pass", "Band stop") else None
        except ValueError:
            messagebox.showerror("Invalid input", "Please enter valid numeric specifications.", parent=self)
            return False

        self.result_data = {
            "filter_type": ft,
            "fs": fs,
            "stop_attenuation": atten,
            "transition_band": tb,
            "fc": fc,
            "f1": f1,
            "f2": f2,
            "apply_convolution": self.apply_var.get(),
            "save_coefficients": self.save_coeff_var.get(),
        }
        return True


class App:
    PLOT_STEM_LIMIT = 100

    def __init__(self, root):
        self.root = root
        root.title("DSP Framework - Time Domain & FIR Filtering")
        root.geometry("1180x720")
        root.configure(bg=WHITE)
        self._apply_style()

        self.signal = None
        self.signal_from_file = False
        self.result = None

        self._build_menu()
        self._build_layout()
        self.load_manual()

    # ------------------------------------------------------------ style
    def _apply_style(self):
        st = ttk.Style()
        st.theme_use("clam")
        st.configure(".", background=WHITE, foreground=BLACK, font=("Segoe UI", 10))
        st.configure("TFrame", background=WHITE)
        st.configure("TLabel", background=WHITE, foreground=BLACK)
        st.configure("TLabelframe", background=WHITE, bordercolor=GRAY_LIGHT, relief="solid")
        st.configure("TLabelframe.Label", background=WHITE, foreground=NAVY,
                     font=("Segoe UI", 10, "bold"))
        st.configure("TSeparator", background=GRAY_LIGHT)
        st.configure("TEntry", fieldbackground=WHITE, foreground=BLACK,
                     bordercolor=GRAY, lightcolor=WHITE, darkcolor=WHITE, padding=4)
        st.configure("TRadiobutton", background=WHITE, foreground=BLACK)
        st.map("TRadiobutton", background=[("active", WHITE)], indicatorcolor=[("selected", NAVY)])
        st.configure("TCheckbutton", background=WHITE, foreground=BLACK)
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
        file_m.add_command(label="Load Signal from File...", command=self.load_file)
        file_m.add_command(label="Save Result to File...", command=self.save_result)
        file_m.add_command(label="Compare Result with Expected File...", command=self.compare_result)
        file_m.add_command(label="Use Result as Input", command=self.result_to_input)
        file_m.add_separator()
        file_m.add_command(label="Exit", command=self.root.destroy)
        bar.add_cascade(label="File", menu=file_m)

        td = self._menu(bar)
        td.add_command(label="Smoothing (Moving Average)...", command=self.do_smoothing)
        sharp = self._menu(td)
        sharp.add_command(label="First Derivative   y(n)=x(n)-x(n-1)", command=self.do_first_derivative)
        sharp.add_command(label="Second Derivative  y(n)=x(n+1)-2x(n)+x(n-1)", command=self.do_second_derivative)
        td.add_cascade(label="Sharpening", menu=sharp)
        td.add_command(label="Delay / Advance by k...", command=self.do_shift)
        td.add_command(label="Fold", command=self.do_fold)
        td.add_command(label="Delay / Advance Folded Signal...", command=self.do_shift_folded)
        td.add_separator()
        td.add_command(label="Remove DC Component", command=self.do_remove_dc)
        td.add_command(label="Convolution...", command=self.do_convolution)
        td.add_separator()
        td.add_command(label="FIR Filtering...", command=self.do_fir_filtering)
        bar.add_cascade(label="Time Domain", menu=td)

    # ----------------------------------------------------------- layout
    def _build_layout(self):
        header = tk.Frame(self.root, bg=NAVY)
        header.pack(side="top", fill="x")
        tk.Label(header, text="DSP Framework", bg=NAVY, fg=WHITE,
                 font=("Segoe UI", 15, "bold")).pack(side="left", padx=14, pady=8)
        tk.Label(header, text="Time Domain Processing & FIR Filtering", bg=NAVY, fg="#B8C0D0",
                 font=("Segoe UI", 10)).pack(side="left", pady=8)
        tk.Frame(self.root, bg=GRAY_LIGHT, height=2).pack(side="top", fill="x")

        left = ttk.Frame(self.root, padding=8)
        left.pack(side="left", fill="y")

        box = ttk.LabelFrame(left, text="1) Input signal", padding=8)
        box.pack(fill="x")
        ttk.Button(box, text="Load from file...", style="Accent.TButton",
                   command=self.load_file).pack(fill="x")
        ttk.Separator(box).pack(fill="x", pady=6)
        ttk.Label(box, text="or type samples (comma / space separated):").pack(anchor="w")
        self.values_var = tk.StringVar(value="1, 2, 3, 4, 5, 4, 3, 2, 1")
        ttk.Entry(box, textvariable=self.values_var, width=34).pack(fill="x", pady=2)
        row = ttk.Frame(box)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="First index n:").pack(side="left")
        self.start_var = tk.StringVar(value="0")
        ttk.Entry(row, textvariable=self.start_var, width=6).pack(side="left", padx=4)
        ttk.Button(row, text="Set signal", style="Accent.TButton",
                   command=self.load_manual).pack(side="right")
        self.info_var = tk.StringVar()
        ttk.Label(box, textvariable=self.info_var, foreground=NAVY).pack(anchor="w", pady=(6, 0))

        ops_box = ttk.LabelFrame(left, text="2) Time Domain operations", padding=8)
        ops_box.pack(fill="x", pady=8)
        for text, cmd in (
            ("Smoothing (Moving Average)", self.do_smoothing),
            ("Sharpening: First Derivative", self.do_first_derivative),
            ("Sharpening: Second Derivative", self.do_second_derivative),
            ("Delay / Advance by k", self.do_shift),
            ("Fold", self.do_fold),
            ("Delay / Advance Folded", self.do_shift_folded),
            ("Remove DC Component", self.do_remove_dc),
            ("Convolution", self.do_convolution),
            ("FIR Filtering (Task 7)", self.do_fir_filtering),
        ):
            ttk.Button(ops_box, text=text, style="Op.TButton", command=cmd).pack(fill="x", pady=2)

        res = ttk.LabelFrame(left, text="3) Result", padding=8)
        res.pack(fill="both", expand=True)
        self.res_title = tk.StringVar(value="(no operation yet)")
        ttk.Label(res, textvariable=self.res_title, font=("Segoe UI", 10, "bold"),
                  foreground=NAVY, wraplength=280).pack(anchor="w")
        self.res_text = tk.Text(res, width=34, height=8, state="disabled", bg=GRAY_BG, fg=BLACK,
                                relief="flat", bd=0, highlightthickness=1,
                                highlightbackground=GRAY_LIGHT, font=("Consolas", 9))
        self.res_text.pack(fill="both", expand=True, pady=4)

        btns = ttk.Frame(res)
        btns.pack(fill="x")
        ttk.Button(btns, text="Save result", style="Accent.TButton",
                   command=self.save_result).pack(side="left", expand=True, fill="x", padx=(0, 3))
        ttk.Button(btns, text="Compare file", style="Accent.TButton",
                   command=self.compare_result).pack(side="left", expand=True, fill="x", padx=(3, 0))

        right = ttk.Frame(self.root)
        right.pack(side="right", fill="both", expand=True)
        self.fig = Figure(figsize=(7, 6), dpi=100, facecolor=WHITE)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self._make_axes(False)
        NavigationToolbar2Tk(self.canvas, right).update()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    # ------------------------------------------------------ signal input
    def _set_signal(self, idx, s, from_file=False):
        self.signal = (list(idx), list(s))
        self.signal_from_file = from_file
        self.info_var.set("N = %d samples, n from %d to %d" % (len(s), idx[0], idx[-1]))
        self.result = None
        self.res_title.set("(no operation yet)")
        self._show_text("")
        self._make_axes(False)
        self._plot(self.ax_in, idx, s, "Input signal x(n)", GRAY)
        self._style_empty(self.ax_out, "Output (choose an operation from the Time Domain menu)")
        self._redraw()

    def load_manual(self):
        try:
            s = [float(v) for v in self.values_var.get().replace(",", " ").split()]
            n0 = int(self.start_var.get())
        except ValueError:
            messagebox.showerror("Invalid input", "Samples must be numbers and the first index an integer.")
            return
        if not s:
            messagebox.showerror("Invalid input", "Enter at least one sample.")
            return
        self._set_signal(list(range(n0, n0 + len(s))), s, from_file=False)

    def load_file(self):
        path = filedialog.askopenfilename(title="Open signal file",
                                          filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not path:
            return
        try:
            idx, s = fir.read_signal(path)
            if not s:
                raise ValueError("no samples found")
        except Exception as e:
            messagebox.showerror("Cannot read file", str(e))
            return
        self._set_signal(idx, s, from_file=True)

    def save_result(self):
        if not self.result:
            messagebox.showinfo("Save result", "There is no result to save yet.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if path:
            fir.save_signal(path, self.result[0], self.result[1])

    def compare_result(self):
        if not self.result:
            messagebox.showinfo("Compare result", "Run an operation first before comparing.")
            return
        if Compare_Signals is None:
            messagebox.showerror("Missing file", "CompareSignal.py was not found in the project folder.")
            return
        path = filedialog.askopenfilename(title="Select Expected Output File",
                                          filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if path:
            Compare_Signals(path, self.result[0], self.result[1])
            messagebox.showinfo("Compare Signals", f"Comparison finished with:\n{os.path.basename(path)}\n\nCheck the console output for PASS / FAIL details.")

    def result_to_input(self):
        if not self.result:
            messagebox.showinfo("Use result", "There is no result yet.")
            return
        self._set_signal(self.result[0], self.result[1], from_file=False)

    # --------------------------------------------------------- operations
    def _need_signal(self):
        if not self.signal:
            messagebox.showwarning("No signal", "Load or enter an input signal first.")
            return False
        return True

    def _finish(self, title, idx, s, second=None):
        self.result = (idx, s, title)
        self.res_title.set("%s  (%d samples)" % (title, len(s)))
        lines = ["n\ty(n)"] + ["%d\t%.6g" % (i, v) for i, v in list(zip(idx, s))[:200]]
        if len(s) > 200:
            lines.append("... (%d more)" % (len(s) - 200))
        self._show_text("\n".join(lines))

        self._make_axes(second is not None)
        self._plot(self.ax_in, *self.signal, "Input signal x(n)", GRAY)
        if second is not None:
            self._plot(self.ax_in2, *second, "Filter / Second signal h(n)", GRAY)
        self._plot(self.ax_out, idx, s, title, NAVY)
        self._redraw()

    def do_smoothing(self):
        if not self._need_signal():
            return
        n = len(self.signal[1])
        M = simpledialog.askinteger("Smoothing", "Number of points in the average (1 - %d):" % n,
                                    parent=self.root, minvalue=1, maxvalue=n)
        if M is None:
            return
        idx, s = ops.MovingAverage(*self.signal, M)
        self._finish("Moving average, M = %d" % M, idx, s)

    def do_first_derivative(self):
        if self._need_signal():
            if len(self.signal[1]) < 2:
                return messagebox.showwarning("Too short", "Need at least 2 samples.")
            self._finish("First derivative  y(n)=x(n)-x(n-1)", *ops.FirstDerivative(*self.signal))

    def do_second_derivative(self):
        if self._need_signal():
            if len(self.signal[1]) < 3:
                return messagebox.showwarning("Too short", "Need at least 3 samples.")
            self._finish("Second derivative  y(n)=x(n+1)-2x(n)+x(n-1)", *ops.SecondDerivative(*self.signal))

    def do_shift(self):
        if not self._need_signal():
            return
        d = ShiftDialog(self.root, "Delay / Advance")
        if d.k is None:
            return
        idx, s = ops.ShiftSignal(*self.signal, d.k, d.direction)
        self._finish("%s by %d" % (d.direction.capitalize(), d.k), idx, s)

    def do_fold(self):
        if self._need_signal():
            self._finish("Folded signal  y(n)=x(-n)", *ops.FoldSignal(*self.signal))

    def do_shift_folded(self):
        if not self._need_signal():
            return
        d = ShiftDialog(self.root, "Delay / Advance Folded Signal")
        if d.k is None:
            return
        idx, s = ops.ShiftFoldedSignal(*self.signal, d.k, d.direction)
        self._finish("Folded signal, %s by %d" % (d.direction, d.k), idx, s)

    def do_remove_dc(self):
        if self._need_signal():
            idx, s = ops.RemoveDCTime(*self.signal)
            mean = sum(self.signal[1]) / len(self.signal[1])
            self._finish("DC removed (mean = %.4f)" % mean, idx, s)

    def do_convolution(self):
        if not self._need_signal():
            return
        d = SecondSignalDialog(self.root, "Convolution - second signal h(n)")
        if d.signal is None:
            return
        idx2, s2 = d.signal
        idx, s = ops.ConvolveSignals(*self.signal, idx2, s2)
        self._finish("Convolution  y(n) = x(n) * h(n)", idx, s, second=(idx2, s2))

    def do_fir_filtering(self):
        d = FIRFilterDialog(self.root, has_signal_file=self.signal_from_file)
        if not d.result_data:
            return

        cfg = d.result_data
        h_idx, h_samples, info = fir.design_fir_filter(
            filter_type=cfg["filter_type"],
            fs=cfg["fs"],
            stop_attenuation=cfg["stop_attenuation"],
            transition_band=cfg["transition_band"],
            fc=cfg["fc"],
            f1=cfg["f1"],
            f2=cfg["f2"],
        )

        if cfg["save_coefficients"]:
            path = filedialog.asksaveasfilename(
                title="Save FIR Coefficients (.txt)",
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt")],
            )
            if path:
                fir.save_signal(path, h_idx, h_samples)

        if cfg["apply_convolution"] and self.signal:
            y_idx, y_samples = fir.convolve_signals(*self.signal, h_idx, h_samples)
            self._finish(
                f"FIR {cfg['filter_type']} ({info['window']}, N={info['N']})",
                y_idx,
                y_samples,
                second=(h_idx, h_samples),
            )
        else:
            # Output is h(n) itself (for coefficient test cases)
            self.result = (h_idx, h_samples, "FIR Coefficients")
            self.res_title.set(f"FIR Coeffs: {cfg['filter_type']} ({info['window']}, N={info['N']})")
            lines = ["n\th(n)"] + ["%d\t%.6g" % (i, v) for i, v in zip(h_idx, h_samples)]
            self._show_text("\n".join(lines))
            self._make_axes(False)
            self._plot(self.ax_in, h_idx, h_samples, f"FIR Coefficients h(n) — {info['window']} (N={info['N']})", NAVY)
            self._style_empty(self.ax_out, "Coefficients mode (no convolution applied)")
            self._redraw()

    # ------------------------------------------------------------ drawing
    def _make_axes(self, with_second):
        self.fig.clear()
        rows = 3 if with_second else 2
        self.ax_in = self.fig.add_subplot(rows, 1, 1)
        self.ax_in2 = self.fig.add_subplot(rows, 1, 2) if with_second else None
        self.ax_out = self.fig.add_subplot(rows, 1, rows)

    def _style_empty(self, ax, title):
        ax.clear()
        ax.set_facecolor(WHITE)
        ax.set_title(title, color=GRAY, fontsize=11, loc="left")
        ax.tick_params(colors=GRAY)
        for sp in ax.spines.values():
            sp.set_color(GRAY_LIGHT)
        ax.grid(True, color=GRAY_LIGHT, linewidth=0.8)

    def _plot(self, ax, idx, s, title, color=NAVY):
        ax.clear()
        ax.set_facecolor(WHITE)
        if len(s) <= self.PLOT_STEM_LIMIT:
            marker, stems, base = ax.stem(idx, s)
            marker.set_color(color)
            marker.set_markersize(5)
            stems.set_color(color)
            stems.set_linewidth(1.2)
            base.set_color(BLACK)
            base.set_linewidth(0.8)
        else:
            ax.plot(idx, s, color=color, linewidth=1.4)
        ax.set_title(title, color=NAVY, fontsize=11, fontweight="bold", loc="left")
        ax.set_xlabel("n", color=BLACK)
        ax.tick_params(colors=GRAY)
        for sp in ax.spines.values():
            sp.set_color(GRAY_LIGHT)
        ax.grid(True, color=GRAY_LIGHT, linewidth=0.8)

    def _redraw(self):
        self.fig.tight_layout()
        self.canvas.draw()

    def _show_text(self, text):
        self.res_text.config(state="normal")
        self.res_text.delete("1.0", "end")
        self.res_text.insert("1.0", text)
        self.res_text.config(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()