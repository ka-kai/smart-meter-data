from pathlib import Path
import pandas as pd

PATH_DATA = Path(r"data")
TZ_LOCAL = "Europe/Zurich"
START_DATE = "2023-01-01"
END_DATE = "2025-01-01"
FREQ = "15min"  # frequency of the smart meter data
DATERANGE = pd.date_range(start=START_DATE, end=END_DATE, freq=FREQ, tz=TZ_LOCAL, inclusive="left")
