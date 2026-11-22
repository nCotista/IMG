# Mathematical Formulas, Filter Masks, and Algorithms (Chapters 2–7)

## 1. Digital Image Fundamentals (Chapter 2)
- **Image Formation Model:** $f(x, y) = i(x, y) r(x, y)$, where $0 < i(x, y) < \infty$ (illumination) and $0 < r(x, y) < 1$ (reflectance or transmissivity).
- **Quantization & Storage:**
  - Gray levels: $L = 2^k$, shifted to $[0, L-1]$.
  - Storage bits: $b = M \times N \times k$.
  - Insufficient $k$ in smooth regions causes **false contouring** (visible at $k \le 4$, i.e., $\le 16$ levels).
- **Resampling & Interpolation:**
  - **Subsampling / Shrinking:** Row-column deletion (integer factor) or grid interpolation (non-integer).
  - **Pixel Replication / Nearest Neighbor:** Assigns closest grid pixel; fast, causes checkerboard artifacts at high zoom.
  - **Linear Interpolation:** $f(p) = \frac{x_2 - x}{x_2 - x_1} f(q_1) + \frac{x - x_1}{x_2 - x_1} f(q_2)$.
  - **Bilinear Interpolation:** Uses 4 nearest neighbors $Q_{11}, Q_{12}, Q_{21}, Q_{22}$:
    $$f(x,y) = a x + b y + c x y + d$$
    where (in local normalized $[0,1]^2$ coordinates): $d = f(0,0)$, $a = f(1,0) - f(0,0)$, $b = f(0,1) - f(0,0)$, $c = f(0,0) - f(1,0) - f(0,1) + f(1,1)$.
- **Pixel Relationships:**
  - $N_4(p) = \{(x+1,y), (x-1,y), (x,y+1), (x,y-1)\}$
  - $N_D(p) = \{(x+1,y+1), (x+1,y-1), (x-1,y+1), (x-1,y-1)\}$
  - $N_8(p) = N_4(p) \cup N_D(p)$
  - **Adjacency:** Pixels $p, q$ with values in set $V$ are 4-adjacent if $q \in N_4(p)$, or 8-adjacent if $q \in N_8(p)$.
  - **Region ($R$):** Connected component. **Boundary:** Pixels in $R$ with $\ge 1$ neighbor outside $R$ (closed path). **Edge:** Local intensity discontinuity where derivative exceeds threshold.

---

## 2. Image Enhancement in the Spatial Domain (Chapter 3)
- **General Operator:** $g(x,y) = T[f(x,y)]$.
- **Point Transformations:**
  - **Negative:** $s = L - 1 - r$
  - **Log:** $s = c \log(1 + r)$ (expands dark values, compresses bright values)
  - **Power-Law (Gamma):** $s = c r^\gamma$
  - **Contrast Stretching:** Piecewise-linear mapping through control points $(r_1, s_1), (r_2, s_2)$. Thresholding when $r_1 = r_2 = m$.
  - **Gray-Level Slicing:** (1) Set $[A, B] \to \text{high}$, else $\text{low}$; or (2) Set $[A, B] \to \text{high}$, preserve background elsewhere.
  - **Bit-Plane Slicing:** Decompose 8-bit image into planes $0$ (LSB) through $7$ (MSB, equivalent to thresholding at 128).
- **Histogram Processing:**
  - Normalized histogram: $p_r(r_k) = n_k / (MN)$.
  - **Histogram Equalization:** $s_k = T(r_k) = (L - 1) \sum_{j=0}^{k} p_r(r_j)$.
  - **Histogram Matching (Specification):** Compute equalized $s_k = T(r_k)$, target $G(z_q)$, map $s_k$ to closest $G(z_q)$.
  - **Local Histogram Processing:** Apply equalization/specification inside sliding $m \times n$ neighborhood (e.g., $3\times 3$ or $7\times 7$).
- **Arithmetic & Logic Operations:**
  - Logic `AND`, `OR`, `NOT` (masking).
  - **Subtraction:** $g(x,y) = f(x,y) - h(x,y)$ (mask-mode radiography). Scale via $255 \cdot (g - \min(g)) / (\max(g) - \min(g))$.
  - **Image Averaging:** $\bar{g}(x,y) = \frac{1}{K} \sum_{i=1}^K g_i(x,y)$ reduces additive uncorrelated noise variance by factor $1/K$.
- **Spatial Filtering (Convolution / Correlation):**
  - $g(x,y) = \sum_{s=-a}^a \sum_{t=-b}^b w(s,t) f(x+s, y+t)$.
  - **Smoothing Linear Filters:** Box mask $\frac{1}{9}\mathbf{1}_{3\times 3}$ or weighted Gaussian-like $\frac{1}{16}[1,2,1; 2,4,2; 1,2,1]$.
  - **Sharpening Second Derivative (Laplacian):**
    - 4-neighbor mask: $[0, 1, 0; 1, -4, 1; 0, 1, 0]$; 8-neighbor isotropic ($45^\circ$): $[1, 1, 1; 1, -8, 1; 1, 1, 1]$.
    - Enhancement: $g(x,y) = f(x,y) + c [\nabla^2 f(x,y)]$ ($c = -1$ for negative center, $c = +1$ for positive center).
  - **Unsharp Masking & High-Boost Filtering:**
    - Mask $g_{\text{mask}}(x,y) = f(x,y) - \bar{f}(x,y)$ (where $\bar{f}$ is smoothed image).
    - $g(x,y) = f(x,y) + k \cdot g_{\text{mask}}(x,y)$ ($k=1$ unsharp masking; $k>1$ high-boost; equivalent to $A f(x,y) - \bar{f}(x,y)$ with $A \ge 1$).
  - **Combined Spatial Enhancement Pipeline (e.g. Bone Scan Fig. 3.46):**
    1. Laplacian of original $f$, 2. Sharpen $f - \nabla^2 f$, 3. Sobel gradient $|\nabla f|$, 4. Smooth Sobel gradient ($5\times 5$ average), 5. Multiply Laplacian $\times$ smoothed Sobel (masking noise in flat areas), 6. Add product to original $f$, 7. Power-law ($\gamma$) transform to expand dynamic range.

---

## 3. Image Enhancement in the Frequency Domain (Chapter 4)
- **2-D DFT & Inverse DFT:**
  $$F(u,v) = \frac{1}{MN} \sum_{x=0}^{M-1} \sum_{y=0}^{N-1} f(x,y) e^{-j 2\pi (ux/M + vy/N)}, \quad f(x,y) = \sum_{u=0}^{M-1} \sum_{v=0}^{N-1} F(u,v) e^{j 2\pi (ux/M + vy/N)}$$
  - Spectrum: $|F(u,v)| = [R^2(u,v) + I^2(u,v)]^{1/2}$; Phase: $\phi(u,v) = \arctan(I/R)$; Power: $P(u,v) = |F(u,v)|^2$.
  - DC average value: $F(0,0) = \bar{f}(x,y)$.
  - **6-Step Frequency Filtering:** (1) Multiply $f(x,y)$ by $(-1)^{x+y}$, (2) 2-D DFT $\to F(u,v)$, (3) Multiply $G(u,v) = H(u,v)F(u,v)$, (4) IDFT, (5) Take real part, (6) Multiply by $(-1)^{x+y}$.
  - Distance from center: $D(u,v) = [(u - M/2)^2 + (v - N/2)^2]^{1/2}$.
  - **Zero Padding:** Pad to $P \ge A + C - 1$, $Q \ge B + D - 1$ to avoid wraparound error from implied periodicity.
- **Lowpass (Smoothing) Filters:**
  - **Ideal (ILPF):** $H(u,v) = 1$ if $D(u,v) \le D_0$ else $0$ (severe ringing).
  - **Butterworth (BLPF):** $H(u,v) = \frac{1}{1 + [D(u,v)/D_0]^{2n}}$ (smooth transition; ringing grows only at high order $n$).
  - **Gaussian (GLPF):** $H(u,v) = e^{-D^2(u,v) / (2 D_0^2)}$ (no ringing).
- **Highpass (Sharpening) Filters:** $H_{hp}(u,v) = 1 - H_{lp}(u,v)$
  - **IHPF:** $0$ if $D \le D_0$ else $1$.
  - **BHPF:** $H(u,v) = \frac{1}{1 + [D_0 / D(u,v)]^{2n}}$.
  - **GHPF:** $H(u,v) = 1 - e^{-D^2(u,v) / (2 D_0^2)}$.
  - **High-Frequency Emphasis:** $H_{hfe}(u,v) = a + b H_{hp}(u,v)$ ($a \ge 0, b > a$), often followed by histogram equalization.
  - **Frequency Laplacian:** $H(u,v) = -[(u - M/2)^2 + (v - N/2)^2]$.
- **Homomorphic Filtering:**
  - $\ln f(x,y) = \ln i(x,y) + \ln r(x,y) \xrightarrow{\text{DFT}} Z(u,v) \xrightarrow{\times H(u,v)} S(u,v) \xrightarrow{\text{IDFT}} s(x,y) \xrightarrow{\exp} g(x,y)$.
  - Radial filter: $H(u,v) = (\gamma_H - \gamma_L)[1 - e^{-c (D^2(u,v)/D_0^2)}] + \gamma_L$ with $\gamma_L < 1$ (attenuate low-freq illumination) and $\gamma_H > 1$ (boost high-freq reflectance).

---

## 4. Image Restoration (Chapter 5)
- **Degradation Model:** $g(x,y) = h(x,y) * f(x,y) + \eta(x,y) \iff G(u,v) = H(u,v)F(u,v) + N(u,v)$.
- **Noise Probability Density Functions (PDFs):**
  1. **Gaussian:** $p(z) = \frac{1}{\sqrt{2\pi}\sigma} e^{-(z-\mu)^2 / (2\sigma^2)}$
  2. **Rayleigh:** $p(z) = \frac{2}{b}(z-a) e^{-(z-a)^2/b}$ for $z \ge a$, else $0$ ($\mu = a + \sqrt{\pi b / 4}$, $\sigma^2 = \frac{b(4-\pi)}{4}$)
  3. **Erlang (Gamma):** $p(z) = \frac{a^b z^{b-1}}{(b-1)!} e^{-az}$ for $z \ge 0$ ($\mu = b/a, \sigma^2 = b/a^2$)
  4. **Exponential:** $p(z) = a e^{-az}$ for $z \ge 0$ ($b=1$ Erlang; $\mu = 1/a, \sigma^2 = 1/a^2$)
  5. **Uniform:** $p(z) = \frac{1}{b-a}$ for $a \le z \le b$, else $0$ ($\mu = \frac{a+b}{2}, \sigma^2 = \frac{(b-a)^2}{12}$)
  6. **Impulse (Salt-and-Pepper):** $p(z) = P_a$ for $z=a$ (pepper), $P_b$ for $z=b$ (salt), $0$ otherwise.
  - **Noise Parameter Estimation:** Extract flat strip $S$, compute $\mu = \sum_{z_i \in S} z_i p(z_i)$ and $\sigma^2 = \sum_{z_i \in S} (z_i - \mu)^2 p(z_i)$.
- **Spatial Noise-Only Filters ($S_{xy}$ of size $m \times n$):**
  - **Arithmetic Mean:** $\hat{f}(x,y) = \frac{1}{mn} \sum g(s,t)$ (Gaussian/Uniform noise).
  - **Geometric Mean:** $\hat{f}(x,y) = [\prod g(s,t)]^{1/(mn)}$ (loses less detail than arithmetic; fails on 0/pepper).
  - **Harmonic Mean:** $\hat{f}(x,y) = \frac{mn}{\sum 1/g(s,t)}$ (good for salt & Gaussian; fails on pepper).
  - **Contraharmonic Mean:** $\hat{f}(x,y) = \frac{\sum g(s,t)^{Q+1}}{\sum g(s,t)^Q}$ ($Q > 0$ removes pepper, $Q < 0$ removes salt).
  - **Order-Statistic Filters:**
    - **Median:** $\text{median}\{g(s,t)\}$ (bipolar salt & pepper).
    - **Max / Min:** $\max\{g(s,t)\}$ (removes pepper) / $\min\{g(s,t)\}$ (removes salt).
    - **Midpoint:** $\frac{1}{2}[\max\{g(s,t)\} + \min\{g(s,t)\}]$ (Gaussian/Uniform).
    - **Alpha-Trimmed Mean:** Delete $d/2$ lowest and $d/2$ highest values, average remaining $mn - d$: $\hat{f}(x,y) = \frac{1}{mn - d} \sum g_r(s,t)$ (mixed Gaussian + salt-and-pepper).
  - **Adaptive Spatial Filters:**
    - **Adaptive Local Noise Reduction:** $\hat{f}(x,y) = g(x,y) - \frac{\sigma_\eta^2}{\sigma_L^2}[g(x,y) - m_L]$ (clamp $\sigma_\eta^2 / \sigma_L^2 \le 1$).
    - **Adaptive Median Filter:**
      - *Level A:* $A_1 = z_{\text{med}} - z_{\min}, A_2 = z_{\text{med}} - z_{\max}$. If $A_1 > 0$ and $A_2 < 0$, go to Level B; else increase window size $\le S_{\max}$ and repeat Level A (if $> S_{\max}$, output $z_{xy}$ or $z_{\text{med}}$).
      - *Level B:* $B_1 = z_{xy} - z_{\min}, B_2 = z_{xy} - z_{\max}$. If $B_1 > 0$ and $B_2 < 0$, output $z_{xy}$; else output $z_{\text{med}}$.
- **Periodic Noise Frequency Filters:**
  - **Bandreject (Ideal / Butterworth / Gaussian):** Attenuate ring of width $W$ at radius $D_0$; e.g., Butterworth $H(u,v) = \frac{1}{1 + [\frac{D(u,v)W}{D^2(u,v) - D_0^2}]^{2n}}$.
  - **Bandpass:** $H_{bp}(u,v) = 1 - H_{br}(u,v)$ (isolates noise pattern).
  - **Notch Reject:** Reject symmetric pairs $(u_0, v_0)$ and $(-u_0, -v_0)$ around center.
- **Degradation Models & Linear Restoration:**
  - **Atmospheric Turbulence:** $H(u,v) = e^{-k(u^2 + v^2)^{5/6}}$.
  - **Planar Motion Blur:** $H(u,v) = \frac{T}{\pi(ua + vb)} \sin[\pi(ua + vb)] e^{-j\pi(ua + vb)}$.
  - **Direct / Constrained Inverse Filtering:** $\hat{F}(u,v) = G(u,v)/H(u,v)$ when $|H(u,v)| \ge d$ (or radially within $D_0$), else keep $G(u,v)$ or $0$.
  - **Wiener (MMSE) Filtering:**
    $$\hat{F}(u,v) = \left[ \frac{1}{H(u,v)} \frac{|H(u,v)|^2}{|H(u,v)|^2 + K} \right] G(u,v), \quad K \approx \frac{S_\eta(u,v)}{S_f(u,v)}$$

---

## 5. Color Image Processing (Chapter 6)
- **Color Conversions (Normalized $R,G,B \in [0,1]$):**
  - **RGB $\to$ CMY:** $[C, M, Y]^T = [1, 1, 1]^T - [R, G, B]^T$.
  - **RGB $\to$ HSI (Geometric Model):**
    - $\theta = \arccos \left\{ \frac{\frac{1}{2}[(R-G) + (R-B)]}{[(R-G)^2 + (R-B)(G-B)]^{1/2} + \epsilon} \right\}$
    - $H = \theta$ if $B \le G$, else $360^\circ - \theta$ (normalize by $/360^\circ$ for $[0,1]$).
    - $S = 1 - \frac{3}{R+G+B} \min(R,G,B)$, $I = \frac{1}{3}(R+G+B)$.
  - **HSI $\to$ RGB (Sector Equations):**
    - *RG ($0^\circ \le H < 120^\circ$):* $B = I(1-S)$, $R = I\left[1 + \frac{S\cos H}{\cos(60^\circ - H)}\right]$, $G = 3I - (R+B)$.
    - *GB ($120^\circ \le H < 240^\circ$):* $H' = H - 120^\circ$, $R = I(1-S)$, $G = I\left[1 + \frac{S\cos H'}{\cos(60^\circ - H')}\right]$, $B = 3I - (R+G)$.
    - *BR ($240^\circ \le H < 360^\circ$):* $H' = H - 240^\circ$, $G = I(1-S)$, $B = I\left[1 + \frac{S\cos H'}{\cos(60^\circ - H')}\right]$, $R = 3I - (G+B)$.
  - *(Alternative HSV-like Hexcone Equations on slides 32–36 also supported in toolkit).*
- **Pseudo-Color Processing:**
  - **Intensity Slicing:** Partition $[0, L-1]$ by planes $l_1, \dots, l_k$ and map intervals to distinct RGB colors.
  - **Gray-to-Color Transformations:** Apply 3 phase/frequency-shifted functions $f_R(x,y), f_G(x,y), f_B(x,y)$ (e.g. sinusoids) or combine multi-spectral monochrome bands (e.g. Near-IR into R channel).
- **Full-Color Transformations & Spatial Filtering:**
  - **Color Complement:** $s_i = 1 - r_i$ in RGB (or $H \leftarrow (H + 0.5) \bmod 1, I \leftarrow 1 - I$ in HSI).
  - **Color Slicing:**
    - *Cube ($W$):* $s_i = 0.5$ if $\max_j |r_j - a_j| > W/2$ else $r_i$.
    - *Sphere ($R_0$):* $s_i = 0.5$ if $\sum_{j=1}^3 (r_j - a_j)^2 > R_0^2$ else $r_i$.
  - **Color Smoothing & Sharpening:** Either process $R, G, B$ channels independently as vector $\bar{c}(x,y)$ / $\nabla^2 c(x,y)$, OR smooth/sharpen only $I$ in HSI to avoid hue shifts.
- **Color Segmentation:**
  - **HSI Space:** Threshold $S$ (e.g. $> 0.1 \max(S)$) as binary mask $M_S$, multiply $F = H \cdot M_S$, threshold $F$ for target hue range.
  - **RGB Vector Space:** Segment pixels where Euclidean distance $D(z, a) = \|z - a\|_2 \le D_0$ (sphere) or bounding box $|z_i - a_i| \le W_i/2$.

---

## 6. Image Segmentation (Chapter 7)
- **Thresholding:**
  - **Single:** $\text{label}(x,y) = 1$ if $I(x,y) > T$ else $0$.
  - **Double:** $\text{label}(x,y) = 1$ if $T_1 < I(x,y) < T_2$ else $0$.
  - **Otsu's Method:** Maximize between-class variance across all candidate thresholds $T$:
    $$\sigma_B^2(T) = \omega_0(T)(\mu_0(T) - \mu_T)^2 + \omega_1(T)(\mu_1(T) - \mu_T)^2 = \omega_0 \omega_1 (\mu_0 - \mu_1)^2$$
  - **Adaptive Thresholding:** Subdivide image into blocks; if block variance is low, use global threshold, else compute local threshold (e.g. Otsu or $(\min + \max)/2$). Subdivide further if illumination gradient remains non-uniform.
- **Region-Based Segmentation:**
  - **Region Growing (Bottom-Up):** Start from seeds (e.g. $I = 255$), iteratively append 8-connected neighbors satisfying $|I(x,y) - I_{\text{seed}}| < T$; merge touching regions.
  - **Region Splitting and Merging (Top-Down Quadtree):**
    - Split quadrant $R_i$ into 4 subquadrants if homogeneity predicate $P(R_i)$ is False (e.g., fewer than 80% of pixels satisfy $|z_j - m_i| \le 2\sigma_i$ or $\sigma_i > \sigma_{\max}$).
    - Merge adjacent regions $R_i, R_k$ if $P(R_i \cup R_k)$ is True.
- **Edge Detection:**
  - **Discrete Derivatives:** Backward $f(x)-f(x-1)$, Forward $f(x+1)-f(x)$, Central $\frac{f(x+1)-f(x-1)}{2}$.
  - **Gradient Magnitude & Direction:** $|\nabla f| = \sqrt{f_x^2 + f_y^2}$ (or $|f_x|+|f_y|$, $\max(|f_x|,|f_y|)$); $\alpha = \arctan(f_y / f_x)$.
  - **First-Derivative Masks:**
    - *Prewitt:* $G_x = [-1,0,1; -1,0,1; -1,0,1]$, $G_y = [-1,-1,-1; 0,0,0; 1,1,1]$.
    - *Sobel:* $G_x = [-1,0,1; -2,0,2; -1,0,1]$, $G_y = [-1,-2,-1; 0,0,0; 1,2,1]$.
    - *Roberts Cross-Gradient:* $G_{NW} = [1,0,0; 0,-1,0; 0,0,0]$, $G_{SE} = [0,1,0; -1,0,0; 0,0,0]$.
  - **Second-Derivative (Laplacian & Zero Crossing):**
    - Masks: $[0,1,0; 1,-4,1; 0,1,0]$, $[1,1,1; 1,-8,1; 1,1,1]$, $[-2,1,-2; 1,4,1; -2,1,-2]$, or parameterized $\frac{1}{\alpha+1}[\alpha, 1-\alpha, \alpha; 1-\alpha, -4, 1-\alpha; \alpha, 1-\alpha, \alpha]$.
    - Locate edges at **zero crossings** (sign changes across orthogonal/opposite neighbors exceeding a slope threshold).
  - **Canny Edge Detector:**
    1. Convolve with 1-D Gaussian $g$ and derivative of Gaussian $dg = (-x/\sigma^2) e^{-x^2/(2\sigma^2)}$ along $x$ and $y$ to get $I_1, I_2$, magnitude $I_e = \sqrt{I_1^2 + I_2^2}$, and angle $I_g = \arctan(I_1/I_2)$.
    2. **Non-Maximum Suppression:** Quantize $I_g$ into 4 sector axes ($0^\circ, 45^\circ, 90^\circ, 135^\circ$); keep pixel only if $I_e(x,y)$ is greater than both neighbors along quantized gradient direction.
    3. **Hysteresis Thresholding:** Dual thresholds $t_L < t_H$. Strong edges ($I_e > t_H$) are kept; weak edges ($t_L \le I_e \le t_H$) are kept if 8-connected to strong edges.
