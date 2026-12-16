"""Write Appendix I markdown tables from the cost_model.py outputs -> appI_tables.md."""
from pathlib import Path
import pandas as pd
D = Path(__file__).parent
f = lambda a, b, d=2: f"{a:,.{d}f}–{b:,.{d}f}"
L = []
b = pd.read_csv(D / 'bom.csv'); node = b.iloc[:15]
L += ["Table I1. Field-node bill of materials", "",
      "| Item | Function | Price range (RM) | Source (Lazada Malaysia search unless stated, accessed 28 Nov 2026) and note |", "|---|---|---|---|"]
L += [f"| {r['item']} | {r['function']} | {f(r.low_RM, r.high_RM)} | {r.source} ({r.note}) |" for _, r in node.iterrows()]
L += [f"| **Field node total** | | **{f(node.low_RM.sum(), node.high_RM.sum())}** | sum of the rows above |", "",
      "Table I2. Shared, single-farm and fallback items", "", "| Item | Function | Price (RM) | Source and note |", "|---|---|---|---|"]
L += [f"| {r['item']} | {r['function']} | {f(r.low_RM, r.high_RM)} | {r.source} ({r.note}) |" for _, r in b.iloc[15:].iterrows()]
s = pd.read_csv(D / 'inlet_sizing.csv')
L += ["", "Table I3. Inlet sizing: orifice flow Q = 0.61 × A × √(2gh) (U.S. Bureau of Reclamation, 2001, ch. 9)", "",
      "| Opening | Canal head (m) | Flow (L/s) | mm/day on 2.12 ha | Meets 22.46 mm/day? |", "|---|---|---|---|---|"]
L += [f"| {r.opening} | {r.head_m:.2f} | {r.flow_L_s:.2f} | {r['mm_per_day_on_2_12_ha']:.1f} | {'yes' if r.meets_need else 'no'} |" for _, r in s.iterrows()]
c = pd.read_csv(D / 'cost_comparison.csv')
L += ["", "Table I4. Cost per farm and per hectare, RM (low = cheapest parts + data-only SIM; high = dearest parts + phone plan)", "",
      "| Case | Hardware per farm | Running per farm per year | Hardware per ha | Running per ha per year | 5-year cost per ha | Seasonal fee, running only | Seasonal fee incl. hardware over 5 years |",
      "|---|---|---|---|---|---|---|---|"]
for case, g in c.groupby('case', sort=False):
    lo, hi = g.iloc[0], g.iloc[1]; est = case.startswith('(c)')
    cells = [f(lo[k], hi[k], 0) for k in ['capex_per_farm', 'running_per_farm_year', 'capex_per_ha', 'running_per_ha_year', 'five_year_per_ha']]
    fees = ['–', '–'] if est else [f(lo.season_fee_running, hi.season_fee_running, 0), f(lo.season_fee_full, hi.season_fee_full, 0)]
    L.append(f"| {case}{', whole estate' if est else ''} | " + ' | '.join(cells + fees) + " |")
t = pd.read_csv(D / 'sim_sensitivity_cost.csv')
L += ["", "Table I5. Data-plan sensitivity: 5-year cost per ha and ratio to the estate", "",
      "| Data plan (RM per year) | Case | 5-year cost per ha (RM) | Times the estate's cost per ha |", "|---|---|---|---|"]
L += [f"| {r.sim_plan} ({r.sim_RM_per_year:,.2f}) | {r.case} | {f(r.five_year_per_ha_low, r.five_year_per_ha_high, 0)} | {r.ratio_to_estate_min:.1f}–{r.ratio_to_estate_max:.1f} |" for _, r in t.iterrows()]
p = pd.read_csv(D / 'pilot_budget.csv')
L += ["", "Table I6. Pilot budget, Phase 1", "", "| Item | Qty | Total (RM) |", "|---|---|---|"]
for _, r in p.iterrows():
    q = '' if pd.isna(r.qty) else f"{r.qty:.0f}"
    tot = f(r.total_low, r.total_high, 0) if abs(r.total_low - r.total_high) > 0.5 else f"{r.total_low:,.0f}"
    L.append(f"| {'**Total**' if r['item'] == 'TOTAL' else r['item']} | {q} | {('**' + tot + '**') if r['item'] == 'TOTAL' else tot} |")
(D / 'appI_tables.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
