# DirSpec: wave spectrum viewer

Dash app that reads the Postgres database filled by `fetch_buoy_data`, the project hub.
Its `ROADMAP.md` has the plan and its `CLAUDE.md` the data conventions: read both before
changing anything about directions, units or queries.

## Layout
- `wave_viewer/dirspec.py`: entry point. Run it from inside `wave_viewer/`.
- `callbacks/`: date and time selection, buoys on the map, then the plots
- `utils/time_match.py`: which record each buoy shows for a chosen time
- `utils/training_values.py`: values calculated from the measured spectrum (spread, cos/sin,
  Fourier coefficients). Calculated on the fly, never stored.
- `data/query.py`: all SQL
- `components/`: map, sidebar, plot and training view builders. Chart colours are in
  `components/style.py`, page styling in `assets/style.css`

## Commands
```
pip install -r requirements.txt
python -m pytest                      # in-memory SQLite, no database needed
cd wave_viewer && python dirspec.py   # needs the database
```

## Rules
- Read-only: this app never writes to the database.
- `utils/directional.py` is a copy of `fetch_buoy_data/processes/directional.py`. Never
  edit it here. Change the original, copy it across, then run that repo's
  `scripts/check_viewer_parity.py`.
  CI fails if the copies differ. Use the same branch name in both repos so the two
  branches are compared with each other.
- Directions are compass bearings waves come FROM. Do not convert them to math angles.
- `deployment_id` is for display only: several stations can share one. Look deployments
  up by `buoy_id` and time, or by `buoy_deployments.id`.
- The user picks a time and the map shows only buoys with a spectrum within
  `config.match_window` of it, at the position of their deployment then. Buoys report at
  different minutes, so never match on the exact time, and show the record's own time.
- The buoy dropdown holds the selected buoy. Keep buoys without data in its list
  (disabled), because Dash clears a value that is not an option.
- Keep measured and calculated values visibly apart in the training view. Which of them to
  train on is the owner's choice.
- Database sessions run in UTC so dates and time labels agree.
- `data/activestations.xml` is not used by the app. It is the NDBC station list the
  pipeline expects in its `Config_Data` folder.
- The layout is a function, so the date range is read from the database on each page load.
