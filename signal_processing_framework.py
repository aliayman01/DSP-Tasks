import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import matplotlib.pyplot as plt
import math
import io
import contextlib
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from test import AddSignalSamplesAreEqual, MultiplySignalByConst, SignalSamplesAreEqual
from QuanTest1 import QuantizationTest1
from QuanTest2 import QuantizationTest2
from ConvTest import ConvTest
from Shift_Fold_Signal import Shift_Fold_Signal

signals = []
signal_names = []
frequency_state = None
frequency_window = None
frequency_figure = None

# ==================== THEME AND COLORS ====================
# Light theme. Every task has its own accent color,
# used for its buttons, its group border and the plot line of the results it produces.
THEMES = {
    "light": {
        "bg": "#eef3fb", "panel": "#ffffff", "panel2": "#e1e9f7", "fg": "#14213d", "muted": "#5b6b8c",
        "plot_bg": "#ffffff", "grid": "#d5deee", "entry": "#ffffff", "select": "#c7d8f5",
        "ok": "#0f9d58", "error": "#d93251", "info": "#0369a1", "btn_text": "#ffffff",
        "tasks": {1: "#0369a1", 2: "#0f766e", 3: "#c2410c", 4: "#6d28d9", 5: "#be185d", 6: "#a16207", 7: "#15803d"},
        "palette": ["#0f9d58", "#0369a1", "#b45309", "#be185d", "#6d28d9", "#c2410c", "#0f766e", "#b91c1c"],
    },
}
current_theme = "light"
TASK_NAMES = {1: "Basic", 2: "Additional", 3: "Frequency", 4: "Time Domain", 5: "Convolution",
              6: "Correlation", 7: "Filtering"}

# Remembers what the plot area is showing, so a theme change can redraw it
last_view = {"kind": "list"}

# T("bg") returns the color called "bg" in the current theme
def T(key):
    return THEMES[current_theme][key]

def task_color(task):
    return THEMES[current_theme]["tasks"][task]

def trace_color(position):
    palette = THEMES[current_theme]["palette"]
    return palette[position % len(palette)]

# Mix a color with white (amount 0 = same color, 1 = white). Used for button hover colors.
def lighten(hex_color, amount):
    hex_color = hex_color.lstrip("#")
    channels = [int(hex_color[i:i + 2], 16) for i in (0, 2, 4)]
    channels = [int(value + (255 - value) * amount) for value in channels]
    return "#%02x%02x%02x" % tuple(channels)

# Give one matplotlib axes the colors of the current theme
def style_axes(ax):
    ax.set_facecolor(T("plot_bg"))
    ax.tick_params(colors=T("muted"))
    for spine in ax.spines.values():
        spine.set_color(T("grid"))
    ax.title.set_color(T("fg"))
    ax.xaxis.label.set_color(T("muted"))
    ax.yaxis.label.set_color(T("muted"))
    ax.grid(True, color=T("grid"), linewidth=0.8)
    legend = ax.get_legend()
    if legend is not None:
        legend.get_frame().set_facecolor(T("panel"))
        legend.get_frame().set_edgecolor(T("grid"))
        for text in legend.get_texts():
            text.set_color(T("fg"))

def style_figure(fig):
    fig.set_facecolor(T("bg"))
    for ax in fig.axes:
        style_axes(ax)

def style_plot():
    style_figure(figure)
    # keep titles and axis labels from overlapping
    try:
        figure.tight_layout(h_pad=2.5)
    except ValueError:
        pass

# Continuous-style plot
def draw_trace(ax, indices, samples, color, label=None):
    ax.plot(indices, samples, marker="o", markersize=4, linewidth=1.6, color=color, label=label)

# Discrete (stem) plot
def draw_stems(ax, indices, samples, color, label=None):
    markerline, stemlines, baseline = ax.stem(indices, samples, label=label)
    plt.setp(markerline, color=color, markersize=4)
    plt.setp(stemlines, color=color)
    plt.setp(baseline, color=T("muted"))

# ==================== COMMON FUNCTIONS ====================

def read_signal_file(file_name):
    indices, samples = [], []
    with open(file_name, "r") as file:
        file.readline()
        file.readline()
        file.readline()
        for line in file:
            parts = line.split()
            if len(parts) >= 2:
                indices.append(int(parts[0]))
                samples.append(float(parts[1]))
    return indices, samples

def show_result(indices, samples, title, task=None):
    global last_view
    last_view = {"kind": "result", "indices": indices[:], "samples": samples[:],
                 "title": title, "task": task}
    color = task_color(task or 1)
    ax1.clear()
    ax2.clear()
    draw_trace(ax1, indices, samples, color)
    draw_stems(ax2, indices, samples, color)
    ax1.set_title(title + " - Continuous")
    ax2.set_title(title + " - Discrete")
    ax1.set_xlabel("Index")
    ax2.set_xlabel("Index")
    ax1.set_ylabel("Amplitude")
    ax2.set_ylabel("Amplitude")
    style_plot()
    canvas.draw()

def read_signal():
    file_name = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt")])
    if not file_name:
        return
    try:
        indices, samples = read_signal_file(file_name)
    except (ValueError, OSError) as error:
        messagebox.showerror("File Error", str(error))
        return
    if not samples:
        messagebox.showwarning("Error", "No signal samples found.")
        return
    signals.append({"indices": indices, "samples": samples})
    name = "Signal " + str(len(signals))
    signal_names.append(name)
    signal_list.insert(tk.END, name)
    signal_list.selection_clear(0, tk.END)
    signal_list.selection_set(tk.END)
    display_selected_signals()

def display_selected_signals():
    global last_view
    last_view = {"kind": "list"}
    selected = signal_list.curselection()
    ax1.clear()
    ax2.clear()
    for position, index in enumerate(selected):
        indices = signals[index]["indices"]
        samples = signals[index]["samples"]
        # One selected result keeps the color of its task; several signals get different colors
        if len(selected) == 1 and signals[index].get("task"):
            color = task_color(signals[index]["task"])
        else:
            color = trace_color(position)
        draw_trace(ax1, indices, samples, color, label=signal_names[index])
        draw_stems(ax2, indices, samples, color, label=signal_names[index])
    ax1.set_title("Continuous Representation")
    ax2.set_title("Discrete Representation")
    ax1.set_xlabel("Index")
    ax2.set_xlabel("Index")
    ax1.set_ylabel("Amplitude")
    ax2.set_ylabel("Amplitude")
    if selected:
        ax1.legend()
        ax2.legend()
    style_plot()
    canvas.draw()

def clear_signals():
    global last_view
    last_view = {"kind": "list"}
    signals.clear()
    signal_names.clear()
    signal_list.delete(0, tk.END)
    ax1.clear()
    ax2.clear()
    ax1.set_title("Continuous Representation")
    ax2.set_title("Discrete Representation")
    style_plot()
    canvas.draw()
    set_status("All signals cleared.")

# ==================== TASK 1 ====================

# Addition
def add_signals(selected):
    if len(selected) < 2:
        return None, None
    first = signals[selected[0]]
    result_indices = first["indices"]
    for index in selected:
        if signals[index]["indices"] != result_indices:
            return None, None
    result_samples = []
    for i in range(len(first["samples"])):
        total = 0
        for index in selected:
            total += signals[index]["samples"][i]
        result_samples.append(total)
    return result_indices[:], result_samples

def addition():
    selected = signal_list.curselection()
    if len(selected) < 2:
        messagebox.showwarning("Addition", "Select at least two signals.")
        return
    indices, samples = add_signals(selected)
    if indices is None:
        messagebox.showwarning("Addition", "Signals must have matching indices.")
        return
    show_result(indices, samples, "Addition Result", 1)
    return indices, samples

# Multiplication
def multiply_signal(indices, samples, constant):
    result_samples = []
    for sample in samples:
        result_samples.append(sample * constant)
    return indices[:], result_samples

def multiplication():
    selected = signal_list.curselection()
    if len(selected) != 1:
        messagebox.showwarning("Multiplication", "Select exactly one signal.")
        return
    signal = signals[selected[0]]
    constant = simpledialog.askfloat("Multiplication", "Enter the constant:")
    if constant is None:
        return
    indices, samples = multiply_signal(signal["indices"], signal["samples"], constant)
    show_result(indices, samples, "Multiplication Result", 1)
    return indices, samples

# ==================== TASK 2 ====================

# Subtraction: second selected signal minus first selected signal to match the task reference files
def subtract_signals(selected):
    if len(selected) != 2:
        return None, None
    first = signals[selected[0]]
    second = signals[selected[1]]
    if first["indices"] != second["indices"]:
        return None, None
    result_samples = []
    for i in range(len(first["samples"])):
        result_samples.append(second["samples"][i] - first["samples"][i])
    return first["indices"][:], result_samples

def subtraction():
    selected = signal_list.curselection()
    if len(selected) != 2:
        messagebox.showwarning("Subtraction", "Select exactly two signals.")
        return
    indices, samples = subtract_signals(selected)
    if indices is None:
        messagebox.showwarning("Subtraction", "Signals must have matching indices.")
        return
    show_result(indices, samples, "Subtraction Result", 2)
    return indices, samples

# Squaring
def square_signal(indices, samples):
    result_samples = []
    for sample in samples:
        result_samples.append(sample * sample)
    return indices[:], result_samples

def squaring():
    selected = signal_list.curselection()
    if len(selected) != 1:
        messagebox.showwarning("Squaring", "Select exactly one signal.")
        return
    signal = signals[selected[0]]
    indices, samples = square_signal(signal["indices"], signal["samples"])
    show_result(indices, samples, "Squared Signal", 2)
    return indices, samples

# Normalization
def normalize_signal(indices, samples, mode):
    minimum = min(samples)
    maximum = max(samples)
    result_samples = []
    for sample in samples:
        if maximum == minimum:
            value = 0
        elif mode == "-1 to 1":
            value = 2 * (sample - minimum) / (maximum - minimum) - 1
        else:
            value = (sample - minimum) / (maximum - minimum)
        result_samples.append(value)
    return indices[:], result_samples

def normalization():
    selected = signal_list.curselection()
    if len(selected) != 1:
        messagebox.showwarning("Normalization", "Select exactly one signal.")
        return
    mode = simpledialog.askstring("Normalization", "Enter -1 to 1 or 0 to 1:")
    if mode not in ("-1 to 1", "0 to 1"):
        if mode is not None:
            messagebox.showwarning("Normalization", "Enter -1 to 1 or 0 to 1.")
        return
    signal = signals[selected[0]]
    indices, samples = normalize_signal(signal["indices"], signal["samples"], mode)
    show_result(indices, samples, "Normalized Signal (" + mode + ")", 2)
    return indices, samples

# Accumulation
def accumulate_signal(indices, samples):
    result_samples = []
    total = 0
    for sample in samples:
        total += sample
        result_samples.append(total)
    return indices[:], result_samples

def accumulation():
    selected = signal_list.curselection()
    if len(selected) != 1:
        messagebox.showwarning("Accumulation", "Select exactly one signal.")
        return
    signal = signals[selected[0]]
    indices, samples = accumulate_signal(signal["indices"], signal["samples"])
    show_result(indices, samples, "Accumulated Signal", 2)
    return indices, samples

# ==================== QUANTIZATION ====================

def quantize_signal(indices, samples, levels):
    if levels < 2:
        raise ValueError("The number of levels must be at least 2.")
    minimum = min(samples)
    maximum = max(samples)
    step = (maximum - minimum) / levels
    interval_indices, encoded_values = [], []
    quantized_values, errors = [], []
    bits = (levels - 1).bit_length()
    for sample in samples:
        if step == 0:
            interval = 0
            quantized = sample
        else:
            interval = int((sample - minimum) / step)
            interval = max(0, min(interval, levels - 1))
            quantized = minimum + (interval + 0.5) * step
        interval_indices.append(interval + 1)
        encoded_values.append(format(interval, "0" + str(bits) + "b"))
        quantized_values.append(quantized)
        errors.append(quantized - sample)
    return interval_indices, encoded_values, quantized_values, errors

# Quantization table and error graph in a separate window
def show_quantization_details(indices, samples, intervals, encoded, quantized, errors):
    details_window = tk.Toplevel(window)
    details_window.title("Quantization Results")
    details_window.configure(bg=T("bg"))
    details_window.geometry("1150x600")
    details_window.minsize(850, 450)
    main_frame = ttk.Frame(details_window, padding=10)
    main_frame.pack(fill=tk.BOTH, expand=True)

    table_frame = ttk.LabelFrame(main_frame, text="Quantization Table", padding=5)
    table_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
    columns = ("n", "x", "interval", "encoded", "xq", "error", "error_sq")
    table = ttk.Treeview(table_frame, columns=columns, show="headings")
    headings = {"n": "n", "x": "x[n]", "interval": "Interval", "encoded": "Encoded",
                "xq": "xq[n]", "error": "e[n]", "error_sq": "e[n]^2"}
    widths = {"n": 45, "x": 75, "interval": 65, "encoded": 70,
              "xq": 75, "error": 75, "error_sq": 75}
    for column in columns:
        table.heading(column, text=headings[column])
        table.column(column, width=widths[column], anchor="center")
    y_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=table.yview)
    x_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=table.xview)
    table.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
    table.grid(row=0, column=0, sticky="nsew")
    y_scroll.grid(row=0, column=1, sticky="ns")
    x_scroll.grid(row=1, column=0, sticky="ew")
    table_frame.rowconfigure(0, weight=1)
    table_frame.columnconfigure(0, weight=1)
    for i in range(len(samples)):
        table.insert("", tk.END, values=(indices[i], f"{samples[i]:.6g}", intervals[i],
                     encoded[i], f"{quantized[i]:.6g}", f"{errors[i]:.6g}", f"{errors[i] ** 2:.6g}"))

    plot_frame = ttk.LabelFrame(main_frame, text="Quantization Error Graph", padding=5)
    plot_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
    error_figure, error_ax = plt.subplots(figsize=(5, 4))
    error_ax.plot(indices, errors, linewidth=1, color=task_color(2))
    error_ax.axhline(0, linestyle="--", linewidth=0.8, color=T("muted"))
    error_ax.set_title("Quantization Error")
    error_ax.set_xlabel("Sample Index (n)")
    error_ax.set_ylabel("Error e[n]")
    error_ax.grid(True)
    error_figure.tight_layout()
    style_figure(error_figure)
    error_canvas = FigureCanvasTkAgg(error_figure, master=plot_frame)
    error_canvas.draw()
    error_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    def close_details():
        plt.close(error_figure)
        details_window.destroy()
    details_window.protocol("WM_DELETE_WINDOW", close_details)

def quantization():
    selected = signal_list.curselection()
    if len(selected) != 1:
        messagebox.showwarning("Quantization", "Select exactly one signal.")
        return
    answer = simpledialog.askstring("Quantization", "Enter number of levels or bits (e.g. 4 or 3 bits):")
    if answer is None:
        return
    try:
        if "bit" in answer.lower():
            bits = int(answer.lower().replace("bits", "").replace("bit", "").strip())
            if bits < 1:
                raise ValueError
            levels = 2 ** bits
        else:
            levels = int(answer)
        signal = signals[selected[0]]
        interval, encoded, quantized, errors = quantize_signal(signal["indices"], signal["samples"], levels)
    except ValueError:
        messagebox.showerror("Quantization", "Enter a valid number of levels or bits.")
        return
    print("\nQuantization Results")
    print("Interval indices:", interval)
    print("Encoded values:", encoded)
    print("Quantized values:", quantized)
    print("Quantization errors:", errors)
    show_result(signal["indices"], quantized, "Quantized Signal", 2)
    show_quantization_details(signal["indices"], signal["samples"], interval, encoded, quantized, errors)
    return interval, encoded, quantized, errors

# ==================== TASK 3: FREQUENCY DOMAIN ====================

# Manual DFT: do not use numpy.fft or another built-in transform
# X[k] = sum(x[n] * (cos(2*pi*k*n/N) - j*sin(2*pi*k*n/N)))
def calculate_dft(samples):
    count = len(samples)
    spectrum = []
    for k in range(count):
        total = 0j
        for n in range(count):
            angle = 2 * math.pi * k * n / count
            total += samples[n] * complex(math.cos(angle), -math.sin(angle))
        spectrum.append(total)
    return spectrum

# Manual IDFT: x[n] = (1/N) * sum(X[k] * (cos(2*pi*k*n/N) + j*sin(2*pi*k*n/N)))
def calculate_idft(spectrum):
    count = len(spectrum)
    samples = []
    for n in range(count):
        total = 0j
        for k in range(count):
            angle = 2 * math.pi * k * n / count
            total += spectrum[k] * complex(math.cos(angle), math.sin(angle))
        samples.append((total / count).real)
    return samples

# Read frequency-domain test files containing amplitude and phase columns
# The test files may use a trailing "f" after floating-point values.
def read_amplitude_phase_file(file_name):
    amplitudes, phases = [], []
    with open(file_name, "r") as file:
        file.readline()
        file.readline()
        file.readline()
        for line in file:
            parts = line.split()
            if len(parts) >= 2:
                amplitudes.append(float(parts[0].rstrip("fF")))
                phases.append(float(parts[1].rstrip("fF")))
    return amplitudes, phases

# Compare arrays using a tolerance because reference files round their values
def compare_test_values(task_name, actual, expected, tolerance=0.001):
    if len(actual) != len(expected):
        print(f"{task_name} Test case failed: different number of values")
        return False
    for i in range(len(actual)):
        if abs(actual[i] - expected[i]) > tolerance:
            print(f"{task_name} Test case failed: value mismatch at position {i}")
            print(f"Expected: {expected[i]}, got: {actual[i]}")
            return False
    print(f"{task_name} Test case passed successfully")
    return True

def compare_test_signal(task_name, actual_indices, actual_samples, file_name, tolerance=0.001):
    expected_indices, expected_samples = read_signal_file(file_name)
    if actual_indices != expected_indices:
        print(f"{task_name} Test case failed: indices do not match")
        return False
    return compare_test_values(task_name, actual_samples, expected_samples, tolerance)

# ==================== TASK 3 TESTS: DFT, IDFT AND REMOVE DC ====================
def run_task3_tests():
    print("\n===== TASK 3 TESTS: DFT / IDFT / REMOVE DC =====")
    try:
        # DFT: compare the calculated magnitude and phase with the reference file
        indices, samples = read_signal_file("resources/Task3/Test Cases/DFT/input_Signal_DFT.txt")
        spectrum = calculate_dft(samples)
        expected_amplitudes, expected_phases = read_amplitude_phase_file(
            "resources/Task3/Test Cases/DFT/Output_Signal_DFT_A,Phase.txt"
        )
        actual_amplitudes = [abs(value) for value in spectrum]
        actual_phases = [0.0 if abs(value) < 1e-12 else math.atan2(value.imag, value.real)
                         for value in spectrum]
        compare_test_values("DFT Amplitude", actual_amplitudes, expected_amplitudes, 0.001)
        compare_test_values("DFT Phase", actual_phases, expected_phases, 0.001)

        # IDFT: convert the reference amplitude/phase pairs back to complex values
        input_amplitudes, input_phases = read_amplitude_phase_file(
            "resources/Task3/Test Cases/IDFT/Input_Signal_IDFT_A,Phase.txt"
        )
        input_spectrum = []
        for i in range(len(input_amplitudes)):
            amplitude = input_amplitudes[i]
            phase = input_phases[i]
            input_spectrum.append(complex(amplitude * math.cos(phase),
                                          amplitude * math.sin(phase)))
        reconstructed_samples = calculate_idft(input_spectrum)
        expected_indices, expected_samples = read_signal_file(
            "resources/Task3/Test Cases/IDFT/Output_Signal_IDFT.txt"
        )
        compare_test_values("IDFT", reconstructed_samples, expected_samples, 0.001)

        # Remove DC: set F(0) to zero and reconstruct the time-domain signal
        dc_indices, dc_samples = read_signal_file(
            "resources/Task3/Remove DC component/DC_component_input.txt"
        )
        dc_spectrum = calculate_dft(dc_samples)
        dc_spectrum[0] = 0j
        dc_result = calculate_idft(dc_spectrum)
        compare_test_signal(
            "Remove DC Component", dc_indices, dc_result,
            "resources/Task3/Remove DC component/DC_component_output.txt", 0.001
        )
    except (OSError, ValueError, IndexError) as error:
        print("Task 3 tests could not be completed:", error)
        print("Make sure you extracted the 'Test Cases' and 'Remove DC component' folders into the project root.")
    print("===== TASK 3 TESTS FINISHED =====")

def get_frequency_data():
    if frequency_state is None:
        return None
    spectrum = frequency_state["spectrum"]
    count = len(spectrum)
    frequencies = [k * frequency_state["sampling_frequency"] / count for k in range(count)]
    magnitudes = [abs(value) for value in spectrum]
    maximum = frequency_state["reference_maximum"]
    if maximum > 0:
        amplitudes = [value / maximum for value in magnitudes]
    else:
        amplitudes = [0.0 for value in magnitudes]
    phases = []
    for value in spectrum:
        if abs(value) < 1e-12:
            phases.append(0.0)
        else:
            phases.append(math.degrees(math.atan2(value.imag, value.real)))
    return frequencies, amplitudes, phases

def close_frequency_window():
    global frequency_window, frequency_figure
    if frequency_figure is not None:
        plt.close(frequency_figure)
        frequency_figure = None
    if frequency_window is not None:
        try:
            if frequency_window.winfo_exists():
                frequency_window.destroy()
        except tk.TclError:
            pass
        frequency_window = None

def show_frequency_domain():
    global frequency_window, frequency_figure
    if frequency_state is None:
        messagebox.showwarning("Frequency Domain", "Calculate the DFT first.")
        return
    values = get_frequency_data()
    if values is None:
        return
    frequencies, amplitudes, phases = values
    close_frequency_window()
    frequency_window = tk.Toplevel(window)
    frequency_window.title("Frequency Domain")
    frequency_window.configure(bg=T("bg"))
    frequency_window.geometry("900x720")
    frame = ttk.Frame(frequency_window, padding=8)
    frame.pack(fill=tk.BOTH, expand=True)

    frequency_figure, (amp_ax, phase_ax) = plt.subplots(2, 1, figsize=(8, 6))
    amp_ax.plot(frequencies, amplitudes, marker="o", markersize=3, color=task_color(3))
    amp_ax.set_title("Normalized Amplitude vs Frequency")
    amp_ax.set_xlabel("Frequency (Hz)")
    amp_ax.set_ylabel("Normalized Amplitude")
    amp_ax.set_ylim(0, 1.05)
    amp_ax.grid(True)
    phase_ax.plot(frequencies, phases, marker="o", markersize=3, color=task_color(3))
    phase_ax.set_title("Phase vs Frequency")
    phase_ax.set_xlabel("Frequency (Hz)")
    phase_ax.set_ylabel("Phase (degrees)")
    phase_ax.grid(True)
    frequency_figure.tight_layout()
    style_figure(frequency_figure)
    graph_canvas = FigureCanvasTkAgg(frequency_figure, master=frame)
    graph_canvas.draw()
    graph_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    dominant = []
    for k, amplitude in enumerate(amplitudes):
        if amplitude > 0.5:
            dominant.append(f"k={k}: {frequencies[k]:.6g} Hz (amplitude={amplitude:.3f})")
    if dominant:
        dominant_text = "\n".join(dominant)
    else:
        dominant_text = "No components have normalized amplitude greater than 0.5."
    label = ttk.Label(frame, text="Dominant frequencies (amplitude > 0.5):\n" + dominant_text,
                      justify=tk.LEFT, wraplength=850)
    label.pack(fill=tk.X, pady=(6, 0))
    frequency_window.protocol("WM_DELETE_WINDOW", close_frequency_window)

def run_dft():
    global frequency_state
    selected = signal_list.curselection()
    if len(selected) != 1:
        messagebox.showwarning("DFT", "Select exactly one signal first.")
        return
    sampling_frequency = simpledialog.askfloat(
        "DFT", "Enter the sampling frequency in Hz:", minvalue=0.000001
    )
    if sampling_frequency is None:
        return
    signal = signals[selected[0]]
    spectrum = calculate_dft(signal["samples"])
    reference_maximum = max((abs(value) for value in spectrum), default=0)
    frequency_state = {
        "indices": signal["indices"][:],
        "samples": signal["samples"][:],
        "source_name": signal_names[selected[0]],
        "sampling_frequency": sampling_frequency,
        "spectrum": spectrum,
        "reference_maximum": reference_maximum
    }
    show_frequency_domain()
    return spectrum

def modify_frequency_component():
    if frequency_state is None:
        messagebox.showwarning("Modify Component", "Calculate the DFT first.")
        return
    spectrum = frequency_state["spectrum"]
    count = len(spectrum)
    k = simpledialog.askinteger("Modify Component", f"Enter component index (0 to {count - 1}):",
                                minvalue=0, maxvalue=count - 1)
    if k is None:
        return
    kind = simpledialog.askstring("Modify Component", "Enter Amplitude or Phase:")
    if kind is None:
        return
    kind = kind.strip().lower()
    mirror = (count - k) % count
    current = spectrum[k]
    magnitude = abs(current)
    current_phase = math.atan2(current.imag, current.real)

    if kind.startswith("a"):
        new_amplitude = simpledialog.askfloat(
            "Modify Amplitude", "Enter normalized amplitude from 0 to 1:", minvalue=0, maxvalue=1
        )
        if new_amplitude is None:
            return
        new_magnitude = new_amplitude * frequency_state["reference_maximum"]
        updated = complex(new_magnitude * math.cos(current_phase),
                          new_magnitude * math.sin(current_phase))
        if mirror == k:
            spectrum[k] = complex(updated.real, 0.0)
        else:
            spectrum[k] = updated
            spectrum[mirror] = updated.conjugate()
    elif kind.startswith("p"):
        new_phase_degrees = simpledialog.askfloat("Modify Phase", "Enter new phase in degrees:")
        if new_phase_degrees is None:
            return
        new_phase = math.radians(new_phase_degrees)
        if mirror == k:
            phase_mod = new_phase_degrees % 360
            if not (math.isclose(phase_mod, 0, abs_tol=1e-7) or math.isclose(phase_mod, 180, abs_tol=1e-7)):
                messagebox.showwarning(
                    "Modify Phase",
                    "This component is its own symmetric counterpart. For a real reconstructed signal, its phase must be 0 or 180 degrees."
                )
                return
            spectrum[k] = complex(magnitude * math.cos(new_phase), 0.0)
        else:
            updated = complex(magnitude * math.cos(new_phase), magnitude * math.sin(new_phase))
            spectrum[k] = updated
            spectrum[mirror] = updated.conjugate()
    else:
        messagebox.showwarning("Modify Component", "Choose Amplitude or Phase.")
        return
    show_frequency_domain()

def remove_dc_component():
    if frequency_state is None:
        messagebox.showwarning("Remove DC", "Calculate the DFT first.")
        return
    frequency_state["spectrum"][0] = 0j
    show_frequency_domain()
    print("DC component F(0) removed.")

def reconstruct_idft():
    if frequency_state is None:
        messagebox.showwarning("IDFT", "Calculate the DFT first.")
        return
    samples = calculate_idft(frequency_state["spectrum"])
    indices = frequency_state["indices"][:]
    name = frequency_state["source_name"] + " IDFT Reconstruction"
    signals.append({"indices": indices, "samples": samples, "task": 3})
    signal_names.append(name)
    signal_list.insert(tk.END, name)
    signal_list.selection_clear(0, tk.END)
    signal_list.selection_set(tk.END)
    display_selected_signals()
    return indices, samples

# ==================== TASK 4: TIME DOMAIN ====================

# Helper: returns the one selected signal, or None (with a warning) if the selection is wrong
def get_one_selected_signal(title):
    selected = signal_list.curselection()
    if len(selected) != 1:
        messagebox.showwarning(title, "Select exactly one signal.")
        return None
    return signals[selected[0]]

# Helper: adds a result to the signal list (so it can be used by the next operation) and plots it
def add_result_to_list(indices, samples, name, task=4):
    signals.append({"indices": indices[:], "samples": samples[:], "task": task})
    signal_names.append(name)
    signal_list.insert(tk.END, name)
    signal_list.selection_clear(0, tk.END)
    signal_list.selection_set(tk.END)
    show_result(indices, samples, name, task)
    set_status(name + " added to the signal list (" + str(len(samples)) + " samples).", "ok")

# ---- Smoothing: moving average ----
# y(n) = (x(n) + x(n+1) + ... + x(n+W-1)) / W  ->  N - W + 1 output samples, indexed from 0
def moving_average(indices, samples, window):
    result_samples = []
    for start in range(len(samples) - window + 1):
        total = 0
        for offset in range(window):
            total += samples[start + offset]
        result_samples.append(total / window)
    return list(range(len(result_samples))), result_samples

def smoothing():
    signal = get_one_selected_signal("Smoothing")
    if signal is None:
        return
    count = len(signal["samples"])
    window_size = simpledialog.askinteger(
        "Smoothing", f"Number of points in the average (1 to {count}):",
        minvalue=1, maxvalue=count)
    if window_size is None:
        return
    indices, samples = moving_average(signal["indices"], signal["samples"], window_size)
    add_result_to_list(indices, samples, f"Moving Average ({window_size} points)")
    return indices, samples

# ---- Sharpening: first and second derivative ----
# First derivative:  y(n) = x(n) - x(n-1)               (the first sample has no x(n-1), so it is skipped)
def first_derivative(indices, samples):
    result_indices, result_samples = [], []
    for i in range(1, len(samples)):
        result_indices.append(indices[i])
        result_samples.append(samples[i] - samples[i - 1])
    return result_indices, result_samples

# Second derivative: y(n) = x(n+1) - 2x(n) + x(n-1)     (the first and last samples are skipped)
def second_derivative(indices, samples):
    result_indices, result_samples = [], []
    for i in range(1, len(samples) - 1):
        result_indices.append(indices[i])
        result_samples.append(samples[i + 1] - 2 * samples[i] + samples[i - 1])
    return result_indices, result_samples

def sharpening_first_derivative():
    signal = get_one_selected_signal("First Derivative")
    if signal is None:
        return
    if len(signal["samples"]) < 2:
        messagebox.showwarning("First Derivative", "The signal needs at least 2 samples.")
        return
    indices, samples = first_derivative(signal["indices"], signal["samples"])
    add_result_to_list(indices, samples, "First Derivative")
    return indices, samples

def sharpening_second_derivative():
    signal = get_one_selected_signal("Second Derivative")
    if signal is None:
        return
    if len(signal["samples"]) < 3:
        messagebox.showwarning("Second Derivative", "The signal needs at least 3 samples.")
        return
    indices, samples = second_derivative(signal["indices"], signal["samples"])
    add_result_to_list(indices, samples, "Second Derivative")
    return indices, samples

# ---- Delaying / advancing by k steps ----
# Delay by k: y(n) = x(n - k), every index moves k steps to the right
# Advance by k: y(n) = x(n + k), every index moves k steps to the left
# Only the indices change; the sample values stay the same.
def shift_signal(indices, samples, k):
    return [index + k for index in indices], samples[:]

# ---- Folding: y(n) = x(-n) ----
# Every index changes sign, then the list is sorted again so the indices are increasing.
def fold_signal(indices, samples):
    pairs = sorted(zip([-index for index in indices], samples))
    return [pair[0] for pair in pairs], [pair[1] for pair in pairs]

def folding():
    signal = get_one_selected_signal("Folding")
    if signal is None:
        return
    indices, samples = fold_signal(signal["indices"], signal["samples"])
    add_result_to_list(indices, samples, "Folded Signal")
    return indices, samples

# Shared by the four delay/advance buttons (direction = +1 delay, -1 advance)
def shift_with_dialog(title, direction, fold_first):
    signal = get_one_selected_signal(title)
    if signal is None:
        return
    k = simpledialog.askinteger(title, "Enter the number of steps k (0 or more):", minvalue=0)
    if k is None:
        return
    indices, samples = signal["indices"], signal["samples"]
    if fold_first:
        indices, samples = fold_signal(indices, samples)
    indices, samples = shift_signal(indices, samples, direction * k)
    kind = "Delayed" if direction > 0 else "Advanced"
    prefix = "Folded + " if fold_first else ""
    add_result_to_list(indices, samples, f"{prefix}{kind} by {k}")
    return indices, samples

def delay_signal():
    return shift_with_dialog("Delay Signal", 1, False)

def advance_signal():
    return shift_with_dialog("Advance Signal", -1, False)

def delay_folded_signal():
    return shift_with_dialog("Delay Folded Signal", 1, True)

def advance_folded_signal():
    return shift_with_dialog("Advance Folded Signal", -1, True)

# ---- Remove DC component in the time domain: subtract the mean from every sample ----
def remove_dc_time(indices, samples):
    mean = sum(samples) / len(samples)
    return indices[:], [sample - mean for sample in samples]

def remove_dc_time_domain():
    signal = get_one_selected_signal("Remove DC (Time Domain)")
    if signal is None:
        return
    indices, samples = remove_dc_time(signal["indices"], signal["samples"])
    add_result_to_list(indices, samples, "DC Removed (Time Domain)")
    return indices, samples

# ==================== TASK 5: CONVOLUTION ====================

# Direct method: y(n) = sum over k of x1(k) * x2(n - k)
# The result starts at (first index of x1) + (first index of x2) and has N1 + N2 - 1 samples.
def convolve_signals(indices1, samples1, indices2, samples2):
    count = len(samples1) + len(samples2) - 1
    result_samples = [0] * count
    for i in range(len(samples1)):
        for j in range(len(samples2)):
            result_samples[i + j] += samples1[i] * samples2[j]
    start = indices1[0] + indices2[0]
    return list(range(start, start + count)), result_samples

def convolution():
    selected = signal_list.curselection()
    if len(selected) != 2:
        messagebox.showwarning("Convolution", "Select exactly two signals.")
        return
    first = signals[selected[0]]
    second = signals[selected[1]]
    indices, samples = convolve_signals(first["indices"], first["samples"],
                                        second["indices"], second["samples"])
    add_result_to_list(indices, samples, "Convolution Result", 5)
    return indices, samples

# ==================== TASK 6: CORRELATION ====================

# Normalized (circular) cross-correlation of two signals with the same number of samples N:
#   r12(j) = (1/N) * sum over n of x1(n) * x2(n + j)          (x2 is treated as periodic: n + j wraps around)
#   p12(j) = r12(j) / ( (1/N) * sqrt( sum x1(n)^2 * sum x2(n)^2 ) )
# The 1/N factors cancel, so they are left out below. Lags j go from 0 to N - 1.
# Every result is between -1 and 1; autocorrelation at lag 0 is always 1.
def normalized_correlation(samples1, samples2):
    count = len(samples1)
    if count == 0 or count != len(samples2):
        raise ValueError("Both signals must have the same number of samples.")
    energy1 = sum(sample * sample for sample in samples1)
    energy2 = sum(sample * sample for sample in samples2)
    denominator = math.sqrt(energy1 * energy2)
    if denominator == 0:
        raise ValueError("A signal with all samples equal to 0 cannot be normalized.")
    result_samples = []
    for lag in range(count):
        total = 0
        for n in range(count):
            total += samples1[n] * samples2[(n + lag) % count]
        result_samples.append(total / denominator)
    return list(range(count)), result_samples

# Periodic signals of different lengths: append zeros to the shorter one
# so both have the length of the longer one, then correlate as above.
def pad_to_same_length(samples1, samples2):
    count = max(len(samples1), len(samples2))
    return (samples1 + [0] * (count - len(samples1)),
            samples2 + [0] * (count - len(samples2)))

def periodic_normalized_correlation(samples1, samples2):
    padded1, padded2 = pad_to_same_length(samples1, samples2)
    return normalized_correlation(padded1, padded2)

# Time delay analysis: the lag j where |p12(j)| is largest is the delay in samples,
# and the delay in seconds is j * Ts (Ts = sampling period).
# A positive j means signal 2 is delayed (lags) signal 1 by j samples.
def find_time_delay(samples1, samples2, sampling_period):
    lags, correlation = periodic_normalized_correlation(samples1, samples2)
    best = 0
    for j in range(1, len(correlation)):
        if abs(correlation[j]) > abs(correlation[best]):
            best = j
    return lags[best], lags[best] * sampling_period, lags, correlation

# Helper: returns the two selected signals, or None (with a warning) if the selection is wrong
def get_two_selected_signals(title):
    selected = signal_list.curselection()
    if len(selected) != 2:
        messagebox.showwarning(title, "Select exactly two signals.")
        return None
    return signals[selected[0]], signals[selected[1]], selected

def cross_correlation():
    chosen = get_two_selected_signals("Cross-Correlation")
    if chosen is None:
        return
    first, second, selected = chosen
    if len(first["samples"]) != len(second["samples"]):
        messagebox.showwarning("Cross-Correlation",
                               "The two signals have different lengths.\n"
                               "Use 'Periodic Cross-Correlation (different lengths)' instead.")
        return
    try:
        indices, samples = normalized_correlation(first["samples"], second["samples"])
    except ValueError as error:
        messagebox.showerror("Cross-Correlation", str(error))
        return
    name = "Cross-Corr(" + signal_names[selected[0]] + ", " + signal_names[selected[1]] + ")"
    add_result_to_list(indices, samples, name, 6)
    return indices, samples

def auto_correlation():
    signal = get_one_selected_signal("Auto-Correlation")
    if signal is None:
        return
    try:
        indices, samples = normalized_correlation(signal["samples"], signal["samples"])
    except ValueError as error:
        messagebox.showerror("Auto-Correlation", str(error))
        return
    name = "Auto-Corr(" + signal_names[signal_list.curselection()[0]] + ")"
    add_result_to_list(indices, samples, name, 6)
    return indices, samples

def periodic_cross_correlation():
    chosen = get_two_selected_signals("Periodic Cross-Correlation")
    if chosen is None:
        return
    first, second, selected = chosen
    try:
        indices, samples = periodic_normalized_correlation(first["samples"], second["samples"])
    except ValueError as error:
        messagebox.showerror("Periodic Cross-Correlation", str(error))
        return
    name = "Periodic Corr(" + signal_names[selected[0]] + ", " + signal_names[selected[1]] + ")"
    add_result_to_list(indices, samples, name, 6)
    return indices, samples

def time_delay_analysis():
    chosen = get_two_selected_signals("Time Delay Analysis")
    if chosen is None:
        return
    first, second, selected = chosen
    sampling_period = simpledialog.askfloat("Time Delay Analysis",
                                            "Sampling period Ts in seconds (for example 0.01):",
                                            minvalue=0)
    if sampling_period is None:
        return
    if sampling_period <= 0:
        messagebox.showwarning("Time Delay Analysis", "The sampling period must be greater than 0.")
        return
    try:
        lag, delay, indices, samples = find_time_delay(first["samples"], second["samples"],
                                                       sampling_period)
    except ValueError as error:
        messagebox.showerror("Time Delay Analysis", str(error))
        return
    add_result_to_list(indices, samples, "Correlation for Time Delay", 6)
    message = ("Largest |correlation| = " + str(round(samples[lag], 4)) + " at lag j = " + str(lag) +
               "\nDelay = j x Ts = " + str(lag) + " x " + str(sampling_period) + " = " +
               str(round(delay, 6)) + " s")
    set_status("Time delay = " + str(round(delay, 6)) + " s (lag " + str(lag) + ")", "ok")
    messagebox.showinfo("Time Delay Analysis", message)
    return lag, delay

# ==================== TASK 7: FIR FILTERING (WINDOW METHOD) ====================
#
# Steps:
#   1) choose the window from the stop band attenuation (delta s)
#   2) compute N from the window and the normalized transition band, and make it odd (type I)
#   3) move the cut-off frequencies by half the transition band, then divide them by fs
#   4) h(n) = hd(n) * w(n) for n = 0 .. (N-1)/2, and h(-n) = h(n) (the coefficients are symmetric)
#   5) convolve the input signal with h(n)

FILTER_TYPES = ["Low pass", "High pass", "Band pass", "Band stop"]

# Each window: (largest stop band attenuation in dB it can give, factor used in N = factor / delta_f)
WINDOWS = [
    ("Rectangular", 21, 0.9),
    ("Hanning", 44, 3.1),
    ("Hamming", 53, 3.3),
    ("Blackman", 74, 5.5),
]

# Pick the first (weakest) window that still reaches the required attenuation
def choose_window(stop_attenuation):
    for name, max_attenuation, factor in WINDOWS:
        if stop_attenuation <= max_attenuation:
            return name, factor
    raise ValueError("The largest stop band attenuation the window method supports is 74 dB (Blackman).")

# N = factor / (transition band / fs), rounded up, and made odd
def filter_length(factor, transition_band, sampling_frequency):
    delta_f = transition_band / sampling_frequency
    N = math.ceil(round(factor / delta_f, 9))     # round first so 110.0000000001 does not become 111
    if N % 2 == 0:
        N += 1
    return N

# Value of the window at index n (n goes from -(N-1)/2 to (N-1)/2)
def window_value(name, n, N):
    if name == "Rectangular":
        return 1.0
    if name == "Hanning":
        return 0.5 + 0.5 * math.cos(2 * math.pi * n / N)
    if name == "Hamming":
        return 0.54 + 0.46 * math.cos(2 * math.pi * n / N)
    # Blackman
    return (0.42 + 0.5 * math.cos(2 * math.pi * n / (N - 1))
            + 0.08 * math.cos(4 * math.pi * n / (N - 1)))

# Move the edges by half the transition band (away from the band we keep), then normalize by fs
def adjust_frequencies(filter_type, sampling_frequency, transition_band, f1, f2=None):
    half = transition_band / 2
    if filter_type == "Low pass":
        return (f1 + half) / sampling_frequency, None
    if filter_type == "High pass":
        return (f1 - half) / sampling_frequency, None
    if filter_type == "Band pass":
        return (f1 - half) / sampling_frequency, (f2 + half) / sampling_frequency
    # Band stop
    return (f1 + half) / sampling_frequency, (f2 - half) / sampling_frequency

# Ideal low pass at normalized cut-off fc: 2fc * sin(n*wc) / (n*wc), and 2fc at n = 0
def ideal_low_pass(n, fc):
    if n == 0:
        return 2 * fc
    wc = 2 * math.pi * fc
    return 2 * fc * math.sin(n * wc) / (n * wc)

# Ideal (infinite) impulse response hd(n), using normalized frequencies
#   high pass = all pass - low pass   (all pass is 1 at n = 0 and 0 everywhere else)
#   band pass = low pass(f2) - low pass(f1)
#   band stop = all pass - band pass
def ideal_impulse_response(filter_type, n, f1, f2=None):
    all_pass = 1.0 if n == 0 else 0.0
    if filter_type == "Low pass":
        return ideal_low_pass(n, f1)
    if filter_type == "High pass":
        return all_pass - ideal_low_pass(n, f1)
    if filter_type == "Band pass":
        return ideal_low_pass(n, f2) - ideal_low_pass(n, f1)
    # Band stop
    return all_pass - (ideal_low_pass(n, f2) - ideal_low_pass(n, f1))

# Checks the specifications and returns a short error message, or None if they are fine
def check_filter_specs(filter_type, sampling_frequency, stop_attenuation, transition_band, f1, f2=None):
    if filter_type not in FILTER_TYPES:
        return "Unknown filter type."
    if sampling_frequency <= 0 or transition_band <= 0 or stop_attenuation <= 0:
        return "Sampling frequency, attenuation and transition band must be greater than 0."
    if stop_attenuation > 74:
        return "The largest stop band attenuation the window method supports is 74 dB (Blackman)."
    nyquist = sampling_frequency / 2
    if filter_type in ("Band pass", "Band stop"):
        if f2 is None or not (0 < f1 < f2 < nyquist):
            return "Use 0 < f1 < f2 < fs/2."
    elif not (0 < f1 < nyquist):
        return "The cut-off frequency must be between 0 and fs/2."
    adjusted1, adjusted2 = adjust_frequencies(filter_type, sampling_frequency, transition_band, f1, f2)
    edges = [adjusted1] if adjusted2 is None else [adjusted1, adjusted2]
    if any(edge <= 0 or edge >= 0.5 for edge in edges) or (adjusted2 is not None and adjusted1 >= adjusted2):
        return "The transition band is too wide for these cut-off frequencies."
    return None

# Full design: returns the indices -(N-1)/2 .. (N-1)/2, the coefficients h(n), the window name and N
def design_fir_filter(filter_type, sampling_frequency, stop_attenuation, transition_band, f1, f2=None):
    error = check_filter_specs(filter_type, sampling_frequency, stop_attenuation, transition_band, f1, f2)
    if error:
        raise ValueError(error)
    window_name, factor = choose_window(stop_attenuation)
    N = filter_length(factor, transition_band, sampling_frequency)
    fc1, fc2 = adjust_frequencies(filter_type, sampling_frequency, transition_band, f1, f2)
    half = (N - 1) // 2
    # Only n = 0 .. half are computed; the negative side is the mirror image
    right_side = [ideal_impulse_response(filter_type, n, fc1, fc2) * window_value(window_name, n, N)
                  for n in range(half + 1)]
    coefficients = right_side[:0:-1] + right_side     # h(-half) .. h(-1), then h(0) .. h(half)
    indices = list(range(-half, half + 1))
    return indices, coefficients, window_name, N

# Filtering = convolving the input signal with the coefficients (Task 5)
def apply_fir_filter(indices, samples, filter_indices, coefficients):
    return convolve_signals(indices, samples, filter_indices, coefficients)

# Save the coefficients in the same 3-header-line format the framework reads
def save_coefficients(file_name, indices, coefficients):
    with open(file_name, "w") as file:
        file.write("0\n0\n" + str(len(coefficients)) + "\n")
        for index, value in zip(indices, coefficients):
            file.write(str(index) + " " + str(value) + "\n")

# Dialog that asks for the filter type and its specifications. Returns a dict, or None if cancelled.
def ask_filter_specs():
    dialog = tk.Toplevel(window)
    dialog.title("FIR Filter Specifications")
    dialog.configure(bg=T("bg"))
    dialog.resizable(False, False)
    dialog.transient(window)
    frame = ttk.Frame(dialog, padding=12)
    frame.pack(fill=tk.BOTH, expand=True)

    type_var = tk.StringVar(value=FILTER_TYPES[0])
    fields = {}
    labels = {}
    ttk.Label(frame, text="Filter type").grid(row=0, column=0, sticky="w", pady=3)
    ttk.Combobox(frame, textvariable=type_var, values=FILTER_TYPES, state="readonly",
                 width=18).grid(row=0, column=1, pady=3)
    rows = [("fs", "Sampling frequency fs (Hz)"), ("f1", "Cut-off frequency fc (Hz)"),
            ("f2", "f2 (Hz)"), ("attenuation", "Stop band attenuation δs (dB)"),
            ("transition", "Transition band (Hz)")]
    for row, (key, text) in enumerate(rows, start=1):
        labels[key] = ttk.Label(frame, text=text)
        labels[key].grid(row=row, column=0, sticky="w", pady=3)
        fields[key] = ttk.Entry(frame, width=20)
        fields[key].grid(row=row, column=1, pady=3)

    # Band filters need f1 and f2; low and high pass need one cut-off frequency
    def on_type_change(event=None):
        if type_var.get() in ("Band pass", "Band stop"):
            labels["f1"].configure(text="f1 (Hz)")
            fields["f2"].configure(state="normal")
        else:
            labels["f1"].configure(text="Cut-off frequency fc (Hz)")
            fields["f2"].delete(0, tk.END)
            fields["f2"].configure(state="disabled")
    type_var.trace_add("write", lambda *args: on_type_change())
    on_type_change()

    result = {}
    def on_ok():
        try:
            values = {key: float(fields[key].get()) for key in ("fs", "f1", "attenuation", "transition")}
            values["f2"] = float(fields["f2"].get()) if type_var.get() in ("Band pass", "Band stop") else None
        except ValueError:
            messagebox.showwarning("FIR Filter", "Enter a number in every field.", parent=dialog)
            return
        error = check_filter_specs(type_var.get(), values["fs"], values["attenuation"],
                                   values["transition"], values["f1"], values["f2"])
        if error:
            messagebox.showwarning("FIR Filter", error, parent=dialog)
            return
        values["type"] = type_var.get()
        result.update(values)
        dialog.destroy()

    buttons = ttk.Frame(frame)
    buttons.grid(row=len(rows) + 1, column=0, columnspan=2, pady=(10, 0))
    ttk.Button(buttons, text="Design and Filter", command=on_ok).pack(side=tk.LEFT, padx=4)
    ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=4)
    fields["fs"].focus_set()
    dialog.grab_set()
    window.wait_window(dialog)
    return result or None

def fir_filtering():
    signal = get_one_selected_signal("FIR Filtering")
    if signal is None:
        return
    specs = ask_filter_specs()
    if specs is None:
        return
    try:
        filter_indices, coefficients, window_name, N = design_fir_filter(
            specs["type"], specs["fs"], specs["attenuation"], specs["transition"], specs["f1"], specs["f2"])
    except ValueError as error:
        messagebox.showerror("FIR Filtering", str(error))
        return
    indices, samples = apply_fir_filter(signal["indices"], signal["samples"], filter_indices, coefficients)
    name = specs["type"] + " filtered (" + window_name + ", N=" + str(N) + ")"
    add_result_to_list(filter_indices, coefficients, specs["type"] + " coefficients (N=" + str(N) + ")", 7)
    add_result_to_list(indices, samples, name, 7)

    file_name = filedialog.asksaveasfilename(title="Save filter coefficients", defaultextension=".txt",
                                             initialfile=specs["type"].replace(" ", "_") + "_coefficients.txt",
                                             filetypes=[("Text Files", "*.txt")])
    if file_name:
        try:
            save_coefficients(file_name, filter_indices, coefficients)
            set_status(name + " - coefficients saved to " + file_name, "ok")
        except OSError as error:
            messagebox.showerror("FIR Filtering", str(error))
    return indices, samples

# ==================== TASK 4, 5, 6 AND 7 TESTS ====================
def run_task4_tests():
    print("\n===== TASK 4 TESTS: TIME DOMAIN =====")
    try:
        # Smoothing: signal1 with 3 points and signal2 with 5 points
        indices, samples = read_signal_file("resources/task1/inputs/signal1.txt")
        out_indices, out_samples = moving_average(indices, samples, 3)
        compare_test_signal("Moving Average (3 points)", out_indices, out_samples,
                            "resources/task4/moving_average/OutMovAvgTest1.txt")
        indices, samples = read_signal_file("resources/task1/inputs/signal2.txt")
        out_indices, out_samples = moving_average(indices, samples, 5)
        compare_test_signal("Moving Average (5 points)", out_indices, out_samples,
                            "resources/task4/moving_average/OutMovAvgTest2.txt")

        # Sharpening: for the ramp 1, 2, ..., 100 the first derivative is all 1s and the second is all 0s
        ramp = [float(value) for value in range(1, 101)]
        ramp_indices = list(range(len(ramp)))
        compare_test_values("First Derivative", first_derivative(ramp_indices, ramp)[1], [1] * 99, 0.01)
        compare_test_values("Second Derivative", second_derivative(ramp_indices, ramp)[1], [0] * 98, 0.01)

        # Folding, delaying and advancing a folded signal (instructor test function)
        indices, samples = read_signal_file("resources/task4/shift_fold/input_fold.txt")
        out_indices, out_samples = fold_signal(indices, samples)
        Shift_Fold_Signal("resources/task4/shift_fold/Output_fold.txt", out_indices, out_samples)
        out_indices, out_samples = shift_signal(*fold_signal(indices, samples), 500)
        Shift_Fold_Signal("resources/task4/shift_fold/Output_ShifFoldedby500.txt", out_indices, out_samples)
        out_indices, out_samples = shift_signal(*fold_signal(indices, samples), -500)
        Shift_Fold_Signal("resources/task4/shift_fold/Output_ShiftFoldedby-500.txt", out_indices, out_samples)

        # Remove DC in the time domain: same reference files as the frequency-domain version
        indices, samples = read_signal_file("resources/Task3/Remove DC component/DC_component_input.txt")
        out_indices, out_samples = remove_dc_time(indices, samples)
        compare_test_signal("Remove DC (Time Domain)", out_indices, out_samples,
                            "resources/Task3/Remove DC component/DC_component_output.txt", 0.001)
    except (OSError, ValueError, IndexError) as error:
        print("Task 4 tests could not be completed:", error)
    print("===== TASK 4 TESTS FINISHED =====")

def run_task5_tests():
    print("\n===== TASK 5 TESTS: CONVOLUTION =====")
    try:
        indices1, samples1 = read_signal_file("resources/task5/Input_conv_Sig1.txt")
        indices2, samples2 = read_signal_file("resources/task5/Input_conv_Sig2.txt")
        out_indices, out_samples = convolve_signals(indices1, samples1, indices2, samples2)
        ConvTest(out_indices, out_samples)
    except (OSError, ValueError, IndexError) as error:
        print("Task 5 tests could not be completed:", error)
    print("===== TASK 5 TESTS FINISHED =====")

def run_task6_tests():
    print("\n===== TASK 6 TESTS: CORRELATION =====")
    try:
        import numpy as np
        x1 = [2.0, 1.0, 0.0, 0.0, 3.0]
        x2 = [3.0, 2.0, 1.0, 1.0, 5.0]

        # Autocorrelation: lag 0 must be exactly 1
        lags, auto = normalized_correlation(x1, x1)
        compare_test_values("Auto-Correlation (lag 0 = 1)", [auto[0]], [1.0])

        # Cross-correlation compared with an independent FFT-based calculation
        lags, cross = normalized_correlation(x1, x2)
        fft_result = np.real(np.fft.ifft(np.conj(np.fft.fft(x1)) * np.fft.fft(x2)))
        fft_result = fft_result / math.sqrt(sum(v * v for v in x1) * sum(v * v for v in x2))
        compare_test_values("Cross-Correlation (vs FFT method)", cross, list(fft_result))

        # Periodic signals of different lengths: [1, 2, 3, 4] with [1, 1] (padded to [1, 1, 0, 0])
        # Worked by hand: [3, 5, 7, 5] / sqrt(30 * 2)
        lags, periodic = periodic_normalized_correlation([1.0, 2.0, 3.0, 4.0], [1.0, 1.0])
        expected = [value / math.sqrt(60) for value in (3, 5, 7, 5)]
        compare_test_values("Periodic Correlation (different lengths)", periodic, expected)

        # Time delay: signal 2 is signal 1 delayed by 4 samples, Ts = 0.01 s -> delay 0.04 s
        base = [math.sin(2 * math.pi * n / 20) + 0.5 * math.cos(2 * math.pi * 3 * n / 20) for n in range(20)]
        delayed = [base[(n - 4) % 20] for n in range(20)]
        lag, delay, lags, values = find_time_delay(base, delayed, 0.01)
        compare_test_values("Time Delay Analysis (expected 0.04 s)", [lag, delay], [4, 0.04])
    except (OSError, ValueError, IndexError, ImportError) as error:
        print("Task 6 tests could not be completed:", error)
    print("===== TASK 6 TESTS FINISHED =====")

# Gain of a symmetric filter at normalized frequency f: h(0) + 2 * sum of h(n) * cos(2*pi*f*n)
def fir_gain(indices, coefficients, f):
    return abs(sum(h * math.cos(2 * math.pi * f * n) for n, h in zip(indices, coefficients)))

def run_task7_tests():
    print("\n===== TASK 7 TESTS: FIR FILTERING =====")
    try:
        # Worked example: fs 8000, fc 1500, 50 dB, TB 500 -> Hamming, N = 3.3 / 0.0625 = 52.8 -> 53,
        # fc' = (1500 + 250) / 8000 = 0.21875
        indices, h, window_name, N = design_fir_filter("Low pass", 8000, 50, 500, 1500)
        compare_test_values("Low pass: Hamming chosen and N = 53", [window_name == "Hamming", N], [True, 53])
        compare_test_values("Low pass: h(0), h(1), h(2), h(3)", h[26:30],
                            [0.4375, 0.31119, 0.06012, -0.08568], 0.0001)
        compare_test_values("Low pass: indices -26 .. 26", [indices[0], indices[-1]], [-26, 26])

        # Window choice and N for each attenuation range (fs 1000, TB 50 -> delta f = 0.05)
        expected = [(20, "Rectangular", 19), (40, "Hanning", 63), (50, "Hamming", 67), (60, "Blackman", 111)]
        for attenuation, name, length in expected:
            indices, h, window_name, N = design_fir_filter("Low pass", 1000, attenuation, 50, 200)
            compare_test_values(f"{attenuation} dB: {name}, N = {length}",
                                [window_name == name, N], [True, length])

        # Every filter type: odd N, symmetric coefficients, and the frequency response meets the specs
        # (gain close to 1 in the pass band, below 10^(-delta s / 20) in the stop band)
        cases = [
            ("Low pass", 8000, 50, 500, 1500, None, [(0, 1500)], [(2000, 4000)]),
            ("High pass", 8000, 70, 500, 1500, None, [(1500, 4000)], [(0, 1000)]),
            ("Band pass", 1000, 60, 50, 150, 250, [(150, 250)], [(0, 100), (300, 500)]),
            ("Band stop", 1000, 60, 20, 150, 250, [(0, 150), (250, 500)], [(170, 230)]),
        ]
        for filter_type, fs, attenuation, tb, f1, f2, pass_bands, stop_bands in cases:
            indices, h, window_name, N = design_fir_filter(filter_type, fs, attenuation, tb, f1, f2)
            symmetric = all(abs(h[i] - h[-1 - i]) < 1e-12 for i in range(len(h)))
            compare_test_values(f"{filter_type}: N odd and coefficients symmetric",
                                [N % 2 == 1, symmetric, len(h) == N], [True, True, True])
            limit = 10 ** (-attenuation / 20)
            pass_gains = [fir_gain(indices, h, f / fs) for low, high in pass_bands
                          for f in [low + (high - low) * step / 50 for step in range(51)]]
            stop_gains = [fir_gain(indices, h, f / fs) for low, high in stop_bands
                          for f in [low + (high - low) * step / 50 for step in range(51)]]
            compare_test_values(f"{filter_type}: pass band gain close to 1",
                                [max(abs(g - 1) for g in pass_gains) < 0.02], [True])
            compare_test_values(f"{filter_type}: stop band attenuation >= {attenuation} dB",
                                [max(stop_gains) <= limit], [True])

        # Filtering a signal: a slow and a fast sine through a low pass keeps only the slow one
        fs = 1000
        slow = [math.sin(2 * math.pi * 20 * n / fs) for n in range(400)]
        mixed = [slow[n] + math.sin(2 * math.pi * 300 * n / fs) for n in range(400)]
        f_indices, h, window_name, N = design_fir_filter("Low pass", fs, 50, 50, 50)
        out_indices, out_samples = apply_fir_filter(list(range(400)), mixed, f_indices, h)
        half = (N - 1) // 2
        # Compare away from the edges, where the filter fully overlaps the signal
        middle = [out_samples[n + half] for n in range(N, 400 - N)]
        compare_test_values("Filtering removes the 300 Hz component",
                            middle, [slow[n] for n in range(N, 400 - N)], 0.01)
        compare_test_values("Filtered signal length = N1 + N - 1", [len(out_samples)], [400 + N - 1])
    except (OSError, ValueError, IndexError) as error:
        print("Task 7 tests could not be completed:", error)
    print("===== TASK 7 TESTS FINISHED =====")

# ==================== TESTING ====================

def run_tests():
    print("\n===== TASK 1 TESTS =====")
    s1i, s1 = read_signal_file("resources/task1/inputs/signal1.txt")
    s2i, s2 = read_signal_file("resources/task1/inputs/signal2.txt")
    s3i, s3 = read_signal_file("resources/task1/inputs/signal3.txt")
    old_signals = signals[:]
    signals.clear()
    signals.extend([
        {"indices": s1i, "samples": s1},
        {"indices": s2i, "samples": s2},
        {"indices": s3i, "samples": s3}
    ])

    indices, samples = add_signals([0, 1])
    AddSignalSamplesAreEqual("Signal1.txt", "Signal2.txt", indices, samples,
        "resources/task1/outputs/Signal1+signal2.txt")
    indices, samples = add_signals([0, 2])
    AddSignalSamplesAreEqual("Signal1.txt", "Signal3.txt", indices, samples,
        "resources/task1/outputs/signal1+signal3.txt")
    indices, samples = multiply_signal(s1i, s1, 5)
    MultiplySignalByConst(5, indices, samples,
        "resources/task1/outputs/MultiplySignalByConstant-Signal1 - by 5.txt")
    indices, samples = multiply_signal(s2i, s2, 10)
    MultiplySignalByConst(10, indices, samples,
        "resources/task1/outputs/MultiplySignalByConstant-signal2 - by 10.txt")

    print("\n===== TASK 2 TESTS =====")
    indices, samples = subtract_signals([0, 1])
    SignalSamplesAreEqual("Subtraction", "resources/task2/outputs/signal1-signal2.txt", indices, samples)
    indices, samples = subtract_signals([0, 2])
    SignalSamplesAreEqual("Subtraction", "resources/task2/outputs/signal1-signal3.txt", indices, samples)
    indices, samples = square_signal(s1i, s1)
    SignalSamplesAreEqual("Squaring", "resources/task2/outputs/Output squaring signal 1.txt", indices, samples)
    indices, samples = normalize_signal(s1i, s1, "-1 to 1")
    SignalSamplesAreEqual("Normalization", "resources/task2/outputs/normalize of signal 1 (from -1 to 1)-- output.txt", indices, samples)
    indices, samples = normalize_signal(s2i, s2, "0 to 1")
    SignalSamplesAreEqual("Normalization", "resources/task2/outputs/normlize signal 2 (from 0 to 1 )-- output.txt", indices, samples)
    indices, samples = accumulate_signal(s1i, s1)
    SignalSamplesAreEqual("Accumulation", "resources/task2/outputs/output accumulation for signal1.txt", indices, samples)

    print("\n===== QUANTIZATION TESTS =====")
    qi, qs = read_signal_file("resources/task2/inputs/Quan1_input.txt")
    interval, encoded, quantized, errors = quantize_signal(qi, qs, 8)
    QuantizationTest1("resources/task2/outputs/Quan1_Out.txt", encoded, quantized)
    qi, qs = read_signal_file("resources/task2/inputs/Quan2_input.txt")
    interval, encoded, quantized, errors = quantize_signal(qi, qs, 4)
    QuantizationTest2("resources/task2/outputs/Quan2_Out.txt", interval, encoded, quantized, errors)

    # Task 3 DFT, IDFT and Remove DC reference tests
    run_task3_tests()

    # Task 4 (time domain) and Task 5 (convolution) reference tests
    run_task4_tests()
    run_task5_tests()

    # Task 6 (correlation) tests
    run_task6_tests()

    # Task 7 (FIR filtering) tests
    run_task7_tests()

    signals.clear()
    signals.extend(old_signals)
    print("\n===== TESTS FINISHED =====")

# ==================== MAIN PROGRAM (GUI) ====================

# Status bar helper: shows a short message at the bottom. kind is "info", "ok" (green) or "error" (red).
def set_status(text, kind="info"):
    status_var.set(text)
    status_bar.configure(foreground=T(kind))

# Called when the user clicks a signal in the list
def on_signal_select(event=None):
    display_selected_signals()
    set_status(str(len(signal_list.curselection())) + " signal(s) selected.")

# Save the selected signal in the same 3-header-line format the framework reads
def save_selected_signal():
    selected = signal_list.curselection()
    if len(selected) != 1:
        messagebox.showwarning("Save Signal", "Select exactly one signal to save.")
        return
    signal = signals[selected[0]]
    file_name = filedialog.asksaveasfilename(defaultextension=".txt",
                                             filetypes=[("Text Files", "*.txt")])
    if not file_name:
        return
    try:
        with open(file_name, "w") as file:
            file.write("0\n0\n" + str(len(signal["samples"])) + "\n")
            for i in range(len(signal["samples"])):
                file.write(str(signal["indices"][i]) + " " + str(signal["samples"][i]) + "\n")
    except OSError as error:
        messagebox.showerror("Save Signal", str(error))
        set_status("Could not save the signal.", "error")
        return
    set_status("Saved " + signal_names[selected[0]] + " to " + file_name, "ok")

# ---------- Test report window: runs a test function and shows PASS / FAIL in color ----------
def show_test_report(title, text):
    report = tk.Toplevel(window)
    report.title(title)
    report.geometry("780x560")
    report.configure(bg=T("bg"))
    kinds = []
    passed = failed = 0
    for line in text.splitlines():
        low = line.lower().strip()
        if "passed successfully" in low:
            kinds.append("pass")
            passed += 1
        elif low.startswith("expected:"):
            kinds.append("fail")
        elif "failed" in low or "wrong" in low or "mismatch" in low or "could not be completed" in low:
            kinds.append("fail")
            failed += 1
        elif line.startswith("====="):
            kinds.append("head")
        else:
            kinds.append("plain")
    if failed == 0 and passed > 0:
        summary, summary_kind = "ALL TESTS PASSED  (" + str(passed) + ")", "ok"
    elif passed == 0 and failed == 0:
        summary, summary_kind = "No test results were produced", "error"
    else:
        summary, summary_kind = str(passed) + " passed, " + str(failed) + " failed", "error"
    tk.Label(report, text=summary, bg=T("bg"), fg=T(summary_kind),
             font=("Consolas", 16, "bold"), pady=10).pack(fill=tk.X)
    body = tk.Frame(report, bg=T("bg"))
    body.pack(fill=tk.BOTH, expand=True, padx=10)
    output = tk.Text(body, bg=T("entry"), fg=T("fg"), font=("Consolas", 10), wrap="word",
                     relief="flat", padx=10, pady=10, highlightthickness=1,
                     highlightbackground=T("grid"))
    bar = ttk.Scrollbar(body, orient=tk.VERTICAL, command=output.yview)
    output.configure(yscrollcommand=bar.set)
    bar.pack(side=tk.RIGHT, fill=tk.Y)
    output.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    output.tag_configure("pass", foreground=T("ok"))
    output.tag_configure("fail", foreground=T("error"))
    output.tag_configure("head", foreground=T("info"), font=("Consolas", 10, "bold"))
    output.tag_configure("plain", foreground=T("muted"))
    for line, kind in zip(text.splitlines(), kinds):
        output.insert(tk.END, line + "\n", kind)
    output.configure(state="disabled")
    ttk.Button(report, text="Close", command=report.destroy).pack(pady=8)
    set_status(summary, summary_kind)

def run_with_report(title, runner):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        try:
            runner()
        except Exception as error:
            print("Test run stopped with an error:", error)
    text = buffer.getvalue()
    print(text, end="")
    show_test_report(title, text)

def run_all_tests_report():
    run_with_report("All Tests", run_tests)

# ---------- Theme: ttk widgets (buttons, frames, tabs, tables) ----------
def apply_ttk_theme():
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure(".", background=T("bg"), foreground=T("fg"), fieldbackground=T("entry"),
                    bordercolor=T("grid"), troughcolor=T("panel"), focuscolor=T("bg"))
    style.configure("TFrame", background=T("bg"))
    style.configure("TLabel", background=T("bg"), foreground=T("fg"))
    style.configure("Status.TLabel", background=T("panel"), foreground=T("fg"))
    style.configure("TLabelframe", background=T("bg"), bordercolor=T("grid"))
    style.configure("TLabelframe.Label", background=T("bg"), foreground=T("muted"))
    style.configure("TNotebook", background=T("bg"), bordercolor=T("grid"))
    style.configure("TNotebook.Tab", background=T("panel"), foreground=T("muted"), padding=(12, 5))
    style.map("TNotebook.Tab", background=[("selected", T("panel2"))],
              foreground=[("selected", T("fg"))])
    style.configure("TScrollbar", background=T("panel2"), troughcolor=T("panel"),
                    bordercolor=T("grid"), arrowcolor=T("fg"))
    style.configure("Treeview", background=T("entry"), fieldbackground=T("entry"),
                    foreground=T("fg"), bordercolor=T("grid"))
    style.configure("Treeview.Heading", background=T("panel2"), foreground=T("fg"))
    style.map("Treeview", background=[("selected", T("select"))])
    style.configure("TButton", background=T("panel2"), foreground=T("fg"),
                    bordercolor=T("grid"), padding=6)
    style.map("TButton", background=[("active", T("select"))])
    # One button style and one group-border style per task, each in the task's accent color
    for task in range(1, 8):
        accent = task_color(task)
        button_style = "Task" + str(task) + ".TButton"
        style.configure(button_style, background=accent, foreground=T("btn_text"),
                        bordercolor=accent, lightcolor=accent, darkcolor=accent,
                        padding=6, font=("Segoe UI", 9, "bold"))
        style.map(button_style, background=[("active", lighten(accent, 0.25)),
                                            ("pressed", lighten(accent, 0.4))])
        group_style = "Task" + str(task) + ".TLabelframe"
        style.configure(group_style, background=T("bg"), bordercolor=accent,
                        lightcolor=accent, darkcolor=accent)
        style.configure(group_style + ".Label", background=T("bg"), foreground=accent,
                        font=("Segoe UI", 10, "bold"))

# ---------- Theme: classic tk widgets (window, list, menus, header) ----------
def apply_widget_colors():
    window.configure(bg=T("bg"))
    signal_list.configure(bg=T("entry"), fg=T("fg"), selectbackground=T("select"),
                          selectforeground=T("fg"), highlightbackground=T("grid"),
                          highlightcolor=T("grid"))
    for menu in all_menus:
        menu.configure(bg=T("panel"), fg=T("fg"), activebackground=T("select"),
                       activeforeground=T("fg"))
    header_frame.configure(bg=T("bg"))
    title_label.configure(bg=T("bg"), fg=task_color(1))
    for task, chip in task_chips.items():
        chip.configure(bg=task_color(task), fg=T("btn_text"))
    for task, segment in accent_segments.items():
        segment.configure(bg=task_color(task))
    status_bar.configure(foreground=T("info"))
    canvas.get_tk_widget().configure(bg=T("bg"))
    try:
        toolbar.configure(background=T("panel"))
        for child in toolbar.winfo_children():
            for option in ("background", "foreground"):
                try:
                    child.configure(**{option: T("panel") if option == "background" else T("fg")})
                except tk.TclError:
                    pass
    except tk.TclError:
        pass

# Helper: creates one button of a task inside a group of the side panel
def make_button(parent, text, command, task):
    button = ttk.Button(parent, text=text, command=command, style="Task" + str(task) + ".TButton")
    button.pack(fill=tk.X, pady=2)
    return button

# Helper: creates the colored group box of a task
def make_group(parent, text, task, top_space=0):
    group = ttk.LabelFrame(parent, text=text, padding=6, style="Task" + str(task) + ".TLabelframe")
    group.pack(fill=tk.X, pady=(top_space, 0))
    return group

window = tk.Tk()
window.title("Signal Processing Framework")
window.geometry("1280x820")
window.minsize(1000, 680)

# ---------- Menu bar ----------
menu_bar = tk.Menu(window)

file_menu = tk.Menu(menu_bar, tearoff=0)
file_menu.add_command(label="Load Signal", command=read_signal, accelerator="Ctrl+O")
file_menu.add_command(label="Save Selected Signal", command=save_selected_signal, accelerator="Ctrl+S")
file_menu.add_command(label="Clear All Signals", command=clear_signals)
file_menu.add_separator()
file_menu.add_command(label="Exit", command=window.destroy)
menu_bar.add_cascade(label="File", menu=file_menu)

# Tasks 1 and 2
arithmetic_menu = tk.Menu(menu_bar, tearoff=0)
arithmetic_menu.add_command(label="Addition", command=addition)
arithmetic_menu.add_command(label="Multiplication", command=multiplication)
arithmetic_menu.add_command(label="Subtraction", command=subtraction)
arithmetic_menu.add_command(label="Squaring", command=squaring)
arithmetic_menu.add_command(label="Normalization", command=normalization)
arithmetic_menu.add_command(label="Accumulation", command=accumulation)
arithmetic_menu.add_command(label="Quantization", command=quantization)
menu_bar.add_cascade(label="Arithmetic Operations", menu=arithmetic_menu)

# Task 3
frequency_menu = tk.Menu(menu_bar, tearoff=0)
frequency_menu.add_command(label="Calculate DFT", command=run_dft)
frequency_menu.add_command(label="Modify Component Amplitude / Phase", command=modify_frequency_component)
frequency_menu.add_command(label="Remove DC Component", command=remove_dc_component)
frequency_menu.add_command(label="Reconstruct Signal (IDFT)", command=reconstruct_idft)
menu_bar.add_cascade(label="Frequency Domain", menu=frequency_menu)

# Task 4
time_menu = tk.Menu(menu_bar, tearoff=0)
time_menu.add_command(label="Smoothing (Moving Average)", command=smoothing)
sharpening_menu = tk.Menu(time_menu, tearoff=0)
sharpening_menu.add_command(label="First Derivative", command=sharpening_first_derivative)
sharpening_menu.add_command(label="Second Derivative", command=sharpening_second_derivative)
time_menu.add_cascade(label="Sharpening", menu=sharpening_menu)
time_menu.add_separator()
time_menu.add_command(label="Delay by k", command=delay_signal)
time_menu.add_command(label="Advance by k", command=advance_signal)
time_menu.add_command(label="Fold", command=folding)
time_menu.add_command(label="Delay Folded Signal by k", command=delay_folded_signal)
time_menu.add_command(label="Advance Folded Signal by k", command=advance_folded_signal)
time_menu.add_separator()
time_menu.add_command(label="Remove DC Component", command=remove_dc_time_domain)
time_menu.add_separator()
time_menu.add_command(label="Filtering (FIR Filter)", command=fir_filtering)
menu_bar.add_cascade(label="Time Domain", menu=time_menu)

# Task 5
convolution_menu = tk.Menu(menu_bar, tearoff=0)
convolution_menu.add_command(label="Convolve Two Signals", command=convolution)
menu_bar.add_cascade(label="Convolution", menu=convolution_menu)

# Task 6
correlation_menu = tk.Menu(menu_bar, tearoff=0)
correlation_menu.add_command(label="Cross-Correlation (two signals)", command=cross_correlation)
correlation_menu.add_command(label="Auto-Correlation (one signal)", command=auto_correlation)
correlation_menu.add_command(label="Periodic Cross-Correlation (different lengths)",
                             command=periodic_cross_correlation)
correlation_menu.add_separator()
correlation_menu.add_command(label="Time Delay Analysis", command=time_delay_analysis)
menu_bar.add_cascade(label="Correlation", menu=correlation_menu)

# Tests: each one opens a colored PASS / FAIL report (the text is also printed in the console)
test_menu = tk.Menu(menu_bar, tearoff=0)
test_menu.add_command(label="Run Tests", command=run_all_tests_report)
test_menu.add_command(label="Run Task 3 Tests", command=lambda: run_with_report("Task 3 Tests", run_task3_tests))
test_menu.add_command(label="Run Task 4 Tests", command=lambda: run_with_report("Task 4 Tests", run_task4_tests))
test_menu.add_command(label="Run Task 5 Tests", command=lambda: run_with_report("Task 5 Tests", run_task5_tests))
test_menu.add_command(label="Run Task 6 Tests", command=lambda: run_with_report("Task 6 Tests", run_task6_tests))
test_menu.add_command(label="Run Task 7 Tests", command=lambda: run_with_report("Task 7 Tests", run_task7_tests))
menu_bar.add_cascade(label="Testing", menu=test_menu)

window.config(menu=menu_bar)
all_menus = [menu_bar, file_menu, arithmetic_menu, frequency_menu, time_menu,
             sharpening_menu, convolution_menu, correlation_menu, test_menu]
window.bind("<Control-o>", lambda event: read_signal())
window.bind("<Control-s>", lambda event: save_selected_signal())

# ---------- Header: title and task color key ----------
header_frame = tk.Frame(window)
header_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=(8, 4))
title_label = tk.Label(header_frame, text="SIGNAL PROCESSING FRAMEWORK", font=("Consolas", 15, "bold"))
title_label.pack(side=tk.LEFT)
task_chips = {}
for task in range(7, 0, -1):
    chip = tk.Label(header_frame, text=" " + str(task) + " " + TASK_NAMES[task] + " ",
                    font=("Segoe UI", 8, "bold"))
    chip.pack(side=tk.RIGHT, padx=2)
    task_chips[task] = chip

# Thin rainbow bar: one segment per task color
accent_bar = tk.Frame(window, height=3)
accent_bar.pack(side=tk.TOP, fill=tk.X)
accent_segments = {}
for task in range(1, 8):
    segment = tk.Frame(accent_bar, height=3)
    segment.pack(side=tk.LEFT, fill=tk.X, expand=True)
    accent_segments[task] = segment

# ---------- Status bar (bottom) ----------
status_var = tk.StringVar(value="Ready. Load a signal to begin.")
status_bar = ttk.Label(window, textvariable=status_var, style="Status.TLabel", anchor="w", padding=(8, 3))
status_bar.pack(side=tk.BOTTOM, fill=tk.X)

# ---------- Side panel (left): signal list + buttons grouped by task ----------
side_panel = ttk.Frame(window, padding=8)
side_panel.pack(side=tk.LEFT, fill=tk.Y)

list_group = ttk.LabelFrame(side_panel, text="Signals (Ctrl/Shift+click selects several)", padding=6)
list_group.pack(fill=tk.X)
signal_list = tk.Listbox(list_group, height=7, width=34, selectmode=tk.EXTENDED,
                         exportselection=False, relief="flat", borderwidth=0, highlightthickness=1)
list_scroll = ttk.Scrollbar(list_group, orient=tk.VERTICAL, command=signal_list.yview)
signal_list.configure(yscrollcommand=list_scroll.set)
signal_list.pack(side=tk.LEFT, fill=tk.X, expand=True)
list_scroll.pack(side=tk.RIGHT, fill=tk.Y)
signal_list.bind("<<ListboxSelect>>", on_signal_select)

file_group = ttk.Frame(side_panel)
file_group.pack(fill=tk.X, pady=(6, 0))
ttk.Button(file_group, text="Load Signal", command=read_signal).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))
ttk.Button(file_group, text="Save Signal", command=save_selected_signal).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=3)
ttk.Button(file_group, text="Clear All", command=clear_signals).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(3, 0))

# One tab per group of tasks keeps the panel short
tabs = ttk.Notebook(side_panel)
tabs.pack(fill=tk.BOTH, expand=True, pady=(8, 0))

# --- Tab 1: Tasks 1 and 2 ---
tab_basic = ttk.Frame(tabs, padding=6)
tabs.add(tab_basic, text="Tasks 1-2")
group = make_group(tab_basic, "Task 1: Basic Operations", 1)
make_button(group, "Addition", addition, 1)
make_button(group, "Multiplication (constant)", multiplication, 1)
group = make_group(tab_basic, "Task 2: Additional Operations", 2, 8)
make_button(group, "Subtraction", subtraction, 2)
make_button(group, "Squaring", squaring, 2)
make_button(group, "Normalization", normalization, 2)
make_button(group, "Accumulation", accumulation, 2)
make_button(group, "Quantization", quantization, 2)

# --- Tab 2: Task 3 ---
tab_frequency = ttk.Frame(tabs, padding=6)
tabs.add(tab_frequency, text="Task 3")
group = make_group(tab_frequency, "Task 3: Frequency Domain", 3)
make_button(group, "Calculate DFT", run_dft, 3)
make_button(group, "Modify Amplitude / Phase", modify_frequency_component, 3)
make_button(group, "Remove DC (Frequency)", remove_dc_component, 3)
make_button(group, "Reconstruct Signal (IDFT)", reconstruct_idft, 3)

# --- Tab 3: Tasks 4 and 5 ---
tab_time = ttk.Frame(tabs, padding=6)
tabs.add(tab_time, text="Tasks 4-5")
group = make_group(tab_time, "Task 4: Time Domain", 4)
make_button(group, "Smoothing (Moving Average)", smoothing, 4)
make_button(group, "First Derivative", sharpening_first_derivative, 4)
make_button(group, "Second Derivative", sharpening_second_derivative, 4)
make_button(group, "Delay by k", delay_signal, 4)
make_button(group, "Advance by k", advance_signal, 4)
make_button(group, "Fold", folding, 4)
make_button(group, "Delay Folded by k", delay_folded_signal, 4)
make_button(group, "Advance Folded by k", advance_folded_signal, 4)
make_button(group, "Remove DC (Time Domain)", remove_dc_time_domain, 4)
group = make_group(tab_time, "Task 5: Convolution", 5, 8)
make_button(group, "Convolve Two Signals", convolution, 5)

# --- Tab 4: Task 6 ---
tab_correlation = ttk.Frame(tabs, padding=6)
tabs.add(tab_correlation, text="Task 6")
group = make_group(tab_correlation, "Task 6: Correlation", 6)
make_button(group, "Cross-Correlation", cross_correlation, 6)
make_button(group, "Auto-Correlation", auto_correlation, 6)
make_button(group, "Periodic Correlation (diff. lengths)", periodic_cross_correlation, 6)
make_button(group, "Time Delay Analysis", time_delay_analysis, 6)

# --- Tab 5: Task 7 ---
tab_filtering = ttk.Frame(tabs, padding=6)
tabs.add(tab_filtering, text="Task 7")
group = make_group(tab_filtering, "Task 7: Filtering", 7)
make_button(group, "FIR Filter (Low / High / Band)", fir_filtering, 7)

# Tests button below the tabs
ttk.Button(side_panel, text="Run All Tests", command=run_all_tests_report).pack(fill=tk.X, pady=(8, 0))

# ---------- Plot area (right) with the matplotlib zoom/pan toolbar ----------
plot_panel = ttk.Frame(window)
plot_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
figure, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6))
ax1.set_title("Continuous Representation")
ax2.set_title("Discrete Representation")
figure.tight_layout(h_pad=3)
canvas = FigureCanvasTkAgg(figure, master=plot_panel)
toolbar = NavigationToolbar2Tk(canvas, plot_panel)
toolbar.update()
canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

# Apply the light theme to every widget and to the empty plots
apply_ttk_theme()
apply_widget_colors()
style_plot()
canvas.draw()

window.mainloop()