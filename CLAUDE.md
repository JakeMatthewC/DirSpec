# DirSpec: wave spectrum viewer

Dash app that reads the Postgres database filled by `fetch_buoy_data`, the project hub.
Its `ROADMAP.md` has the plan and its `CLAUDE.md` the data conventions: read both before
changing anything about directions, units or queries.

## Layout
- `wave_viewer/dirspec.py`: entry point. Run it from inside `wave_viewer/`.
- `callbacks/`: map, deployment, date and time selection, then the plots
- `data/query.py`: all SQL
- `components/`: map, sidebar and plot builders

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
- Pass `buoy_deployments.id` between callbacks, not `deployment_id`, which several
  stations can share.
- Database sessions run in UTC so dates and time labels agree.
- `data/activestations.xml` is not used by the app. It is the NDBC station list the
  pipeline expects in its `Config_Data` folder.
- `components/map/map_fig.py` queries the database at import.
