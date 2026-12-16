"""Water Wise architecture diagram (data up, control down).

Run:  python revision/design/fig_architecture.py  ->  revision/design/fig_architecture.png
Drawn for a 16 cm print width.
"""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).parent
BLUE, BLUE_L, GREY_L, INK, MUTED, CTRL = '#2a78d6', '#e6f0fb', '#f1f1ec', '#111111', '#555555', '#b5531f'
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Segoe UI', 'Arial', 'DejaVu Sans'],
                     'savefig.dpi': 200})

fig, ax = plt.subplots(figsize=(8.6, 7.4))
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis('off')


def box(x, y, w, h, title, body='', fc=BLUE_L, ec=BLUE, ls='-', tsize=9.5, bsize=8.3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.2',
                                fc=fc, ec=ec, lw=1.2, ls=ls))
    ax.text(x + 1.2, y + h - 1.4, title, fontsize=tsize, fontweight='bold', color=INK, va='top')
    if body:
        ax.text(x + 1.2, y + h - 5.0, body, fontsize=bsize, color=INK, va='top', linespacing=1.35)


def arrow(x0, y0, x1, y1, color, ls='-'):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle='-|>', mutation_scale=14,
                                 color=color, lw=1.8, ls=ls))


# layer labels on the left
for y, lab in [(88, 'Application'), (63, 'Processing'), (40, 'Network'), (14, 'Perception')]:
    ax.text(0, y, lab, rotation=90, fontsize=9.5, color=MUTED, va='center', ha='left', fontweight='bold')

# Application
box(5, 80, 42, 16, 'Farmer', 'SMS / WhatsApp in Bahasa Malaysia\non a basic phone: "Skip irrigation\ntoday: rain expected"')
box(51, 80, 44, 16, 'Cooperative and MADA', 'Web dashboard: water use per plot\n(cooperative); area totals only,\nanonymised (MADA)')

# Processing (cloud)
box(5, 52, 62, 23, 'Cloud server (held by the cooperative)',
    'LoRaWAN network server and MQTT over TLS\n'
    'Rules engine: open the inlet only if the water\n'
    'level is below the AWD threshold AND no significant\n'
    'rain is forecast; else advise "skip"\n'
    'Farmer-owned data store (PDPA 2010)')
box(71, 52, 24, 23, 'Free outside data', 'ERA5 reanalysis\nSMAP soil moisture\nMET Malaysia forecast\n(data.gov.my API)\n\nfills plots with\nno node', fc=GREY_L, ec='#9a9a90')
arrow(71, 63.5, 67.6, 63.5, '#9a9a90')

# Network
box(5, 32, 90, 12, 'Cooperative LoRaWAN gateway (one per cluster of farms)',
    'Outdoor gateway at the cooperative office, AS923 band, range of several km over flat paddy\n'
    'Backhaul to the cloud over 4G or Ethernet; keeps working when farm-level Wi-Fi does not exist')

# Perception: anchor nodes and virtual plots
box(5, 2, 50, 24, 'Field node on an anchor plot',
    'ESP32 + RFM95W LoRa radio\nUltrasonic water level in AWD tube\nSoil moisture (drained phases)\n'
    'Motorised inlet valve or gate\nSolar panel + battery, IP65 box')
box(58, 11, 37, 15.5, 'Local fallback at the node',
    'Link lost: keep the last safe rule;\nclose the valve at the bund limit\nor after a maximum open time;\n'
    'manual override always works', fc='#fbeee6', ec=CTRL, bsize=7.9)
for i, x in enumerate((58, 71, 84)):
    ax.add_patch(FancyBboxPatch((x, 1.2), 11, 5.6, boxstyle='round,pad=0.3,rounding_size=1',
                                fc='white', ec='#9a9a90', lw=1, ls='--'))
    ax.text(x + 5.5, 4, 'virtual\nplot', fontsize=7.6, color=MUTED, ha='center', va='center')

# data up (blue) and control down (orange, dashed)
arrow(18, 26.6, 18, 31.4, BLUE); arrow(18, 44.6, 18, 51.4, BLUE); arrow(18, 75.6, 18, 79.4, BLUE)
arrow(40, 31.4, 40, 26.6, CTRL, '--'); arrow(40, 51.4, 40, 44.6, CTRL, '--'); arrow(40, 79.4, 40, 75.6, CTRL, '--')
ax.plot([55.4, 57.6], [18.5, 18.5], color=CTRL, lw=1.5)
ax.text(58, 9.2, 'No-node plots: estimated from nearest anchor + outside data',
        fontsize=7.6, color=MUTED, va='center')
arrow(73, 79.4, 73, 75.6, CTRL, '--')
ax.text(19, 29, 'readings', fontsize=7.8, color=BLUE, va='center')
ax.text(41, 29, 'valve command', fontsize=7.8, color=CTRL, va='center')
ax.text(19, 77.5, 'advice', fontsize=7.8, color=BLUE, va='center')
ax.text(41, 77.5, 'farmer reply (e.g. "OK")', fontsize=7.8, color=CTRL, va='center')
ax.text(74, 77.5, 'officer settings', fontsize=7.8, color=CTRL, va='center')

# legend
ax.plot([62, 68], [99, 99], color=BLUE, lw=2); ax.text(69, 99, 'data (up)', fontsize=8.3, va='center', color=INK)
ax.plot([80, 86], [99, 99], color=CTRL, lw=2, ls='--'); ax.text(87, 99, 'control (down)', fontsize=8.3, va='center', color=INK)

fig.savefig(OUT / 'fig_architecture.png', bbox_inches='tight', facecolor='white')
