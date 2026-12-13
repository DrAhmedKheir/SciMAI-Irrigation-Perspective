import numpy as np, pandas as pd, sys
from pathlib import Path
from scimai_model import *

DATA = Path(__file__).resolve().parents[1] / 'data' / 'inputs'
MET = read_met(str(DATA / 'Sehore_Amlaha_NASAPOWER.met'))
SOILS = read_soils(str(DATA / 'Sehore_SH_plots_APSIM_soil_profiles_SoilGrids.csv'))
LAMBDA = 6.0  # kg grain-equivalent per mm irrigation (shadow price of water + pumping; assumption)
SCEN = [('S0', 0, 0), ('S1', 0, 20), ('S2', 0, 30), ('S3', 0, 40), ('S4', 3, 30), ('S5', 5, 30)]
SCEN_LABEL = {'S0': 'No irrigation', 'S1': '20 mm today', 'S2': '30 mm today', 'S3': '40 mm today',
              'S4': '30 mm in 3 days', 'S5': '30 mm in 5 days'}


def season_window(y):
    """Weather window for wheat season sown in year y: 1 Jun y .. 15 May y+1 (fixed length 349 days)."""
    start = pd.Timestamp(f'{y}-06-01')
    w = MET.loc[start:start + pd.Timedelta(days=348)]
    return start, w


def member_weather(obs_year, adv_offset, analog_years):
    """Observed weather of obs_year season up to adv_offset (exclusive), then analog seasons' weather."""
    _, wo = season_window(obs_year)
    R, E, T = [], [], []
    for a in analog_years:
        _, wa = season_window(a)
        R.append(np.r_[wo.rain.values[:adv_offset], wa.rain.values[adv_offset:]])
        E.append(np.r_[wo.et0.values[:adv_offset], wa.et0.values[adv_offset:]])
        T.append(np.r_[wo.tmean.values[:adv_offset], wa.tmean.values[adv_offset:]])
    return np.array(R), np.array(E), np.array(T)


def stack_soils(list_of_soilA):
    return {k: np.concatenate([s[k] for s in list_of_soilA], axis=0) for k in list_of_soilA[0]}


def value(res, scen_irr):
    return res['yield_'] - LAMBDA * scen_irr
