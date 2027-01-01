# **DirSpec**
## NDBC 2D-spectral density data viewer, built from the first two directional Fourier harmonics.

## Features
1. **Pick a date and time** and the map shows the buoys with data then, where they were deployed
2. **Sidebar** with everything stored about the chosen record: waves, sea state, weather, tide, nearby storms and deployment
3. **Spectrum plot** of energy, direction and `r₁, r₂`. Click a frequency to select it; until then the energy peak is shown
4. **Polar plot** of the directional distribution at that frequency, with `α₁` and `α₂` marked
5. **Training values** view: directional spread and other values calculated from the measured ones, as charts, a table and a CSV file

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
