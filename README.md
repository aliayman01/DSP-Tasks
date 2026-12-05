# Signal Processing Framework

A Python-based signal processing framework developed for DSP lab tasks. The project loads discrete signals from text files, displays continuous-style and discrete representations, performs signal operations, and compares calculated results against instructor-provided reference outputs.

## Features

### Task 1 — Basic Operations
- Load signal samples from `.txt` files.
- Display one or more signals in continuous-style and discrete (stem) representations.
- Add two or more signals sample by sample.
- Multiply a signal by a constant to amplify or reduce its amplitude.
- Invert a signal by multiplying it by `-1`.

### Task 2 — Additional Operations
- Subtract two signals.
- Square every sample in a signal.
- Normalize samples to either `[0, 1]` or `[-1, 1]`.
- Accumulate a signal using a running sum.
- Quantize samples using a specified number of levels or bits.
- Calculate quantization interval indices, binary encodings, quantized values, and quantization errors.

### Task 7 — FIR Filtering (Time Domain menu)
- Design low pass, high pass, band pass and band stop FIR filters with the window method.
- Specifications: sampling frequency, cut-off frequency (f1 and f2 for band filters), stop band attenuation and transition band.
- The window (rectangular, Hanning, Hamming or Blackman) is chosen from the attenuation, and N is computed from the window and the transition band and made odd.
- Cut-off frequencies are shifted by half the transition band and normalized by the sampling frequency.
- The symmetric coefficients are convolved with the selected signal, the result is plotted, and the coefficients are saved to a text file.

## Technologies
- Python
- Tkinter for the desktop interface
- Matplotlib for plotting

## Project Structure

```text
DSP-Tasks/
├── signal_processing_framework.py
├── test.py
├── QuanTest1.py
├── QuanTest2.py
├── requirements.txt
└── resources/
    ├── task1/
    │   ├── inputs/
    │   └── outputs/
    └── task2/
        ├── inputs/
        └── outputs/
```

The `resources` folders contain the signal input files and expected outputs used by the tests. Keep the folder names and reference filenames unchanged because the testing code uses these paths.

## Installation

1. Install Python 3.
2. Clone or download this repository.
3. Open a terminal in the project directory.
4. Install the required packages:

   ```bash
   python -m pip install -r requirements.txt
   ```

On Windows, Tkinter is usually included with the standard Python installation.

## Run the Application

Run this command from the project root:

```bash
python signal_processing_framework.py
```

## Using the Framework

1. Load a signal from a `.txt` file.
2. Select the signal or signals needed for an operation.
3. Choose an operation from **Arithmetic Operations**.
4. For multiplication, enter the constant. Use `-1` to invert the signal.
5. For normalization, enter `-1 to 1` or `0 to 1`.
6. For quantization, enter the number of levels or a bit count, such as `4` levels or `3 bits`.
7. Choose **Testing → Run Tests** to run the included reference comparisons. Results appear in the terminal or PyCharm Run console.

## Signal File Format

The provided signal files contain three header lines followed by rows with an index and sample value. For example:

```text
0
0
1001
0 1000
1 1001
2 1002
```

The reader skips the first three lines, then reads each remaining data row as:

```text
index sample
```

Addition and subtraction require the signals' indices to match.

## Testing

The project uses instructor-provided comparison functions in `test.py`, `QuanTest1.py`, and `QuanTest2.py`. They compare calculated arrays with expected output files under `resources/task1/outputs/` and `resources/task2/outputs/`.

Run the application and choose **Testing → Run Tests**. A passing message for each case indicates that the calculated values match the supplied reference output within the test's tolerance.

## Notes

- Run the program from the project root so paths to `resources/` resolve correctly.
- Keep all input files, expected outputs, and testing scripts in their original locations.
- The continuous-style plots connect sample points for visualization; the discrete plots show individual samples.

## Task 4 - Time Domain (menu: Time Domain)

- Smoothing: moving average with a user-chosen number of points.
- Sharpening: first derivative `y(n) = x(n) - x(n-1)` and second derivative `y(n) = x(n+1) - 2x(n) + x(n-1)`.
- Delay or advance a signal by `k` steps.
- Fold a signal, and delay or advance a folded signal.
- Remove the DC component in the time domain (subtract the mean).

## Task 5 - Convolution (menu: Convolution)

- Select exactly two signals and choose **Convolve Two Signals**.

## Task 6 - Correlation (menu: Correlation)

- **Cross-Correlation**: select two signals with the same length to get their normalized cross-correlation `p12(j)`, for lags `j = 0 ... N-1`.
- **Auto-Correlation**: select one signal to get its normalized autocorrelation. The value at lag 0 is always 1.
- **Periodic Cross-Correlation (different lengths)**: select two periodic signals. The shorter one is padded with zeros to the longer length before correlating.
- **Time Delay Analysis**: select two periodic signals and enter the sampling period `Ts`. The lag `j` with the largest `|p12(j)|` is the delay in samples, and the delay in seconds is `j x Ts`. A positive `j` means the second signal lags the first.

The normalized correlation is

```text
p12(j) = sum x1(n) * x2(n + j)  /  sqrt( sum x1(n)^2 * sum x2(n)^2 )
```

where `n + j` wraps around (circular / periodic correlation), so every value is between -1 and 1.

Every result is added to the signal list, so it can be used as the input of the next operation.
Use **File > Save Selected Signal** to save any signal in the framework's text format.

## Testing

**Testing > Run Tests** runs the reference comparisons for Tasks 1 to 6.
Tasks 3, 4, 5 and 6 can also be run separately from the Testing menu.
Task 6 is checked against hand-worked values and an independent FFT-based calculation.
Reference files for Tasks 4 and 5 are in `resources/task4` and `resources/task5`.
