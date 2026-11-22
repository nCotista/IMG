# Assignment #4 – Frequency-Domain Filtering

## Setup & run (everything lives in `./venv`)
```bash
python3 -m venv venv                  # already created
source venv/bin/activate
pip install -r requirements.txt       # numpy, opencv-python, matplotlib
python hw4.py                         # writes everything to ./results
python report_metrics.py              # calculates PSNR, energy, Gibbs ringing proof
python make_report.py                 # generates publication-quality REPORT.pdf
python make_docx.py                   # generates editable REPORT.docx
```

## Method
For every image (colour images channel-by-channel):

1. `F(u,v) = fftshift(DFT(f))` → centre of the spectrum = DC term
2. `G(u,v) = H(u,v) · F(u,v)`
3. `g = Re(IDFT(ifftshift(G)))`

`D(u,v)` = distance from the spectrum centre.

| Part | Filter | H(u,v) | Params |
|---|---|---|---|
| 1a | Ideal (notch) LPF | 1 if D ≤ r else 0 | r = 10, 50, 100 |
| 1b | Ideal (notch) HPF | 0 if D ≤ r else 1 | r = 10, 50, 100 |
| 2a | Gaussian LPF | exp(−D²/2D0²) | D0 = 10, 50, 100 |
| 2b | Gaussian HPF | 1 − exp(−D²/2D0²) | D0 = 10, 50, 100 |

Low-pass outputs are clipped to [0,255]. High-pass outputs have their DC removed
(mean ≈ 0), so they are min-max stretched to [0,255] so they can be seen.

## Output
- `results/part1/`, `results/part2/`: every filtered image + `grid_*.png`
  (original, three results, spectrum, and the three masks H)
- `results/part3/`: `*_denoised.png`, `*_mask.png`, `grid_*.png`,
  `parameters.json` (all part-3 parameters)

## Observations (parts 1 & 2)
- **Ideal LPF**: r=10 removes almost everything (only very coarse blobs remain);
  r=50/100 keep more detail. The sharp cutoff causes **ringing** (ripples
  near edges, the Gibbs effect: the sinc-shaped spatial kernel).
- **Gaussian LPF**: the same blur trend but **no ringing**, because the Gaussian
  stays a Gaussian in the spatial domain.
- **Ideal HPF**: keeps edges/texture; the ringing shows up as halos around edges.
- **Gaussian HPF**: clean edge maps. A larger D0 removes more of the
  low/mid frequencies, leaving only fine edges.
- The small `animals` image (276×183) has fewer frequency samples, so the
  same r/D0 is a larger fraction of its spectrum than for `flower1` (960×694).

## Part 3: periodic-noise removal
**Filter used: Gaussian notch-reject filter**

$$H_{NR}(u,v)=\prod_{k}\Big[1-e^{-D_k^2/2D_0^2}\Big]\Big[1-e^{-D_{-k}^2/2D_0^2}\Big]$$

where D_k, D_−k are the distances to the k-th noise spike and its
conjugate-symmetric partner. Why this filter:

- Periodic noise = a few isolated bright spikes in the spectrum, so removing only
  those spikes keeps almost all of the image content. A global LPF would blur the image.
- The Gaussian notch has a smooth profile, so it causes no ringing (an ideal notch would).

**Finding the spikes automatically**: compute the log-spectrum L, subtract a 31×31
median background, keep local maxima (9×9) that rise more than 3.0 log units
(≈20× in magnitude) above the background, and skip a radius of 12 around DC so
real image content is never touched.

| Image | Noise | Notch centres (du,dv) (+ conjugates) | D0 |
|---|---|---|---|
| noisy_flower1_horizontal | horizontal stripes, period ≈ 694/69 ≈ 10 px | (69,0), (139,0) (fundamental + 2nd harmonic, on the vertical axis) | 4 |
| noisy_flower1_vertical | vertical stripes, period = 960/96 = 10 px | (0,96), (0,192) (fundamental + 2nd harmonic, on the horizontal axis) | 4 |
| diag_noisy_animals | diagonal stripes | 17 pairs, main one (37,28); full list in `parameters.json` | 3 |

Detection settings for all three: protect = 12, threshold = 3.0, median window = 31, NMS = 9.

**Limitation**: in the noisy flower images about 15% of the pixels are **saturated
at 255** (the bright sky). Clipping destroys information in a non-linear way, so
faint stripes remain in the white sky no matter which linear filter is used.
I tested larger D0 (8, 12), more harmonics, and an axis notch-strip, and none
of them removed it. Everywhere else the stripes are removed.
