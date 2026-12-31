# **DirSpec**
## NDBC 2D-spectral density data viewer, built from the first two directional Fourier harmonics.

## Features
1. **Pick a date and time** and the map shows the buoys with data then, where they were deployed
2. **Interactive selection** of buoy and frequency band
3. **Frequency Spectrum Plot** allows interactive selection of frequency bands
4. **Polar plot** of directional wave energy distribution

## Running it
Needs the Postgres database filled by [fetch_buoy_data](https://github.com/JakeMatthewC/fetch_buoy_data).

```
pip install -r requirements.txt
cd wave_viewer
python dirspec.py
```

The polar plot is rebuilt from the stored `r₁, r₂, α₁, α₂` with the Maximum Entropy Method each time a frequency is selected.

## Future Goals
- Increase the number of available buoys
- Enhance UI/UX of the dashboard to give user more freedom in analysis
- Train a ML model to generate idealized directional distributions for comparison to Fourier-based plots
- Deploy dashboard online

The plan for the whole project is in the [roadmap](https://github.com/JakeMatthewC/fetch_buoy_data/blob/main/ROADMAP.md).
