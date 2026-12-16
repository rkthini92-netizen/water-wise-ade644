"""Simple labelled icons for the new §8 components (no product photos).

Run:  python revision/design/fig_icons.py  ->  revision/design/icon_*.png
"""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Polygon

OUT = Path(__file__).parent
BLUE, WATER, SOIL, INK, MUTED, BOX = '#2a78d6', '#9cc3ee', '#b89a74', '#111111', '#555555', '#e9e9e2'
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Segoe UI', 'Arial', 'DejaVu Sans'],
                     'savefig.dpi': 200})


def canvas():
    fig, ax = plt.subplots(figsize=(2.4, 2.4))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis('off'); ax.set_aspect('equal')
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches='tight', facecolor='white'); plt.close(fig)


# 1. Ultrasonic water-level sensor over a perforated AWD tube
fig, ax = canvas()
ax.add_patch(Rectangle((0, 0), 10, 4, fc=SOIL, ec='none'))
ax.add_patch(Rectangle((0, 4), 10, 1.2, fc=WATER, ec='none'))           # ponded water
ax.add_patch(Rectangle((3.8, 1), 2.4, 6.2, fc='white', ec=INK, lw=1.2))  # tube
ax.add_patch(Rectangle((3.85, 1.05), 2.3, 4.15, fc=WATER, ec='none'))    # water inside tube
for y in (1.6, 2.4, 3.2):
    for x in (4.2, 5.8):
        ax.add_patch(Circle((x, y), 0.18, fc=INK))                     # perforations
ax.add_patch(FancyBboxPatch((3.3, 7.4), 3.4, 1.1, boxstyle='round,pad=0.1', fc=BLUE, ec=INK))
ax.annotate('', xy=(5, 5.3), xytext=(5, 7.3), arrowprops=dict(arrowstyle='<->', color=INK, lw=1))
ax.text(5, 9.3, 'Ultrasonic level sensor', ha='center', fontsize=8.5, color=INK, fontweight='bold')
ax.text(5, -0.9, 'perforated AWD tube', ha='center', fontsize=8, color=MUTED)
save(fig, 'icon_awd_level_sensor.png')

# 2. Motorised valve on the plot-inlet pipe through the bund
fig, ax = canvas()
ax.add_patch(Polygon([(3, 0.5), (4.5, 5), (5.5, 5), (7, 0.5)], fc=SOIL, ec='none'))   # bund
ax.add_patch(Rectangle((0, 2), 10, 1.2, fc='#d9d9d9', ec=INK, lw=1))                   # pipe
ax.add_patch(Rectangle((0, 2.05), 2.2, 1.1, fc=WATER, ec='none'))
ax.add_patch(Circle((1.6, 2.6), 0.0))
ax.add_patch(FancyBboxPatch((7.4, 3.3), 1.6, 1.6, boxstyle='round,pad=0.1', fc=BLUE, ec=INK))  # actuator
ax.add_patch(Rectangle((7.9, 1.8), 0.6, 1.6, fc='#9a9a90', ec=INK))                         # valve body
ax.text(5, 8.6, 'Motorised inlet valve', ha='center', fontsize=8.5, color=INK, fontweight='bold')
ax.text(1.1, 3.8, 'canal', ha='center', fontsize=8, color=MUTED)
ax.text(5, 5.5, 'bund', ha='center', fontsize=8, color=MUTED)
ax.text(8.2, 5.5, '12 V', ha='center', fontsize=8, color=MUTED)
ax.text(5, -0.6, 'plot inlet pipe', ha='center', fontsize=8, color=MUTED)
save(fig, 'icon_inlet_valve.png')

# 3. IP65 enclosure with screw-terminal board (replaces the breadboard)
fig, ax = canvas()
ax.add_patch(FancyBboxPatch((1, 1), 8, 6.5, boxstyle='round,pad=0.2', fc=BOX, ec=INK, lw=1.4))
ax.add_patch(Rectangle((2, 2), 6, 4, fc='#3f8f5a', ec=INK))       # board
ax.add_patch(Rectangle((3.6, 3.2), 2.8, 1.8, fc='#222222', ec='none'))  # ESP32 module
for x in (2.3, 3.0, 3.7, 4.4, 5.1, 5.8, 6.5, 7.2):
    ax.add_patch(Rectangle((x, 2.2), 0.45, 0.6, fc='#2b6fb8', ec='none'))  # screw terminals
for x in (2.5, 5, 7.5):
    ax.add_patch(Rectangle((x - 0.35, 0.2), 0.7, 0.9, fc='#555555', ec=INK))  # cable glands
ax.text(5, 8.6, 'IP65 box + terminal board', ha='center', fontsize=8.5, color=INK, fontweight='bold')
ax.text(5, -0.6, 'cable glands, no breadboard', ha='center', fontsize=8, color=MUTED)
save(fig, 'icon_enclosure_board.png')

# 4. Solar panel and 12 V battery
fig, ax = canvas()
ax.add_patch(Polygon([(1, 4), (6, 4), (7.5, 7.5), (2.5, 7.5)], fc='#24477a', ec=INK))
for t in (0.33, 0.66):
    ax.plot([1 + 5 * t, 2.5 + 5 * t], [4, 7.5], color='white', lw=0.8)
ax.plot([1.75, 6.75], [5.75, 5.75], color='white', lw=0.8)
ax.add_patch(Rectangle((6.2, 0.8), 3.2, 2.6, fc='#9a9a90', ec=INK))
ax.text(7.8, 2.0, '12 V', ha='center', va='center', fontsize=8, color='white', fontweight='bold')
ax.plot([3.5, 3.5, 6.2], [4, 2.1, 2.1], color=INK, lw=1)
ax.text(5, 8.6, 'Solar panel + battery', ha='center', fontsize=8.5, color=INK, fontweight='bold')
ax.text(5, -0.6, '20 W panel, 7 Ah battery', ha='center', fontsize=8, color=MUTED)
save(fig, 'icon_solar_battery.png')
