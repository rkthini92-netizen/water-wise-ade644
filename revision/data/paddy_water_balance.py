"""Water Wise - simulated daily paddy water balance, Muda granary, 2015-2024.

Driven by the real ERA5 daily file open-meteo-6.22N100.31E3m.csv (rain, FAO ET0).
Compares irrigation regimes on one paddy field:
  fixed      - fixed design supply (Sungai Muda / DID hydromodules), delivered regardless of weather
  cf         - continuous flooding: farmer keeps a 100 mm water layer (conservative reference)
  ww_*       - Water Wise: safe-AWD water-level trigger + rain-forecast check, four forecast cases

Run from the project root:  python revision/data/paddy_water_balance.py
Writes outputs/sim_*.csv, outputs/skip_days_sensitivity.csv, outputs/era5_vs_station.csv,
figures/fig4_simulated_water_balance.png, and overwrites the stale root muda_skip_days_by_year.csv.
All parameters and their sources are listed in PARAMS / revision/data/sections.md (Appendix H).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT, FIG = ROOT / 'outputs', ROOT / 'figures'
OUT.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)

LPS_HA_TO_MM_DAY = 86400 / 10000          # 1 l/s/ha = 8.64 mm/day
PLOT_HA = 2.12                             # MADA average farm size (Ali et al., 2012), used for the water-usage records
L_PER_MM = PLOT_HA * 10000                 # 1 mm over 2.12 ha = 21,200 litres

PARAMS = dict(
    # Season timing
    presat_days=15,          # Lankford & Gowing (1996): 15 days of presaturation flow (Sg. Muda scheme)
    crop_days=112,           # Yashima (1982): transplanting to maturity 112 days, Muda off-season 1979
    flower_before_end=30,    # FAO (Brouwer et al., 1989) ch.4: flowering to maturity ~1 month
    cutoff_days=28,          # Lankford & Gowing (1996): supply cut four weeks before harvest (all regimes)
    # Crop water use
    kc_presat=1.05,          # FAO-56 rice Kc initial (flooded field)
    kc_crop=1.10,            # season-average rice Kc (FAO-56: 1.05 / 1.20 / 0.90-0.60), as in Section 6
    # Field and soil
    perc=2.0,                # mm/day seepage + percolation, heavy clay (FAO, Brouwer et al., 1989); FAO average 5; 1-5 tested
    sat_deficit=200.0,       # mm to saturate the root zone before ponding (FAO, Brouwer et al., 1989); Muda measured 208.1 mm (Yashima, 1982)
    spill=150.0,             # mm, bund overflow depth; FAO Training manual 5: irrigation depth behind bunds 5-20 cm
    sy=0.15,                 # storage released per mm of level drop below the surface (assumed). Inside the clay
                             # specific-yield range 0.01-0.18 (Woessner & Poeter, 2020, after Morris & Johnson, 1967);
                             # gives a few days from surface to -15 cm, matching "one to more than ten" non-flooded
                             # days in AWD (IWMI, 2026). Tested 0.05 (about 1 day), 0.18 and 0.30 (about a week).
    # Supply
    presat_supply=2.60 * LPS_HA_TO_MM_DAY,   # crop-level presaturation hydromodule 2.60 l/s/ha = 22.46 mm/day (Lankford & Gowing, 1996)
    normal_supply=1.30 * LPS_HA_TO_MM_DAY,   # crop-level normal hydromodule 1.30 l/s/ha = 11.23 mm/day (Lankford & Gowing, 1996)
    inlet_cap=None,          # mm/day the plot inlet can pass (continuous flooding and Water Wise); None = presat_supply
    # Rain bias test: 1.0 = ERA5 as downloaded; 0.83 = station mean / ERA5 mean (outputs/era5_vs_station.csv)
    rain_scale=1.0,
    # Continuous flooding reference
    cf_layer=100.0,          # FAO (Brouwer et al., 1989): 100 mm water layer maintained through the season
    # Water Wise (safe AWD)
    awd_trigger=-150.0,      # mm water level: re-irrigate at 15 cm below surface (safe AWD; Carrijo et al., 2017 "mild AWD")
    awd_reflood=50.0,        # mm: re-flood to ~5 cm (safe AWD guidance, CTCN/IRRI)
    early_flood_days=14,     # keep shallow flooding first 2 weeks of the crop (safe AWD guidance)
    flower_window=7,         # keep flooded 1 week before to 1 week after flowering (safe AWD guidance)
)

SEASONS = {'Main (Aug-Dec)': 8, 'Off (Feb-Jun)': 2}   # season start month (day 1)


def load_era5():
    df = pd.read_csv(ROOT / 'open-meteo-6.22N100.31E3m.csv', skiprows=3)
    df.columns = ['date', 'rain_mm', 'et0_mm', 'soil_moisture']
    df['date'] = pd.to_datetime(df['date'])
    return df.set_index('date')


def storage_to_level(w, sy):
    """Field water level (mm, + = ponded) from storage relative to saturation (mm of water)."""
    # below -300 mm the level is outside a 30 cm field water tube (soil far below saturation)
    return np.maximum(np.where(w >= 0, w, w / sy), -300.0)


def level_to_storage(h, sy):
    return h if h >= 0 else h * sy


def season_frame(era, year, start_month, p):
    n = p['presat_days'] + p['crop_days']
    dates = pd.date_range(f'{year}-{start_month:02d}-01', periods=n + 1)   # +1 day for the 48 h forecast
    s = era.loc[dates].copy()
    s['rain_mm'] = s.rain_mm * p['rain_scale']
    s['day'] = np.arange(1, n + 2)
    s['crop_day'] = s.day - p['presat_days']                                # <= 0 during presaturation
    s['phase'] = np.where(s.crop_day <= 0, 'presaturation', 'crop')
    flower = p['crop_days'] - p['flower_before_end']
    s.loc[s.crop_day > p['crop_days'] - p['cutoff_days'], 'phase'] = 'drain-out'
    s['protected'] = (s.crop_day.between(1, p['early_flood_days'])
                      | s.crop_day.between(flower - p['flower_window'], flower + p['flower_window']))
    s['kc'] = np.where(s.crop_day <= 0, p['kc_presat'], p['kc_crop'])
    s['etc_mm'] = s.kc * s.et0_mm
    return s


def forecast_48h(rain, mode, rng=None, rain_pool=None, p_miss=0.3, p_false=0.15):
    """Rain expected today + tomorrow, as seen by the decision rule each morning."""
    r = rain.to_numpy()
    nxt = np.append(r[1:], 0.0)
    if mode == 'perfect':          # observed rain = a perfect 48 h forecast (upper bound)
        return r + nxt
    if mode == 'same_day':         # only today's rain is known (nowcast, no forecast)
        return r.copy()
    if mode == 'none':             # sensor only, rain ignored
        return np.zeros_like(r)
    if mode == 'noisy':            # day-by-day forecast with random misses and false alarms
        f = r.copy()
        wet = f >= 1.0
        f[wet & (rng.random(len(f)) < p_miss)] = 0.0
        dry = ~wet
        fa = dry & (rng.random(len(f)) < p_false)
        f[fa] = rng.choice(rain_pool, fa.sum())
        return f + np.append(f[1:], 0.0)
    raise ValueError(mode)


def simulate(s, regime, p, fc=None):
    """Daily bucket. State w = water storage relative to soil saturation (mm); w > 0 is ponded depth."""
    n = len(s) - 1                                  # last row only feeds the forecast
    rain, etc = s.rain_mm.to_numpy()[:n], s.etc_mm.to_numpy()[:n]
    phase, prot = s.phase.to_numpy()[:n], s.protected.to_numpy()[:n]
    design = p['presat_supply']                      # fixed schedule: scheme design supply
    cap = p['inlet_cap'] or p['presat_supply']       # farmer-controlled regimes: plot inlet limit
    trig_w = level_to_storage(p['awd_trigger'], p['sy'])
    w = -p['sat_deficit']
    rec = {k: np.zeros(n) for k in ['irrigation_mm', 'storage_mm', 'spill_mm', 'perc_mm', 'et_mm']}
    for t in range(n):
        loss = etc[t] + p['perc']
        irr = 0.0
        if phase[t] != 'drain-out':
            if regime == 'fixed':
                irr = design if phase[t] == 'presaturation' else p['normal_supply']
            elif regime == 'cf':
                target = p['cf_layer']
                irr = min(cap, max(0.0, target - w))
            else:                                   # Water Wise
                if phase[t] == 'presaturation' or prot[t]:
                    trigger, target = 0.0, p['awd_reflood']   # keep shallow ponding
                else:
                    trigger, target = trig_w, p['awd_reflood']
                projected = w + fc[t] - 2 * loss    # expected storage in 48 h
                if w < trigger or projected < trigger:
                    irr = min(cap, max(0.0, target - w))
        w = w + rain[t] + irr - etc[t]
        perc = p['perc'] if w > -p['sat_deficit'] else 0.0
        w -= perc
        spill = max(0.0, w - p['spill'])
        w -= spill
        rec['irrigation_mm'][t], rec['storage_mm'][t] = irr, w
        rec['spill_mm'][t], rec['perc_mm'][t], rec['et_mm'][t] = spill, perc, etc[t]
    out = s.iloc[:n][['day', 'crop_day', 'phase', 'protected', 'rain_mm', 'et0_mm', 'etc_mm']].copy()
    for k, v in rec.items():
        out[k] = v
    out['level_mm'] = storage_to_level(out.storage_mm.to_numpy(), p['sy'])
    # Water stress: level below the safe-AWD limit (15 cm below surface) while the crop is still irrigated
    out['stress'] = (out.phase == 'crop') & (out.level_mm < p['awd_trigger'] - 1e-9)
    return out


REGIMES = ['fixed', 'cf', 'ww_perfect', 'ww_same_day', 'ww_noisy', 'ww_none']
LABELS = {'fixed': 'Fixed design schedule', 'cf': 'Continuous flooding (100 mm)',
          'ww_perfect': 'Water Wise, perfect 48 h forecast', 'ww_same_day': 'Water Wise, same-day rain only',
          'ww_noisy': 'Water Wise, noisy forecast (mean of 20 runs)', 'ww_none': 'Water Wise, sensor only (no forecast)'}
N_SEEDS = 20


def run_all(era, p, seeds=N_SEEDS, keep_daily=False, seasons=None):
    rain_pool = era.rain_mm[era.rain_mm >= 1.0].to_numpy()
    rows, daily = [], []
    n = p['presat_days'] + p['crop_days'] + 1
    for season, m in (seasons or SEASONS).items():
        for year in range(2015, 2025):
            if pd.Timestamp(f'{year}-{m:02d}-01') + pd.Timedelta(days=n - 1) > era.index[-1]:
                continue                                  # season runs past the end of the ERA5 record
            s = season_frame(era, year, m, p)
            for reg in REGIMES:
                runs = []
                if reg in ('fixed', 'cf'):
                    runs.append(simulate(s, reg, p))
                elif reg == 'ww_noisy':
                    for seed in range(seeds):
                        rng = np.random.default_rng(seed * 1000 + year * 10 + m)
                        runs.append(simulate(s, reg, p, forecast_48h(s.rain_mm, 'noisy', rng, rain_pool)))
                else:
                    runs.append(simulate(s, reg, p, forecast_48h(s.rain_mm, reg[3:])))
                rows.append(dict(season=season, year=year, regime=reg,
                                 irrigation_mm=np.mean([r.irrigation_mm.sum() for r in runs]),
                                 days_irrigated=np.mean([(r.irrigation_mm > 0).sum() for r in runs]),
                                 stress_days=np.mean([r.stress.sum() for r in runs]),
                                 spill_mm=np.mean([r.spill_mm.sum() for r in runs]),
                                 rain_mm=runs[0].rain_mm.sum(), etc_mm=runs[0].etc_mm.sum()))
                if keep_daily:
                    d = runs[0].copy()
                    d.insert(0, 'regime', reg)
                    d.insert(0, 'year', year)
                    d.insert(0, 'season', season)
                    daily.append(d)
    res = pd.DataFrame(rows)
    return (res, pd.concat(daily).reset_index().rename(columns={'index': 'date'})) if keep_daily else res


def summarise(res):
    m = res.groupby(['season', 'regime'])[['irrigation_mm', 'days_irrigated', 'stress_days',
                                           'spill_mm', 'rain_mm', 'etc_mm']].mean()
    m['irrigation_m3_ha'] = m.irrigation_mm * 10
    m['irrigation_litres_per_2_12ha_farm'] = m.irrigation_mm * L_PER_MM
    for base in ('fixed', 'cf'):
        b = m.xs(base, level='regime').irrigation_mm
        m[f'saving_vs_{base}_pct'] = [100 * (1 - v / b[s]) for (s, _), v in m.irrigation_mm.items()]
    return m.reindex(REGIMES, level='regime')


# ---------------------------------------------------------------------------------------------
# Section 6 "days not needed" metric: sensitivity (rain window x soil-moisture threshold)
def skip_days_sensitivity(era):
    df = era.copy()
    df['need'] = 1.1 * df.et0_mm
    df['month'] = df.index.month
    season = df.month.map({m: 'Main (Aug-Dec)' for m in range(8, 13)} | {m: 'Off (Feb-Jun)' for m in range(2, 7)})
    rows = []
    for win, lab in [(3, 'today + 2 days (as used)'), (2, 'today + 1 day (48 h)'), (1, 'same day only')]:
        rw = df.rain_mm[::-1].rolling(win, min_periods=1).sum()[::-1]
        nw = df.need[::-1].rolling(win, min_periods=1).sum()[::-1]
        for thr in (0.45, 0.47, 0.49):
            nn = (df.soil_moisture >= thr) | (rw >= nw)
            share = nn.groupby(season).mean() * 100
            rows.append(dict(rain_window=lab, sm_threshold=thr, main_pct=share['Main (Aug-Dec)'],
                             off_pct=share['Off (Feb-Jun)']))
    return pd.DataFrame(rows)


def corrected_skip_by_year(era):
    df = era.copy()
    df['need'] = 1.1 * df.et0_mm
    r3 = df.rain_mm[::-1].rolling(3, min_periods=1).sum()[::-1]
    n3 = df.need[::-1].rolling(3, min_periods=1).sum()[::-1]
    df['nn'] = (df.soil_moisture >= 0.47) | (r3 >= n3)
    df['season'] = df.index.month.map({m: 'main' for m in range(8, 13)} | {m: 'off' for m in range(2, 7)})
    t = (df.dropna(subset=['season']).groupby([df.dropna(subset=['season']).index.year, 'season']).nn.mean()
         .unstack() * 100)
    out = pd.DataFrame({'main_season_aug_dec_pct_days_irrigation_unneeded': t['main'].round().astype(int),
                        'off_season_feb_jun_pct_days_irrigation_unneeded': t['off'].round().astype(int)})
    out.index.name = 'year'
    return out


# ---------------------------------------------------------------------------------------------
# ERA5 vs MET Malaysia Alor Setar station (published annual statistics, Bahrom et al., 2026 preprint)
STATION = dict(mean_2014_2023=2261.74, min_2016=1904.40, max_2017=2763.20)


def era5_vs_station(era):
    ann = era.rain_mm.groupby(era.index.year).sum()
    days = (era.rain_mm >= 1.0).groupby(era.index.year).sum()
    rows = [dict(item='Annual rainfall 2016 (station minimum year)', era5_mm=ann[2016], station_mm=STATION['min_2016']),
            dict(item='Annual rainfall 2017 (station maximum year)', era5_mm=ann[2017], station_mm=STATION['max_2017']),
            dict(item='Mean annual rainfall (ERA5 2015-2023 vs station 2014-2023)',
                 era5_mm=ann.loc[2015:2023].mean(), station_mm=STATION['mean_2014_2023'])]
    t = pd.DataFrame(rows)
    t['era5_minus_station_pct'] = 100 * (t.era5_mm / t.station_mm - 1)
    return t, ann, days


def station_distance_km():
    """Great-circle distance from the Alor Setar station (6 deg 7'N 100 deg 22'E; Ahmad et al., 2017)
    to the ERA5 grid point in the Open-Meteo file header."""
    hdr = pd.read_csv(ROOT / 'open-meteo-6.22N100.31E3m.csv', nrows=1)
    lat1, lon1 = np.radians([6 + 7 / 60, 100 + 22 / 60])
    lat2, lon2 = np.radians([hdr.latitude[0], hdr.longitude[0]])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(a))


def dry_spells(daily, p, regime='ww_perfect'):
    """Non-flooded spells (consecutive crop days with the level below the surface) and drawdown rate."""
    d = daily[(daily.regime == regime) & (daily.phase == 'crop')]
    lengths, drops = [], []
    for _, g in d.groupby(['season', 'year']):
        run = 0
        lv = g.level_mm.to_numpy()
        for i, below in enumerate(lv < 0):
            if below:
                run += 1
            elif run:
                lengths.append(run)
                run = 0
            if i and lv[i - 1] < 0 and lv[i] < 0 and g.rain_mm.iloc[i] < 1 and g.irrigation_mm.iloc[i] == 0:
                drops.append(lv[i - 1] - lv[i])
        if run:
            lengths.append(run)
    lengths = np.array(lengths)
    return dict(spells=len(lengths), mean_days=lengths.mean(), median_days=np.median(lengths),
                max_days=lengths.max(), mean_drop_mm_day=np.mean(drops))


# ---------------------------------------------------------------------------------------------
def sensor_readings(era, p, year=2024, season='Off (Feb-Jun)'):
    """Simulated prototype test data: noisy water-level readings for three example plots.
    Plots differ in seepage+percolation (1, 2, 5 mm/day). Noise and dropout rates are test
    assumptions for exercising the software, not a sensor specification."""
    rng = np.random.default_rng(42)
    s = season_frame(era, year, SEASONS[season], p)
    fc = forecast_48h(s.rain_mm, 'perfect')
    rows = []
    for plot, perc in [('P01', 1.0), ('P02', 2.0), ('P03', 5.0)]:
        q = dict(p, perc=perc)
        d = simulate(s, 'ww_perfect', q, fc)
        true = np.clip(d.level_mm.to_numpy(), -300, None)     # 30 cm tube: readings bottom out at -300 mm
        noisy = true + rng.normal(0, 10, len(true))           # assumed +/-10 mm (1 sd) reading noise
        noisy[rng.random(len(true)) < 0.02] = np.nan          # assumed 2% lost LoRaWAN packets
        rows.append(pd.DataFrame({'plot_id': plot, 'date': d.index, 'reading_time': 'end of day',
                                  'true_level_mm': true.round(1), 'sensor_level_mm': noisy.round(1),
                                  'rain_gauge_mm': (d.rain_mm + rng.normal(0, 0.2, len(d))).clip(lower=0).round(1),
                                  'irrigation_mm': d.irrigation_mm.round(2),
                                  'valve_open': d.irrigation_mm > 0,
                                  'plot_seepage_perc_mm_day': perc}))
    return pd.concat(rows, ignore_index=True)


# ---------------------------------------------------------------------------------------------
BLUE, GREY, NEED = '#2a78d6', '#c3c3b8', '#8a8a8a'
INK, MUTED, GRID = '#111111', '#555555', '#e3e3e3'
ORANGE = '#d9822b'


def figure(daily, summ, season='Off (Feb-Jun)', year=2019):
    plt.rcParams.update({
        'font.family': 'sans-serif', 'font.sans-serif': ['Segoe UI', 'Arial', 'DejaVu Sans'],
        'font.size': 11, 'axes.edgecolor': GRID, 'axes.labelcolor': MUTED,
        'xtick.color': MUTED, 'ytick.color': MUTED, 'figure.dpi': 110, 'savefig.dpi': 200})
    d = daily[(daily.season == season) & (daily.year == year)]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True, gridspec_kw=dict(height_ratios=[1.35, 1]))
    show = [('fixed', GREY, 'Fixed schedule'), ('cf', NEED, 'Continuous flooding'),
            ('ww_perfect', BLUE, 'Water Wise')]
    n_days = PARAMS['presat_days'] + PARAMS['crop_days']             # 127-day simulated season
    stop = n_days - PARAMS['cutoff_days'] + 0.5                       # irrigation stops after this day
    for reg, col, lab in show:
        x = d[d.regime == reg]
        ax1.plot(x.day, x.level_mm.clip(lower=-300), color=col, linewidth=2.2 if reg == 'ww_perfect' else 1.8,
                 label=lab)
        ax2.plot(x.day, x.irrigation_mm.cumsum(), color=col, linewidth=2.2 if reg == 'ww_perfect' else 1.8)
        ax2.text(n_days + 1.5, x.irrigation_mm.sum(), f'{lab} {x.irrigation_mm.sum():,.0f} mm',
                 va='center', color=INK, fontsize=10.5, clip_on=False)
    ax1.legend(loc='lower right', bbox_to_anchor=(1.0, 0.0), frameon=False, fontsize=10, ncol=3,
               labelcolor=INK, handlelength=1.6)
    ax1.axhline(-150, color=ORANGE, linewidth=1, linestyle='--')
    ax1.text(2, -165, 'Safe AWD limit (15 cm below surface)', color=ORANGE, fontsize=10, va='top')
    ax1.axhline(0, color=GRID, linewidth=1)
    r = d[d.regime == 'fixed']
    ax1b = ax1.twinx()
    ax1b.bar(r.day, r.rain_mm, color=BLUE, alpha=0.25, width=0.9)
    ax1b.set_ylim(150, 0)
    ax1b.set_yticks([0, 50])
    ax1b.tick_params(length=0, labelsize=9)
    ax1b.set_ylabel('Rain (mm/day, inverted)', color=MUTED, fontsize=9)
    ax1b.yaxis.set_label_coords(1.035, 0.70)
    for sp in ax1b.spines.values():
        sp.set_visible(False)
    ax1.set_ylim(-320, 200)
    ax1.set_ylabel('Water level (mm)')
    ax2.set_ylabel('Irrigation (mm)')
    ax2.set_xlabel('Day of season (day 1 = 1 Feb)')
    for ax in (ax1, ax2):
        for sp in ['top', 'right', 'left']:
            ax.spines[sp].set_visible(False)
        ax.grid(axis='y', color=GRID, linewidth=1)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        ax.axvspan(0.5, 15.5, color='#f2f2ee', zorder=0)
        ax.axvspan(stop, n_days + 0.5, color='#f2f2ee', zorder=0)
    ax2.set_xlim(0.5, n_days + 0.5)
    ax2.text(8, ax2.get_ylim()[1], 'Land\nsoaking', ha='center', va='top', color=MUTED, fontsize=9.5)
    ax2.text((stop + n_days + 0.5) / 2, 1180, 'No irrigation in the\nlast 28 days (supply\n'
             'stops; rain still\nfills the field)', ha='center', va='top', color=MUTED, fontsize=9)
    ax1.text(17, -235, 'Water Wise at -300 mm: soil below saturation (land soaking)',
             color=MUTED, fontsize=9.5, va='bottom')
    ww = summ.loc[(season, 'ww_perfect')]
    ax1.set_title('Water Wise lets the field dry between irrigations, so more rain is stored instead of spilling',
                  loc='left', fontsize=14, fontweight='bold', color=INK, pad=30)
    ax1.text(0, 1.06, f'Simulated paddy water balance, {season.split(" ")[0].lower()}-season {year} '
             f'(ERA5 rain and ET0, Muda). 10-year mean saving vs fixed schedule: '
             f'{ww.saving_vs_fixed_pct:.0f}%, vs continuous flooding: {ww.saving_vs_cf_pct:.0f}%',
             transform=ax1.transAxes, fontsize=10.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(FIG / 'fig4_simulated_water_balance.png', bbox_inches='tight', facecolor='white')
    plt.close(fig)


SENS_LABELS = [('base', 'Base'), ('perc=1.0', 'Seepage + percolation 1 mm/day'),
               ('perc=5.0', 'Seepage + percolation 5 mm/day'), ('sat_deficit=100.0', 'Soaking volume 100 mm'),
               ('sat_deficit=300.0', 'Soaking volume 300 mm'), ('spill=100.0', 'Bund overflow depth 100 mm'),
               ('spill=200.0', 'Bund overflow depth 200 mm'), ('sy=0.05', 'Storage coefficient 0.05 (about 1 day to -15 cm)'),
               ('sy=0.18', 'Storage coefficient 0.18'), ('sy=0.3', 'Storage coefficient 0.30 (about a week)'),
               ('kc_crop=1.0', 'Kc 1.0'), ('kc_crop=1.2', 'Kc 1.2'),
               ('rain_scale=0.83', 'ERA5 rain x 0.83 (station bias)'),
               ('start_1Apr_1Oct', 'Seasons start 1 Apr and 1 Oct (pilot timing)')]


def write_appendix_tables(summ, sens, spells, dist):
    """Markdown versions of Tables H3 and H4, rounded once from the unrounded values."""
    f1 = lambda v: f'{v:.1f}'
    lines = ['| Season | Regime | Irrigation (mm) | Irrigation (m3/ha) | Litres per 2.12 ha farm per season | '
             'Days irrigated | Stress days | Bund overflow (mm) | Saving vs fixed | Saving vs continuous flooding |',
             '|---|---|---|---|---|---|---|---|---|---|']
    for (season, reg), r in summ.iterrows():
        sf = '-' if reg == 'fixed' else f1(r.saving_vs_fixed_pct) + '%'
        sc = '-' if reg in ('fixed', 'cf') else f1(r.saving_vs_cf_pct) + '%'
        lines.append(f'| {season.split()[0]} | {LABELS[reg]} | {r.irrigation_mm:,.0f} | {r.irrigation_m3_ha:,.0f} | '
                     f'{r.irrigation_mm * L_PER_MM / 1000:,.0f} thousand | {f1(r.days_irrigated)} | '
                     f'{f1(r.stress_days)} | {r.spill_mm:,.0f} | {sf} | {sc} |')
    lines += ['', '| Change from base | Main season | Off-season |', '|---|---|---|']
    for key, lab in SENS_LABELS:
        x = sens[sens.test == key].set_index(['season', 'regime']).saving_vs_cf_pct
        cell = lambda s: f"{f1(x[(s, 'ww_perfect')])}% / {f1(x[(s, 'ww_none')])}%"
        lines.append(f'| {lab} | {cell("Main (Aug-Dec)")} | {cell("Off (Feb-Jun)")} |')
    ww = sens[sens.regime != 'cf']
    lines += ['', f'Saving range across tests: {ww.saving_vs_cf_pct.min():.1f}% to {ww.saving_vs_cf_pct.max():.1f}%; '
              f'max stress days {sens.stress_days.max():.1f}.',
              f'Non-flooded spells (WW perfect, crop days): {spells["spells"]}, mean {spells["mean_days"]:.1f} d, '
              f'median {spells["median_days"]:.0f} d, max {spells["max_days"]} d; mean drop on dry days '
              f'{spells["mean_drop_mm_day"]:.1f} mm/day. Station distance {dist:.1f} km.']
    (OUT / 'sim_appendix_h_tables.md').write_text('\n'.join(lines) + '\n', encoding='utf8')


def main():
    era = load_era5()
    p = PARAMS
    res, daily = run_all(era, p, keep_daily=True)
    summ = summarise(res)
    res.to_csv(OUT / 'sim_season_results_by_year.csv', index=False, float_format='%.2f')
    summ.to_csv(OUT / 'sim_season_summary.csv', float_format='%.2f')

    # Simulated daily water-level series (all regimes; noisy forecast = seed 0 run)
    daily.to_csv(OUT / 'sim_daily_water_balance.csv', index=False, float_format='%.2f')
    # Simulated water-usage records: litres per 2.12 ha farm per day
    use = daily[['date', 'season', 'year', 'regime', 'day', 'phase', 'irrigation_mm']].copy()
    use.insert(0, 'plot_id', 'MUDA-2.12HA')
    use['litres'] = (use.irrigation_mm * L_PER_MM).round(0)
    use['m3'] = (use.litres / 1000).round(2)
    use.to_csv(OUT / 'sim_water_usage_records.csv', index=False, float_format='%.2f')
    sensor_readings(era, p).to_csv(OUT / 'sim_sensor_readings.csv', index=False)

    # Parameter sensitivity of the Water Wise saving (perfect and sensor-only bound)
    sens = []
    tests = [('base', {})] + [(f'perc={v}', {'perc': v}) for v in (1.0, 5.0)] \
        + [(f'sat_deficit={v}', {'sat_deficit': v}) for v in (100.0, 300.0)] \
        + [(f'spill={v}', {'spill': v}) for v in (100.0, 200.0)] \
        + [(f'sy={v}', {'sy': v}) for v in (0.05, 0.18, 0.30)] \
        + [(f'kc_crop={v}', {'kc_crop': v}) for v in (1.0, 1.2)]         + [('rain_scale=0.83', {'rain_scale': round(STATION['mean_2014_2023'] / 2722.5, 2)})]
    tests.append(('start_1Apr_1Oct', {}))
    for name, change in tests:
        shifted = {'Main (Aug-Dec)': 10, 'Off (Feb-Jun)': 4} if name == 'start_1Apr_1Oct' else None
        sm = summarise(run_all(era, dict(p, **change), seeds=5, seasons=shifted))
        for season in SEASONS:
            for reg in ('cf', 'ww_perfect', 'ww_noisy', 'ww_none'):
                r = sm.loc[(season, reg)]
                sens.append(dict(test=name, season=season, regime=reg, irrigation_mm=r.irrigation_mm,
                                 saving_vs_fixed_pct=r.saving_vs_fixed_pct, saving_vs_cf_pct=r.saving_vs_cf_pct,
                                 stress_days=r.stress_days))
    pd.DataFrame(sens).to_csv(OUT / 'sim_sensitivity.csv', index=False, float_format='%.2f')

    skip = skip_days_sensitivity(era)
    skip.round({'main_pct': 1, 'off_pct': 1}).to_csv(OUT / 'skip_days_sensitivity.csv', index=False)
    corrected_skip_by_year(era).to_csv(ROOT / 'muda_skip_days_by_year.csv')

    cmp_, ann, days = era5_vs_station(era)
    cmp_.to_csv(OUT / 'era5_vs_station.csv', index=False, float_format='%.1f')

    figure(daily, summ)

    spells = dry_spells(daily, p)
    dist = station_distance_km()
    pd.DataFrame([dict(spells, station_distance_km=dist)]).to_csv(OUT / 'sim_drawdown_check.csv', index=False,
                                                                  float_format='%.2f')
    write_appendix_tables(summ, pd.DataFrame(sens), spells, dist)

    pd.set_option('display.width', 200)
    pd.set_option('display.max_columns', 20)
    print(summ.round(1))
    print(skip.round(1))
    print(cmp_.round(1))
    print('ERA5 rain days >=1 mm:', days.to_dict())
    print('dry spells:', spells, 'station distance km:', round(dist, 1))


if __name__ == '__main__':
    main()
