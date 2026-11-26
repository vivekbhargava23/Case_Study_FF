# common.py - settings shared by all analysis files, plus the one plotting helper they all use.
# Kept tiny on purpose: paths, the sample start, the dates of known shocks.

import os
import pandas as pd

PROJECT_DIR = os.path.expanduser("~/Desktop/Apps/Case_Study_FF")
DATA_DIR = os.path.join(PROJECT_DIR, "data")
PANEL_PATH = os.path.join(PROJECT_DIR, "outputs", "panel.pkl")   # written by 01, read by 02-05

SAMPLE_START = "2015-07-01"                     # before this, whole families are unrecorded month by month (see 02)
QUAKE_DATE = "2016-04-16"                       # Manabi earthquake, Saturday evening
QUAKE_SURGE = ("2016-04-17", "2016-04-22")      # the days sales were actually up (see 03)
RECORDING_GAPS = ("2013-01-01", "2015-06-30")   # families not recorded (2013) or switching on and off (2014 - mid 2015), see 02

# Ecuador's mainland regions by province (= 'state' in stores.csv). This grouping is geography, not data:
# Costa = coast (Guayaquil, Manta), Sierra = Andes highlands (Quito, Cuenca), Oriente = Amazon (Puyo, 1 store).
# It matters because the regions have different school calendars (03, cell 10).
REGION = {"Esmeraldas": "Costa", "Manabi": "Costa", "Santa Elena": "Costa", "Guayas": "Costa", "Los Rios": "Costa",
          "El Oro": "Costa", "Santo Domingo de los Tsachilas": "Costa",
          "Imbabura": "Sierra", "Pichincha": "Sierra", "Cotopaxi": "Sierra", "Tungurahua": "Sierra",
          "Bolivar": "Sierra", "Chimborazo": "Sierra", "Azuay": "Sierra", "Loja": "Sierra",
          "Pastaza": "Oriente"}


def add_shock_markers(ax):
    """Mark the known shocks on a plot with dates on the x-axis.
    Grey band = recording-gap period, red dashed line = earthquake, red band = the 6 surge days,
    grey dotted lines = New Year's Day (stores closed). Every time-series plot uses this, so it lives here once."""
    ax.axvspan(pd.Timestamp(RECORDING_GAPS[0]), pd.Timestamp(RECORDING_GAPS[1]), color="grey", alpha=0.15, label="recording gaps")
    ax.axvline(pd.Timestamp(QUAKE_DATE), color="red", ls="--", lw=1.2, label="earthquake")
    ax.axvspan(pd.Timestamp(QUAKE_SURGE[0]), pd.Timestamp(QUAKE_SURGE[1]), color="red", alpha=0.2)
    for year in range(2013, 2018):
        ax.axvline(pd.Timestamp(f"{year}-01-01"), color="grey", ls=":", lw=0.8)
