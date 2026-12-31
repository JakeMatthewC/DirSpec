import numpy as np
import pandas as pd

directional_pnts_deg = np.arange(0,360,5)

# spacing of the selectable times
time_step = pd.Timedelta(minutes=30)
# how far a record can be from the chosen time and still be shown. Older NOAA
# files are hourly, so less than 30 minutes would make those buoys come and go.
match_window = pd.Timedelta(minutes=30)
