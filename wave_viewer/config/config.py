import numpy as np
import pandas as pd

# 1 degree, because a narrow swell is only a few degrees wide
directional_pnts_deg = np.arange(0,360)

# spacing of the selectable times
time_step = pd.Timedelta(minutes=30)
# how far a record can be from the chosen time and still be shown. Older NOAA
# files are hourly, so less than 30 minutes would make those buoys come and go.
match_window = pd.Timedelta(minutes=30)
