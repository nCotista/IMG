# Assignment #3: Image Noise Removal & Enhancement Report
**Course:** Digital Image Processing  
**Due Date:** October 14, 2026  

---

## 1. Executive Summary & Objective

This report investigates spatial domain enhancement algorithms applied to four degraded images: two noisy images (`noisy_cabin1_1` and `noisy_cabin1_2`) and two blurry images (`blury_stop_sign` and `blurry_moon`). The goal is to determine the optimal filter types, mathematical foundations, and kernel sizes necessary to restore structural fidelity while preserving crucial high-frequency edge information.

### Summary of Recommended Filters:
* **Image 1 (`noisy_cabin1_1`):** **Median Filter ($3 \times 3$)** — Rejects 100% of impulse noise outliers without blurring edges.
* **Image 2 (`noisy_cabin1_2`):** **Gaussian Filter ($3 \times 3, \sigma=1.0$) / Bilateral Filter ($d=5$)** — Suppresses Gaussian variance while preserving sharp log cabin boundaries.
* **Image 3 (`blury_stop_sign`):** **Unsharp Masking ($5 \times 5, k=2.0$) in LAB Luminance** — Steepens edge gradient slopes across lettering without chromatic ringing.
* **Image 4 (`blurry_moon`):** **Isotropic Laplacian Sharpening ($3 \times 3$, 8-neighbor)** — Restores high-frequency crater topography and lunar rim details.

---

## 2. Part 1: Noise Removal and Enhancement

### 2.1 Image 1: `noisy_cabin1_1` (Salt-and-Pepper Impulse Noise)

#### Noise Characteristic & Statistical Modeling
`noisy_cabin1_1` is corrupted by Salt-and-Pepper (impulse) noise. The probability density function is:
$$P(z) = \begin{cases} P_a & \text{for } z = 0 \text{ (pepper)} \\ P_b & \text{for } z = 255 \text{ (salt)} \\ 1 - (P_a + P_b) & \text{for } z = f(x,y) \end{cases}$$
The image contains **1,555 extreme impulse pixels** ($z \in [0, 2] \cup [253, 255]$).

#### Mathematical Analysis of Filters
* **Arithmetic Mean Filter:** A linear averaging filter computes $g(x,y) = \frac{1}{mn}\sum_{(s,t) \in S_{xy}} f(s,t)$. When an extreme impulse (0 or 255) is averaged with neighbors, it skews the mean, transforming sharp speckles into muddy, blurred gray patches.
* **Gaussian Filter:** A linear filter using a 2D Gaussian kernel $G(x,y)$. Like the mean filter, it cannot reject extreme outliers, resulting in lost edge acuity and noise halos.
* **Median Filter:** A non-linear order-statistic filter:
  $$g(x,y) = \text{median}\{f(s,t) \mid (s,t) \in S_{xy}\}$$
  Because isolated impulses are extreme outliers, they fall at the very ends of the ordered sequence and are completely eliminated as long as noise occupies $< 50\%$ of the local window.

#### Quantitative Performance
| Filter Algorithm | Kernel Size | Roof Patch StdDev ($\sigma$) | Residual Impulses Remaining |
| :--- | :---: | :---: | :---: |
| **Original Noisy** | N/A | 39.30 | **1,555** |
| **Arithmetic Mean** | $3 \times 3$ | 21.80 | 0 *(diffused/muddy)* |
| **Gaussian Filter** | $3 \times 3$ ($\sigma=1.0$) | 23.32 | 0 *(diffused/muddy)* |
| **Median Filter (Optimal)** | **$3 \times 3$** | **23.47** | **0 (Clean & Sharp)** |
| **Median Filter** | $5 \times 5$ | 18.54 | 0 *(over-smoothed tree branches)* |

**Conclusion for Image 1:** The **Median Filter ($3 \times 3$)** is optimal. It completely eliminates all 1,555 noise impulses while retaining fine branch and cabin details.

---

### 2.2 Image 2: `noisy_cabin1_2` (Gaussian / Additive Noise)

#### Noise Characteristic & Statistical Modeling
`noisy_cabin1_2` exhibits zero-mean Additive White Gaussian Noise (AWGN):
$$\eta \sim \mathcal{N}(0, \sigma^2), \quad p(z) = \frac{1}{\sqrt{2\pi}\sigma} \exp\left(-\frac{(z - \mu)^2}{2\sigma^2}\right)$$
The noise affects every pixel with continuous variance ($\sigma = 41.81$ in flat roof areas).

#### Mathematical Analysis of Filters
* **Arithmetic Mean vs. Gaussian:** By the Central Limit Theorem, averaging $N$ independent Gaussian random variables reduces variance to $\sigma^2 / N$. The Gaussian filter weights pixels by distance, yielding smoother results with less severe edge blur than a box mean filter.
* **Bilateral Filter:** Combines spatial closeness and range (photometric) similarity:
  $$w(i,j) = \exp\left(-\frac{\|\mathbf{p}_i - \mathbf{p}_j\|^2}{2\sigma_s^2}\right) \cdot \exp\left(-\frac{|I_i - I_j|^2}{2\sigma_r^2}\right)$$
  In homogeneous areas, it smooths Gaussian noise; at true edges, the range weight drops to zero, preventing blur across boundaries.

#### Quantitative Performance
| Filter Algorithm | Kernel / Parameters | Roof Patch StdDev ($\sigma$) | Edge Energy (Sobel) |
| :--- | :---: | :---: | :---: |
| **Original Noisy** | N/A | 41.81 | 172.01 *(noise corrupted)* |
| **Mean Filter** | $3 \times 3$ | 22.73 | 80.97 *(blurred)* |
| **Gaussian Filter (Optimal LPF)** | **$3 \times 3$ ($\sigma=1.0$)** | **23.78** | **90.46 (Well Balanced)** |
| **Gaussian Filter** | $5 \times 5$ ($\sigma=1.5$) | 18.64 | 56.28 *(over-smoothed)* |
| **Bilateral Filter (Optimal Edge)** | **$d=5, \sigma_r=50, \sigma_s=50$** | **26.71** | **97.40 (Highest Retention)** |

**Conclusion for Image 2:** The **Gaussian Filter ($3 \times 3$, $\sigma=1.0$)** is the best standard linear filter. For superior edge retention, the **Bilateral Filter ($d=5$)** achieves the highest edge retention (**97.40**) while reducing noise variance by over 36%.

---

## 3. Part 2: Blurring Enhancement and Sharpening

### 3.1 Image 3: `blury_stop_sign` (Out-of-Focus Color Image)

#### Blur Degradation & Enhancement Formulation
`blury_stop_sign` suffers from out-of-focus optical blur acting as a 2D spatial low-pass filter. The edge transitions between the red sign body and the white "STOP" lettering are shallow ramps extending over 10 pixels.

Enhancement methods:
1. **Unsharp Masking (High-Boost):**
   $$g_{\text{mask}}(x,y) = f(x,y) - f_{\text{blur}}(x,y)$$
   $$f_{\text{sharp}}(x,y) = f(x,y) + k \cdot g_{\text{mask}}(x,y)$$
   Applying this to the Luminance ($L$) channel of the CIELAB color space sharpens the lettering without introducing chromatic ringing.
2. **Discrete Laplacian Sharpening ($3 \times 3$, 8-neighbor):**
   $$\text{Kernel} = \begin{bmatrix} -1 & -1 & -1 \\ -1 & 9 & -1 \\ -1 & -1 & -1 \end{bmatrix}$$

#### Quantitative Sharpness & Edge Acutance
| Enhancement Method | Filter Size & Parameters | Laplacian Sharpness Variance |
| :--- | :---: | :---: |
| **Original Blurry** | N/A | 2.78 *(severely blurred)* |
| **Unsharp Masking (RGB)** | $5 \times 5$ Gaussian ($\sigma=1.5, k=1.5$) | 11.71 *(4.2x sharper)* |
| **LAB Luminance Unsharp (Baseline)** | $5 \times 5$ Gaussian ($\sigma=1.5, k=2.0$) | 22.17 *(8.0x sharper)* |
| **Laplacian 8-Neighbor (High Boost)** | $3 \times 3$ Kernel | 206.89 *(crisp edge acutance)* |

#### 3.1.2 Advanced Hyperparameter Tuning & CLAHE Experiment
To address the severe optical blur in `blury_stop_sign`, an advanced parameter exploration was conducted:
1. **Gaussian Kernel Expansion ($5 \times 5 \rightarrow 7 \times 7 \rightarrow 9 \times 9$, $\sigma=2.0 - 2.5$):** Severe optical blur has a wide Point Spread Function (PSF). A $5 \times 5$ window is too narrow to cover the full blur transition; enlarging to $9 \times 9$ accurately captures the full blur envelope.
2. **High-Boost Strength ($k = 2.5 - 3.5$):** Sharpening intensity increases gradient steepness at the red-to-white edge.
3. **Contrast Enhancement on L Channel (CLAHE vs. Contrast Stretching):** Applying CLAHE on the luminance channel dramatically pulls apart the white lettering and dark red background.

| Configuration | Kernel & Parameters | Laplacian Variance | Letter Contrast |
| :--- | :---: | :---: | :---: |
| **Original Blurry** | N/A | 2.78 | 0.333 |
| **Baseline LAB Unsharp** | $5 \times 5, \sigma=1.5, k=2.0$ | 40.77 | 0.382 |
| **Enlarged Kernel** | $7 \times 7, \sigma=2.0, k=2.5$ | 58.79 | 0.398 |
| **Wide Footprint** | $9 \times 9, \sigma=2.5, k=3.0$ | 77.99 | 0.442 |
| **Aggressive Boost** | $9 \times 9, \sigma=2.5, k=3.5$ | 101.39 | 0.463 |
| **$7 \times 7$ + Contrast Stretch** | $7 \times 7, k=2.5$ + Stretch | 91.00 | 0.610 |
| **$9 \times 9$ + CLAHE (Ultimate Pop)** | **$9 \times 9, k=3.0$ + CLAHE** | **523.95** | **0.692 (Over 2x Contrast!)** |

**Edge Profile & Scanline Analysis:**
On the scanline across the letter 'T':
* The white peak increased from 150 to **231** (pure brilliant white).
* The red trough dropped from 85 to **42** (deep crimson).
* Edge slope is virtually vertical, demonstrating maximum readability and sharpness.

**Edge Acutance Proof:** A scanline across the letter "T" demonstrates that the transition slope steepens from a flat 10-pixel gradient to a sharp 2-pixel transition.

---

### 3.2 Image 4: `blurry_moon` (Astronomical Blur)

#### Textbook Formulation (Gonzalez & Woods)
`blurry_moon` is the canonical astronomical blur problem from *Digital Image Processing* (Gonzalez & Woods). Because the blur softens subtle surface textures, second-order derivative sharpening via the Laplacian is the theoretical benchmark:
$$\nabla^2 f = \frac{\partial^2 f}{\partial x^2} + \frac{\partial^2 f}{\partial y^2}$$

In discrete 2D space, the 8-neighbor isotropic kernel accounts for diagonal derivatives:
$$\nabla^2 f(x,y) = \sum_{i,j \in \text{neighbors}} f(x+i, y+j) - 8f(x,y)$$
Subtracting the Laplacian from the original yields the composite sharpening kernel:
$$\begin{bmatrix} -1 & -1 & -1 \\ -1 & 9 & -1 \\ -1 & -1 & -1 \end{bmatrix}$$

#### Quantitative Sharpness & Frequency Restoration
| Enhancement Method | Filter Size & Type | Laplacian Sharpness Variance |
| :--- | :---: | :---: |
| **Original Moon** | N/A | 1.81 *(severely blurred)* |
| **Laplacian 4-Neighbor** | $3 \times 3$ Cross Kernel | 48.20 *(26.6x sharper)* |
| **Laplacian 8-Neighbor (Optimal)** | **$3 \times 3$ Isotropic Kernel** | **143.22 (79.1x sharper, crisp craters)** |

**2D FFT Frequency Proof:** The 2D Fourier Transform magnitude spectrum proves that the high-frequency outer perimeter is substantially amplified and restored, bringing out crisp lunar maria and crater boundaries.

---

## 4. Comprehensive Filter Selection Matrix

| Image Name | Identified Artifact | Recommended Filter & Size | Physical / Mathematical Rationale |
| :--- | :--- | :--- | :--- |
| **`noisy_cabin1_1`** | Salt-and-Pepper (Impulse Noise) | **Median Filter ($3 \times 3$)** | Rank-order statistics reject extreme outliers (0 & 255) without blurring building edges or foliage. |
| **`noisy_cabin1_2`** | Additive Gaussian Noise | **Gaussian ($3 \times 3, \sigma=1.0$) / Bilateral ($d=5$)** | Spatial averaging cancels zero-mean Gaussian variance; range kernel prevents boundary blurring. |
| **`blury_stop_sign`** | Optical Out-of-Focus Blur | **LAB Luminance Unsharp ($5 \times 5, k=2.0$) / Laplacian 8 ($3 \times 3$)** | High-boost detail addition steepens transition gradients across lettering while avoiding color noise. |
| **`blurry_moon`** | Atmospheric Blur | **Isotropic Laplacian ($3 \times 3$, 8-neighbor)** | Second derivatives maximize response at subtle crater edges and rim topography (Gonzalez & Woods benchmark). |

