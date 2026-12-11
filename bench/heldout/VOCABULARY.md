# Atlas vocabulary for annotators

Use these ids in the label columns. Each list is separated by `;`. If the right answer needs something
that is not listed here, that is useful information: label it as the guide says and write the real
function names in `true_apis`.

## Concepts (`gold_concepts`)

- `c.correlation`: **Association between two variables**. Quantify how strongly two variables vary together.
- `c.curve_fitting`: **Model fitting / parameter estimation**. Estimate parameters of a (possibly nonlinear) model from observed data.
- `c.dominant_frequency`: **Dominant frequency estimation**. Find the frequency of the strongest periodic component in sampled data (spectral analysis + peak picking).
- `c.eigen`: **Eigenvalue problem**. Compute eigenvalues (and eigenvectors) of a square matrix.
- `c.interpolation_1d`: **1-D interpolation**. Estimate values between known data points with a function that passes through them.
- `c.least_squares`: **Linear least squares**. Minimise ||A x - b|| for an overdetermined (more rows than columns) system.
- `c.linear_programming`: **Linear programming**. Optimise a linear objective subject to linear equality and inequality constraints.
- `c.linear_system`: **Solving a square linear system**. Find x such that A x = b for a square coefficient matrix A.
- `c.lowpass_filtering`: **Low-pass filtering**. Attenuate frequency content above a cutoff while keeping lower frequencies.
- `c.minimization`: **Minimising a function**. Find parameter values that minimise a scalar objective (cost) function.
- `c.peak_detection`: **Peak detection**. Locate local maxima (peaks) in a 1-D signal.
- `c.psd_estimation`: **Power spectral density estimation**. Estimate how signal power is distributed over frequency.
- `c.resampling`: **Sample-rate conversion**. Change the sampling rate of a signal (downsampling, upsampling, rational ratios).
- `c.root_finding`: **Root finding**. Find where a function (or system of functions) equals zero.
- `c.time_delay`: **Time-delay estimation**. Estimate the lag at which two signals best align.

## Functions (`acceptable_apis`, `negative_apis`)

- `arm_biquad_cascade_df1_f32` (CMSIS-DSP): Biquad cascade IIR filter (Direct Form I) for Cortex-M, processes one block per call with persistent state.
- `arm_fir_f32` (CMSIS-DSP): FIR filter for Cortex-M, processes one block per call with persistent state.
- `arm_rfft_fast_f32` (CMSIS-DSP): Floating-point real FFT for Cortex-M; output packs DC and Nyquist real parts in the first two words.
- `numpy.corrcoef` (numpy): Pearson product-moment correlation coefficients (no significance test).
- `numpy.fft.rfft` (numpy): One-dimensional discrete Fourier transform of real input; returns the non-negative frequency terms.
- `numpy.interp` (numpy): One-dimensional piecewise linear interpolation; xp must be increasing (not checked).
- `numpy.linalg.eig` (numpy): Compute the eigenvalues and right eigenvectors of a square array.
- `numpy.linalg.eigh` (numpy): Eigenvalues and eigenvectors of a complex Hermitian or real symmetric matrix.
- `numpy.linalg.inv` (numpy): Compute the (multiplicative) inverse of a matrix.
- `numpy.linalg.lstsq` (numpy): Return the least-squares solution to a linear matrix equation (SVD-based, handles rank deficiency).
- `numpy.linalg.solve` (numpy): Solve a linear matrix equation, or system of linear scalar equations (LAPACK gesv, LU with partial pivoting).
- `python:slice-step` (python): Keep every q-th sample by slicing (no filtering).
- `scipy.fft.rfft` (scipy): Discrete Fourier transform of real input (SciPy's pocketfft backend, optional multithreading).
- `scipy.interpolate.Akima1DInterpolator` (scipy): Akima interpolator: C1 piecewise cubic that reduces (but does not prevent) overshoot.
- `scipy.interpolate.CubicSpline` (scipy): Piecewise cubic interpolator, twice continuously differentiable.
- `scipy.interpolate.PchipInterpolator` (scipy): PCHIP 1-D monotonic cubic interpolation (shape preserving, C1).
- `scipy.linalg.cho_solve` (scipy): Solve A x = b given the Cholesky factorization of A.
- `scipy.linalg.lstsq` (scipy): Compute least-squares solution to equation Ax = b (LAPACK gelsd/gelsy/gelss).
- `scipy.linalg.solve` (scipy): Solve the equation a @ x = b; assume_a can exploit symmetric/positive-definite structure.
- `scipy.optimize.bisect` (scipy): Find a root of a scalar function within an interval using bisection (slow but certain).
- `scipy.optimize.brentq` (scipy): Find a root of a scalar function in a bracketing interval [a, b] using Brent's method.
- `scipy.optimize.curve_fit` (scipy): Use non-linear least squares to fit a function to data; returns optimal parameters and their estimated covariance.
- `scipy.optimize.differential_evolution` (scipy): Stochastic population-based global search; requires finite bounds; supports constraints.
- `scipy.optimize.dual_annealing` (scipy): Generalised simulated annealing with local search; requires finite bounds.
- `scipy.optimize.fsolve` (scipy): Find the roots of a system of nonlinear equations (MINPACK hybrd).
- `scipy.optimize.least_squares` (scipy): Solve a nonlinear least-squares problem with bounds; robust loss functions (soft_l1, huber, cauchy) reduce outlier influence.
- `scipy.optimize.linprog` (scipy): Linear programming: minimise a linear objective subject to linear equality and inequality constraints (HiGHS).
- `scipy.optimize.minimize[BFGS]` (scipy): Quasi-Newton BFGS; unconstrained; gradients by jac or finite differences.
- `scipy.optimize.minimize[L-BFGS-B]` (scipy): Limited-memory BFGS with simple bound constraints.
- `scipy.optimize.minimize[Nelder-Mead]` (scipy): Derivative-free downhill simplex; supports bounds.
- `scipy.optimize.minimize[Powell]` (scipy): Derivative-free conjugate direction method; supports bounds.
- `scipy.optimize.minimize[SLSQP]` (scipy): Sequential least squares programming: bounds, equality and inequality constraints.
- `scipy.optimize.newton` (scipy): Find a zero of a scalar function using Newton-Raphson (or secant / Halley).
- `scipy.optimize.root` (scipy): Find a root of a vector function (several methods: hybr, lm, krylov, ...).
- `scipy.signal.argrelextrema` (scipy): Calculate the relative extrema of data by comparing each point with its neighbours.
- `scipy.signal.correlate` (scipy): Cross-correlate two N-dimensional arrays (direct or FFT method).
- `scipy.signal.decimate` (scipy): Downsample the signal after applying an anti-aliasing filter (integer factor q; zero-phase by default).
- `scipy.signal.find_peaks` (scipy): Find peaks inside a signal based on peak properties such as height, distance and prominence.
- `scipy.signal.lfilter` (scipy): Filter data along one dimension with an IIR or FIR filter (a=1 for FIR); zi carries state between blocks.
- `scipy.signal.lombscargle` (scipy): Lomb-Scargle periodogram for unevenly sampled data, evaluated at given angular frequencies.
- `scipy.signal.periodogram` (scipy): Estimate power spectral density using a periodogram; returns sample frequencies and the PSD.
- `scipy.signal.resample` (scipy): Resample to num samples using the Fourier method (assumes the signal is periodic).
- `scipy.signal.resample_poly` (scipy): Resample by a rational factor up/down using polyphase filtering (includes a low-pass FIR).
- `scipy.signal.sosfilt` (scipy): Filter data along one dimension using cascaded second-order sections; zi carries state between blocks.
- `scipy.signal.sosfiltfilt` (scipy): A forward-backward digital filter using cascaded second-order sections (zero phase).
- `scipy.signal.welch` (scipy): Estimate power spectral density using Welch's method: average periodograms of overlapping windowed segments.
- `scipy.sparse.linalg.cg` (scipy): Use Conjugate Gradient iteration to solve Ax = b (A symmetric positive definite).
- `scipy.sparse.linalg.eigs` (scipy): Find k eigenvalues and eigenvectors of a square matrix (ARPACK Arnoldi).
- `scipy.sparse.linalg.eigsh` (scipy): Find k eigenvalues and eigenvectors of a real symmetric or Hermitian matrix (ARPACK Lanczos).
- `scipy.sparse.linalg.gmres` (scipy): Use Generalized Minimal RESidual iteration to solve Ax = b (general square A).
- `scipy.sparse.linalg.lsqr` (scipy): Find the least-squares solution to a large, sparse, linear system of equations (iterative).
- `scipy.sparse.linalg.spsolve` (scipy): Solve the sparse linear system Ax=b with a sparse direct (LU) solver.
- `scipy.stats.kendalltau` (scipy): Kendall's tau rank correlation and p-value.
- `scipy.stats.pearsonr` (scipy): Pearson correlation coefficient and p-value for testing non-correlation.
- `scipy.stats.spearmanr` (scipy): Spearman rank-order correlation coefficient and p-value.

## Facts (`facts`, written `name=true` or `name=false`)

- `constraints_linear`: All constraints are linear.
- `full_column_rank`: The matrix has linearly independent columns.
- `has_bounds`: Variables have lower/upper bounds.
- `has_general_constraints`: There are equality/inequality constraints beyond simple bounds.
- `large_scale`: The problem is large enough that dense O(n^2) memory is impractical.
- `matrix_nonsingular`: The square matrix is invertible.
- `matrix_sparse`: The matrix is stored sparsely (mostly zeros).
- `matrix_spd`: The matrix is symmetric positive definite.
- `matrix_square`: The coefficient matrix is square.
- `matrix_symmetric`: The matrix is symmetric (Hermitian).
- `non_convex`: The objective is non-convex (may have several local minima).
- `objective_differentiable`: The objective (or model) is differentiable.
- `objective_linear`: The objective is linear.
- `offline_data`: The whole signal is available before processing (not a live stream).
- `outliers_present`: The data contains outliers.
- `periodic_signal`: The signal can be treated as one period of a periodic signal.
- `real_input`: Input samples are real-valued.
- `sampling_rate_known`: The sampling rate of the signal is known.
- `sign_change_bracket`: An interval [a, b] with f(a) and f(b) of opposite sign is known.
- `sorted_x`: Sample x-coordinates are strictly increasing.
- `system_of_equations`: Several coupled equations in several unknowns.
- `uniform_sampling`: Samples are taken at uniform time intervals.

## Requirements (`requirements`)

- `all_eigenpairs`: Every eigenvalue (and eigenvector) is required, not a few.
- `anti_aliasing`: Rate change suppresses content above the new Nyquist frequency.
- `c2_continuous`: Interpolant has a continuous second derivative.
- `causal`: Output at time n depends only on inputs up to time n.
- `convergence_guaranteed`: Method is guaranteed to converge under its stated preconditions.
- `exact_solution`: Direct method: result exact up to rounding, not an iterate stopped at a tolerance.
- `fine_frequency_resolution`: Resolves closely spaced frequencies (bin width fs/N of the full record).
- `global_optimum`: Result is guaranteed to be the global optimum.
- `handles_bounds`: Method enforces simple bounds on variables.
- `handles_constraints`: Method enforces general equality/inequality constraints.
- `handles_systems`: Method solves coupled multi-variable systems.
- `linear_phase`: Phase is linear in frequency: a pure delay, no phase distortion of the waveform.
- `low_variance_spectrum`: Spectral estimate with reduced variance (averaged).
- `mcu_deployable`: Every runtime step can run on an Arm Cortex-M microcontroller.
- `memory_scalable`: Memory does not grow like a dense n x n matrix.
- `monotonic_association`: Measures any monotonic (not only linear) association.
- `numerically_stable`: Avoids avoidable loss of accuracy (e.g. explicit inverses, squared condition numbers).
- `p_value`: Provides a significance test (p-value).
- `parameter_uncertainty`: Provides uncertainty (covariance) of fitted parameters.
- `prominence_filtering`: Peaks can be filtered by prominence/height/distance.
- `robust_to_outliers`: Result is much less sensitive to a few outlying values.
- `shape_preserving`: Interpolant does not overshoot; monotone data stays monotone.
- `streaming`: Can process the input block by block, carrying state between blocks.
- `zero_phase`: No phase shift at any frequency (no time delay).
