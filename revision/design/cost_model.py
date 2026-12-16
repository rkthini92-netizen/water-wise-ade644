"""Water Wise - bill of materials, inlet sizing and small-vs-large cost comparison (RM). Round 2.

Run:  python revision/design/cost_model.py
Writes (in revision/design/): bom.csv, inlet_sizing.csv, cost_comparison.csv, sim_sensitivity_cost.csv,
pilot_budget.csv, fig_cost_per_farm.png.

Every price is a low-high range of listed prices seen on 28 Nov 2026 at the source URL given
(Lazada Malaysia search results unless stated), before shipping. Listed prices change daily.
Planning values that are not prices are marked ASSUMPTION; each is stated in Appendix I.
"""
from math import ceil, pi, sqrt
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

OUT = Path(__file__).parent
LZ = 'https://www.lazada.com.my/catalog/?q='
HA_PER_FARM = 2.12                  # MADA average farm size, Ali, Kamaruddin & Mohd Saad (2012), p. 19-34

# ---------------------------------------------------------------- inlet sizing
# Orifice flow Q = Cd * A * sqrt(2 g h); Cd = 0.61 (USBR Water Measurement Manual, ch. 9, submerged orifices).
# Need: the simulation's largest supply rate, 22.46 mm/day (data worker, Appendix H), over one 2.12 ha farm.
CD, G = 0.61, 9.81
NEED_MM_DAY = 22.46
need_ls = NEED_MM_DAY / 1000 * HA_PER_FARM * 10000 / 86400 * 1000
HEADS = (0.10, 0.15, 0.20)          # ASSUMPTION: canal level above the field-side water, m (tested range)
OPENINGS = {'2-inch pipe (50 mm bore)': pi * 0.05 ** 2 / 4,
            '3-inch pipe (75 mm bore)': pi * 0.075 ** 2 / 4,
            '4-inch pipe (100 mm bore)': pi * 0.10 ** 2 / 4}
rows = []
for name, a in OPENINGS.items():
    for h in HEADS:
        q = CD * a * sqrt(2 * G * h) * 1000
        rows.append(dict(opening=name, head_m=h, flow_L_s=q,
                         mm_per_day_on_2_12_ha=q / 1000 * 86400 / (HA_PER_FARM * 10000) * 1000,
                         meets_need=q >= need_ls))
sizing = pd.DataFrame(rows)
sizing.round(2).to_csv(OUT / 'inlet_sizing.csv', index=False)

# ---------------------------------------------------------------- prices (RM)
# (item, function, low, high, source, note)
PIPE_FT = (4.50, 17.10)             # 4-inch (110 mm) uPVC pipe, per foot
PIPE_SRC = LZ + 'pvc+pipe+4+inch+110mm'
INLET_PIPE_FT = 2 / 0.3048          # ASSUMPTION: 2 m of 4-inch pipe through the bund
NODE = [
    ('ESP32 development board', 'Node controller', 12.50, 19.90,
     LZ + 'esp32+devkit+v1', 'Malaysia-shipped listings (Penang RM12.50, Selangor RM19.90)'),
    ('RFM95W LoRa radio module', 'LoRaWAN link to the cooperative gateway', 29.79, 48.70,
     LZ + 'rfm95w', 'China-shipped listings; element14 Malaysia lists RFM95W-915S2 at RM95.25'),
    ('LoRa antenna, 915 MHz band, SMA', 'Antenna for the radio', 9.82, 21.94,
     LZ + '915mhz+lora+antenna+sma', 'China-shipped listings'),
    ('JSN-SR04T waterproof ultrasonic sensor', 'Water level in the AWD tube', 19.90, 32.90,
     LZ + 'jsn-sr04t', 'Malaysia-shipped listings (Penang RM19.90, Terengganu RM32.90)'),
    ('Capacitive soil moisture sensor v1.2', 'Soil moisture when the field is drained', 4.00, 7.12,
     LZ + 'capacitive+soil+moisture+sensor+v1.2', 'Malaysia-shipped listings'),
    ('12 V linear actuator, 300 mm stroke, 750 N', 'Lifts and lowers the inlet slide gate', 83.40, 218.12,
     LZ + '12v+linear+actuator+300mm', 'China RM83.40; Selangor RM218.12'),
    ('Slide-gate plate, 3 mm aluminium or mild steel', 'Closes the 4-inch inlet', 15.00, 22.00,
     LZ + 'aluminium+plate+3mm+300x300', 'Selangor: aluminium 200x250x3 mm RM15; mild steel 1 ft x 1 ft x 3 mm RM22'),
    ('4-inch uPVC inlet pipe, 2 m', 'Inlet through the bund', PIPE_FT[0] * INLET_PIPE_FT, PIPE_FT[1] * INLET_PIPE_FT,
     PIPE_SRC, 'RM4.50-17.10 per foot; 2 m length is an ASSUMPTION'),
    ('2-channel relay module, optocoupled', 'Reverses the actuator to open or close', 2.50, 11.32,
     LZ + '2+channel+relay+module+5v+optocoupler', 'Malaysia-shipped listings'),
    ('LM2596 12 V to 5 V buck converter', 'Powers the ESP32 from the 12 V battery', 3.60, 5.60,
     LZ + 'lm2596+buck+converter', 'Malaysia-shipped listings'),
    ('ESP32 screw-terminal expansion board', 'Replaces the breadboard; screw terminals', 7.43, 16.42,
     LZ + 'esp32+devkit+v1', 'Negeri Sembilan listing RM15.50; China listings RM7.43-16.42'),
    ('IP65 ABS enclosure, about 150-200 mm', 'Weatherproof housing for the electronics', 15.82, 24.29,
     LZ + 'ip65+waterproof+enclosure+box+200x150', 'Selangor listings'),
    ('20 W solar panel with PWM charge controller (kit)', 'Charges the battery', 97.26, 124.03,
     LZ + 'solar+panel+20w+12v', 'Selangor kit RM97.26; China kits to RM124.03'),
    ('12 V 7 Ah sealed lead-acid battery', 'Night-time and cloudy-day power', 32.00, 45.90,
     LZ + '12v+7ah+sealed+lead+acid+battery', 'Malaysia-shipped listings'),
    ('AWD tube, 4-inch uPVC, 60 cm', 'Perforated tube for the level sensor', 2 * PIPE_FT[0], 2 * PIPE_FT[1],
     PIPE_SRC, 'Two feet of pipe (ASSUMPTION): longer than the 30 cm IRRI tube so the level can be followed below -15 cm during land soaking'),
]
INLET_ITEMS = ('12 V linear actuator', 'Slide-gate plate', '4-inch uPVC inlet pipe', '2-channel relay')
MODEM_4G = ('SIMCom A7670 4G LTE Cat-1 module', 'Own 4G link (single-farm kit only)', 79.98, 106.44,
            LZ + 'a7670+4g+lte+module', 'China-shipped listings')
GATEWAY = ('Dragino DLOS8 outdoor LoRaWAN gateway, AS923', 'Cooperative gateway, 4G/Ethernet backhaul',
           1750.00, 2199.00, 'https://myduino.com/product/drg-027/ ; https://myduino.com/product/drg-017/',
           'Myduino: DLOS8 RM1,750 (price to be confirmed with supplier); DLOS8-EC25 (4G) RM2,199')
OTHER = [  # not in the node total
    ('Submersible pressure level transmitter, 4-20 mA / RS485', 'Fallback level sensor if the ultrasonic fails in the tube',
     100.53, 196.43, LZ + 'submersible+water+level+sensor+0-1m+pressure+transmitter', 'Selangor RM100.53; China RM196.43'),
    ('Float level switch', 'Simplest fallback: one trigger level only', 10.99, 15.71,
     LZ + 'submersible+water+level+sensor+0-1m+pressure+transmitter', 'Selangor listings'),
    ('Weir plate, 3 mm aluminium or mild steel (pilot plots)', 'Measures water delivered at the inlet', 15.00, 22.00,
     LZ + 'aluminium+plate+3mm+300x300', 'Same plate as the gate; notch cut by hand'),
    ('Rejected: 12 V motorised ball valve, 2-inch', 'Too small: 2.1 L/s at 15 cm head (inlet_sizing.csv)', 104.04, 143.82,
     LZ + '12v+motorized+ball+valve+2+inch', 'No 4-inch 12 V motorised valve was found on 28 Nov 2026'),
]

# Running costs per year (RM)
SIM_PLANS = {'phone plan': 30 * 12,                    # CelcomDigi Prepaid 5G Hyper, RM30 per month (50 GB)
             'data-only': 10 * 365 / 30}               # unifi UNI5G WOW, RM10 per 30 days (10 GB)
SERVER_YEAR = (32.90 * 12, 60.00 * 12)  # Shinjiru VPS Pro RM32.90/mo ; Exabytes NVMe C2 RM60/mo (2 vCPU, 4 GB)
SMS_PRICE = (0.105, 0.125)          # iSMS Malaysia: RM0.105 (20,000-credit tier) to RM0.125 (1,000 credits)
SMS_PER_YEAR = 153 + 150            # ASSUMPTION: at most one SMS per season day (proposal Appendix E)
YEARS = 5                           # ASSUMPTION: hardware life
LABOUR_DAY = 65.38                  # Minimum Wages Order 2024: RM1,700/month = RM65.38/day (6-day week)


def maint_per_year(i):              # ASSUMPTION: battery and both sensors replaced every 2 years
    parts = [r for r in NODE if r[0].startswith(('12 V 7 Ah', 'JSN-SR04T', 'Capacitive'))]
    return sum(r[i] for r in parts) / 2


def total(rows, i):
    return sum(r[i] for r in rows)


node = (total(NODE, 2), total(NODE, 3))
lora_parts = [r for r in NODE if r[0].startswith(('RFM95W', 'LoRa antenna'))]
kit_rows = [r for r in NODE if r not in lora_parts] + [MODEM_4G]
kit = (total(kit_rows, 2), total(kit_rows, 3))
monitor_rows = [r for r in NODE if not r[0].startswith(INLET_ITEMS)]
monitor = (total(monitor_rows, 2), total(monitor_rows, 3))
maint = (maint_per_year(2), maint_per_year(3))
gw = (GATEWAY[2], GATEWAY[3])


def cases_for(sim):
    """Return list of (case, farms, ha, capex(lo,hi), running(lo,hi)) for one SIM cost per year."""
    out = [('(a1) Single farm, own 4G kit', 1, 1, kit, (sim + maint[0], sim + maint[1])),
           ('(a2) Single farm, own gateway', 1, 1, (node[0] + gw[0], node[1] + gw[1]),
            (sim + maint[0], sim + maint[1]))]
    for n, k in ((10, 1), (50, 1), (200, 1), (50, 3), (50, 5)):
        nodes = ceil(n / k)
        label = f'(b) Cooperative, {n} farms' + ('' if k == 1 else f', 1 node per {k} farms')
        out.append((label, n, n,
                    (nodes * node[0] + gw[0], nodes * node[1] + gw[1]),
                    tuple(sim + SERVER_YEAR[b] + n * SMS_PER_YEAR * SMS_PRICE[b] + nodes * maint[b] for b in (0, 1))))
    out.append(('(c) Estate, 200 plots (424 ha)', 1, 200,
                (200 * node[0] + gw[0], 200 * node[1] + gw[1]),
                tuple(sim + SERVER_YEAR[b] + 200 * maint[b] for b in (0, 1))))
    return out


def evaluate(sim_lo, sim_hi):
    rows = []
    for (case, farms, plots, capex, run), (_, _, _, _, run_hi) in zip(cases_for(sim_lo), cases_for(sim_hi)):
        for bound, b, r in (('low', 0, run[0]), ('high', 1, run_hi[1])):
            per_plot_capex, per_plot_run = capex[b] / plots, r / plots
            rows.append(dict(case=case, bound=bound, farms=farms,
                             capex_per_farm=capex[b] / farms, running_per_farm_year=r / farms,
                             capex_per_ha=per_plot_capex / HA_PER_FARM,
                             running_per_ha_year=per_plot_run / HA_PER_FARM,
                             five_year_per_ha=(per_plot_capex + YEARS * per_plot_run) / HA_PER_FARM,
                             season_fee_running=r / farms / 2,
                             season_fee_full=(capex[b] / farms / YEARS + r / farms) / 2))
    return pd.DataFrame(rows)


# main table: low bound = cheap parts + data-only SIM; high bound = dear parts + phone plan
res = evaluate(SIM_PLANS['data-only'], SIM_PLANS['phone plan'])
res.round(2).to_csv(OUT / 'cost_comparison.csv', index=False)

# SIM sensitivity: ratio of single-farm cost per ha to the estate's, for each plan
sens = []
for plan, sim in SIM_PLANS.items():
    r = evaluate(sim, sim).set_index(['case', 'bound']).five_year_per_ha
    est = r['(c) Estate, 200 plots (424 ha)']
    for case in ('(a1) Single farm, own 4G kit', '(a2) Single farm, own gateway', '(b) Cooperative, 50 farms'):
        c = r[case]
        sens.append(dict(sim_plan=plan, sim_RM_per_year=round(sim, 2), case=case,
                         five_year_per_ha_low=c['low'], five_year_per_ha_high=c['high'],
                         ratio_to_estate_min=min(c['low'] / est['low'], c['high'] / est['high']),
                         ratio_to_estate_max=max(c['low'] / est['low'], c['high'] / est['high'])))
sens = pd.DataFrame(sens)
sens.round(2).to_csv(OUT / 'sim_sensitivity_cost.csv', index=False)

bom = pd.DataFrame([dict(item=r[0], function=r[1], low_RM=round(r[2], 2), high_RM=round(r[3], 2), source=r[4], note=r[5])
                    for r in NODE + [MODEM_4G, GATEWAY] + OTHER])
bom.to_csv(OUT / 'bom.csv', index=False)

pd.set_option('display.width', 220)
print(f'Need {need_ls:.2f} L/s for {NEED_MM_DAY} mm/day on {HA_PER_FARM} ha')
print(sizing.round(2).to_string())
print(f'Node RM{node[0]:.2f}-{node[1]:.2f}; monitor-only RM{monitor[0]:.2f}-{monitor[1]:.2f}; '
      f'4G kit RM{kit[0]:.2f}-{kit[1]:.2f}; maintenance RM{maint[0]:.2f}-{maint[1]:.2f}/yr; '
      f'SIM data-only RM{SIM_PLANS["data-only"]:.2f}/yr')
print(res.round(0).to_string())
print(sens.round(2).to_string())

# ---------------------------------------------------------------- pilot budget (roadmap, Phase 1)
PAIRS, PILOT_DAYS = 10, 150         # ASSUMPTION: one season of 150 days
LABOUR_DAYS_PER_PLOT = 1            # ASSUMPTION: 1 worker-day per plot (fit tube and weir, crop cut)
us = [r for r in NODE if r[0].startswith('JSN-SR04T')][0]
tube = [r for r in NODE if r[0].startswith('AWD tube')][0]
weir = [r for r in OTHER if r[0].startswith('Weir plate')][0]
pilot = [
    ('Full field nodes with inlet gate (Water Wise plots)', PAIRS, *node),
    ('Monitor-only nodes, no gate (farmer-practice plots)', PAIRS, *monitor),
    ('Inlet-weir level sensors (JSN-SR04T), all plots', 2 * PAIRS, us[2], us[3]),
    ('Weir plates, all plots', 2 * PAIRS, weir[2], weir[3]),
    ('Labour, 1 worker-day per plot at the minimum wage', 2 * PAIRS * LABOUR_DAYS_PER_PLOT, LABOUR_DAY, LABOUR_DAY),
    ('Cooperative gateway', 1, *gw),
    ('Gateway SIM, 6 months', 1, SIM_PLANS['data-only'] / 2, SIM_PLANS['phone plan'] / 2),
    ('SMS to 10 farmers, one season', PAIRS, PILOT_DAYS * SMS_PRICE[0], PILOT_DAYS * SMS_PRICE[1]),
]
pb = pd.DataFrame([dict(item=i, qty=q, unit_low=l, unit_high=h, total_low=q * l, total_high=q * h)
                   for i, q, l, h in pilot])
pb.loc[len(pb)] = dict(item='TOTAL', qty=None, unit_low=None, unit_high=None,
                       total_low=pb.total_low.sum(), total_high=pb.total_high.sum())
pb.round(2).to_csv(OUT / 'pilot_budget.csv', index=False)
print(pb.round(0).to_string())
fallback = [r for r in OTHER if r[0].startswith('Submersible')][0]
print(f'Phase 0: 2 nodes RM{2*node[0]:.0f}-{2*node[1]:.0f} + pressure sensor RM{fallback[2]:.0f}-{fallback[3]:.0f}'
      f' = RM{2*node[0]+fallback[2]:.0f}-{2*node[1]+fallback[3]:.0f}; gateway RM{gw[0]:.0f}-{gw[1]:.0f}')
r50 = res.set_index(['case', 'bound'])
print('Phase 2: 40 nodes', round(40 * node[0]), round(40 * node[1]), '; running 50 farms/yr',
      round(r50.loc[('(b) Cooperative, 50 farms', 'low'), 'running_per_farm_year'] * 50),
      round(r50.loc[('(b) Cooperative, 50 farms', 'high'), 'running_per_farm_year'] * 50))

# ---------------------------------------------------------------- figure
BLUE, LBLUE, GREY, INK, MUTED, GRID = '#2a78d6', '#8db8ea', '#c3c3b8', '#111111', '#555555', '#e3e3e3'
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Segoe UI', 'Arial', 'DejaVu Sans'],
                     'font.size': 11, 'axes.edgecolor': GRID, 'xtick.color': MUTED, 'ytick.color': MUTED,
                     'savefig.dpi': 200})
order = ['(a1) Single farm, own 4G kit', '(a2) Single farm, own gateway', '(b) Cooperative, 10 farms',
         '(b) Cooperative, 50 farms', '(b) Cooperative, 200 farms', '(b) Cooperative, 50 farms, 1 node per 5 farms',
         '(c) Estate, 200 plots (424 ha)']
labels = ['Single farm,\nown 4G kit', 'Single farm,\nown gateway', 'Cooperative\n10 farms', 'Cooperative\n50 farms',
          'Cooperative\n200 farms', 'Cooperative\n50 farms,\n1 node per 5', 'Large estate\n(424 ha)']
lo = res[res.bound == 'low'].set_index('case').loc[order, 'five_year_per_ha']
hi = res[res.bound == 'high'].set_index('case').loc[order, 'five_year_per_ha']
mid = (lo + hi) / 2
fig, ax = plt.subplots(figsize=(11, 5.4))
x = range(len(order))
ax.bar(x, mid, width=0.56, color=[GREY, GREY, BLUE, BLUE, BLUE, LBLUE, GREY], zorder=2)
ax.errorbar(x, mid, yerr=[mid - lo, hi - mid], fmt='none', ecolor=INK, elinewidth=1.2, capsize=5, zorder=3)
for i, (l, h) in enumerate(zip(lo, hi)):
    ax.text(i, h + 70, f'RM{l:,.0f}-{h:,.0f}', ha='center', color=INK, fontsize=10)
ax.set_xticks(list(x), labels, fontsize=10)
ax.set_ylim(0, hi.max() * 1.15)
ax.text(-0.05, 1.0, 'RM per ha', transform=ax.transAxes, color=MUTED, ha='right')
ax.set_title("Sharing one gateway brings a smallholder's cost close to an estate's", loc='left', fontsize=15,
             fontweight='bold', color=INK, pad=30)
ax.text(0, 1.04, f'5-year cost per hectare (hardware + running), RM, {HA_PER_FARM} ha Muda farm; bars span '
        'parts prices and SIM plans, 28 Nov 2026', transform=ax.transAxes, fontsize=10.5, color=MUTED)
for s in ['top', 'right', 'left']:
    ax.spines[s].set_visible(False)
ax.grid(axis='y', color=GRID, linewidth=1); ax.set_axisbelow(True); ax.tick_params(length=0)
fig.tight_layout()
fig.savefig(OUT / 'fig_cost_per_farm.png', bbox_inches='tight', facecolor='white')
