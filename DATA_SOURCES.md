# Water Wise – Data Sources & References

Project: *Water Wise: A Cooperative-Shared IoT Irrigation Service for Malaysian Paddy Smallholders* (ADE644, Topic 6)
Assigned brief: IoT-enabled precision irrigation · Data: simulated soil moisture/weather, water usage records · Ethics: Impact of exclusive IoT access on small vs large farms (digital divide)
Study area: Muda granary (MADA), Kedah & Perlis — approx. 5.9–6.6°N, 100.1–100.6°E. Analysis point: 6.22°N, 100.31°E.
Last updated: 28 Nov 2026

---

## 1. Data files in this folder

| File | What it contains | Original source | Used in proposal |
|---|---|---|---|
| `open-meteo-6.22N100.31E3m.csv` | Daily rainfall (mm), FAO ET0 (mm), soil moisture 7–28 cm (m³/m³), 1 Jan 2015 – 31 Dec 2024, 3,653 days | ERA5 reanalysis (ECMWF) via Open-Meteo Historical Weather API — https://open-meteo.com/en/docs/historical-weather-api · Accessed 28 Nov 2026 | Section 6 (all results), Figures 1–2 |
| `muda_monthly_climate_2015_2024.csv` | Monthly averages: rainfall, paddy crop water need (1.1 × ET0), soil moisture | **Derived** from the Open-Meteo file above (see §3) | Figure 1 |
| `muda_skip_days_by_year.csv` | % of season days irrigation not needed, per year, main (Aug–Dec) and off (Feb–Jun) season | **Derived** from the Open-Meteo file above (see §3) | Figure 2, Section 6 year-to-year range |
| `household_internet_access_kedah_perlis_malaysia.csv` | % households with internet, urban vs rural, Malaysia / Kedah / Perlis, 2019–2025 | DOSM, *Household Access to Internet by State & Strata* (OpenDOSM data catalogue, https://open.dosm.gov.my/data-catalogue) | Section 6 equity check, Figure 3 |
| `outputs/sim_daily_water_balance.csv` | **Simulated** daily water level/storage of one paddy field, 6 regimes, every main and off-season 2015–2024 | **Derived** by `revision/data/paddy_water_balance.py` from the Open-Meteo file (see §3, simulation) | Section 6, Appendix H |
| `outputs/sim_water_usage_records.csv` | **Simulated** water-usage records: litres and m³ per 1.2 ha plot per day | Same script | Appendix H |
| `outputs/sim_sensor_readings.csv` | **Simulated** noisy water-level sensor readings, 3 example plots, off-season 2024 (prototype test data) | Same script; noise/dropout are test assumptions | Appendix H |
| `outputs/sim_season_summary.csv`, `sim_season_results_by_year.csv`, `sim_sensitivity.csv` | Season irrigation (mm, m³/ha, litres), days irrigated, stress days, savings; parameter sensitivity | Same script | Section 6, Appendix H |
| `outputs/skip_days_sensitivity.csv` | "Days not needed" for rain window (3/2/1 day) × soil-moisture threshold (0.45/0.47/0.49) | Same script | Appendix H Table H5 |
| `outputs/era5_vs_station.csv` | ERA5 vs MET Malaysia Alor Setar annual rainfall (2016, 2017, mean) | ERA5 file + Bahrom et al. (2026) Table 2, https://doi.org/10.21203/rs.3.rs-8000301/v1 | Section 10, Table H6 |
| `figures/fig4_simulated_water_balance.png` | Figure 4: simulated level and cumulative irrigation, off-season 2019 | Same script | Section 6 |

Copies of all four CSVs also exist in `~/Downloads`.

**Exact raw-data links (verified 28 Nov 2026):**
- Open-Meteo query that downloads the identical daily CSV: https://archive-api.open-meteo.com/v1/archive?latitude=6.22&longitude=100.31&start_date=2015-01-01&end_date=2024-12-31&daily=precipitation_sum,et0_fao_evapotranspiration,soil_moisture_7_to_28cm_mean&timezone=Asia%2FSingapore&format=csv
- DOSM dataset page (CSV/Parquet, CC BY 4.0): https://open.dosm.gov.my/data-catalogue/hh_access_internet
- FAO-56 crop coefficients (rice Kc 1.05 initial / 1.20 mid): https://www.fao.org/4/x0490e/x0490e00.htm

---

## 2. Sources cited in the proposal

### Water use / irrigation (the problem)
- **Academy of Sciences Malaysia (2017).** *Agriculture Water Services for Agribusiness.* ASM Advisory Report 09/16. → "Agriculture ≈ 64% of water demand; target 50% by 2050."
- **DOSM – MySEEA PSUT Water Account 2015** — https://www.dosm.gov.my/portal-main/release-content/myseea-psut-water-account-2015 → Agriculture used ~6,194 million m³ = 72.2% of water abstracted for own use (different measure from ASM's 64%; say which one you quote).
- **Water Footprint Assessment of Paddy Cultivation (2022).** *Journal of Sustainability Science and Management*, 17(1), 110–128. → Muda baseline **1,800–2,600 L water per kg paddy** (2012–2015 data). Author email is in the PDF (to request season-level data).
- **Water Footprint Assessment of Paddy Cultivation in Muda Area Malaysia (2024).** *Jurnal Kejuruteraan*, 36(6), 2337–2344.
- **DID projected irrigation water demand to 2050** — data.gov.my archive (CSV by irrigation scheme).
- **Water management in the MADA paddy area** (PDF) and **Water-Energy-Food Nexus in Malaysia** (DID-commissioned, PDF) — background, paddy time-series tables.
- FAO AQUASTAT, Malaysia irrigation (1994 data, historical only) — https://www.fao.org/aquastat/en/geospatial-information/global-maps-irrigated-areas/irrigation-by-country/country/MYS
- OpenDOSM Water Consumption by State and Sector (domestic/non-domestic only) — https://open.dosm.gov.my/data-catalogue/water_consumption

### Weather & soil moisture
- **MET Malaysia via data.gov.my** — Weather & Climate dashboard https://data.gov.my/dashboard/weather-and-climate · Weather API (7-day forecast) https://developer.data.gov.my/realtime-api/weather
- **Mean temperature, rainfall & humidity, Malaysia 2000–2021** — https://archive.data.gov.my/data/dataset/mean-temperature-rainfall-and-mean-relative-humidity-malaysia (archive site was down on 28 Nov 2026; not yet used in analysis)
- **NASA SMAP L4 (SPL4SMGP), 9 km, 3-hourly** — via NASA Earthdata (free account), or Google Earth Engine dataset `NASA/SMAP/SPL4SMGP/008`. **Not yet downloaded** — listed as planned/live-system source.
- **Open-Meteo / ERA5** — see §1.
- Also useful (not cited yet): NASA POWER (power.larc.nasa.gov), JPS Public Infobanjir rainfall stations.

### Farmers / smallholders
- **DOSM Agriculture Census 2024** — https://open.dosm.gov.my/publications/census_agriculture_2023 → 1,030,020 holders; 98% individuals; establishments earn 73% of farm income; 45.6% of holders aged 60+. (Check figures against the key-findings PDF.)
- DOSM MyAgriStats 2024 — https://www.dosm.gov.my/portal-main/release-content/myagristats-2024

### Digital divide (ethics topic)
- **DOSM ICT Use and Access Survey 2024** → rural 90.3% vs urban 98.8% household internet; computer use 64.3% rural vs 86.5% urban.
- **Ruslan, Kamaruddin & Samah (2026).** Determinants of Farmers' Willingness to Pay for IoT Adoption in Rice Farming: Evidence from Malaysia. *Journal of ICT*, 25(2), 1–25. https://e-journal.uum.edu.my/index.php/jict/article/view/28720 → uneven IoT adoption favours large producers.
- **Beyond Adoption: Drivers, Challenges and Farmer-Led Recommendations for Sustained IoT Use in Malaysian Smallholder Farming (2026).** *Information Management and Business Review*, 18(1), 65–77.
- UNESCAP – eLadang Lab programme (MDEC), smallholder digital adoption.
- Other reading: UNIMAS smallholder smart-farming challenges https://ir.unimas.my/id/eprint/48638/ · UiTM digital tech & rural farmers https://update.library.uitm.edu.my/Record/2-s2.0-85151140713/Description · MDPI Sustainability 16(5) 2129 https://mdpi.com/2071-1050/16/5/2129 · Swinburne Malaysia (2026) https://www.swinburne.edu.my/?p=65174

### Malaysian IoT irrigation examples (solution section)
- MMU – IoT soil moisture + RNN-LSTM, 6-month deployment in Malaysia: https://shdl.mmu.edu.my/15694/
- UTHM – IoT fertigation dashboard: https://publisher.uthm.edu.my/periodicals/index.php/eeee/article/view/21359
- USM – IoT soil moisture → pump duration (roses): https://ejournal.unimap.edu.my/index.php/aset/article/download/2707/1441/11722
- Example sensor datasets (not confirmed Malaysian): https://data.mendeley.com/datasets/bwdy4z47c4/1 · https://data.mendeley.com/datasets/96nj4yyzkg · Italy: https://data.mendeley.com/datasets/c837v6p8ph/2

### Policy / law
- Personal Data Protection Act 2010 (amended 2024).
- National Agrofood Policy 2.0 (2021–2030) — not yet cited; supports smart-farming push.

---

## 3. How the derived numbers were calculated (Section 6)

**All computation and Figures 1–3 are in `water_wise_analysis.ipynb`.** Run all cells → writes `outputs/*.csv` (derived tables) and `figures/fig1–3_*.png` (charts for the Word file), and checks results against the original CSVs.

Input: `open-meteo-6.22N100.31E3m.csv`
- Crop water need per day = **1.1 × ET0** (FAO crop coefficient for paddy).
- A day is **"irrigation not needed"** if soil moisture ≥ **0.47 m³/m³**, OR rain on that day + next two days ≥ crop need for those three days. *(Note: proposal text says "48 hours" — align wording.)*
- Irrigation still needed = Σ max(0, crop need − 0.8 × rainfall) per day, summed per season (80% = effective rain).
- Seasons: main = Aug–Dec, off = Feb–Jun.

Results (verified by recomputation, 28 Nov 2026):

| Season | Rain (mm) | Crop need (mm) | Days not needed | Still needed (mm) | Reduction |
|---|---|---|---|---|---|
| Main (Aug–Dec) | 1,481 | 589–590 | 83% | 200–201 | 66% |
| Off (Feb–Jun) | 983 | 747 | 56% | 403 | 46% |

Year-to-year days not needed: main 72–90%, off 30% (2016, dry) – 71%.
These are upper bounds (no land soaking/standing water/seepage) → realistic saving kept at **20–30%**.

---

### Simulated paddy water balance (added 28 Nov 2026, revision)
Script: `revision/data/paddy_water_balance.py` (run from the project root; ~20 s). Also overwrites the stale root `muda_skip_days_by_year.csv` (2024 main now 86).
- Daily bucket per field: storage W (mm, >0 = ponded) += rain + irrigation − Kc·ET0 − seepage/percolation − overflow above bund. Start W = −200 mm, 15 days land soaking, 112 days crop, no irrigation in the last 28 days. Rain and ET0 from the ERA5 file.
- Parameters and sources: soaking 15 d, design hydromodules 2.60 / 1.30 l/s/ha (22.46 / 11.23 mm/day), cut-off 4 weeks before harvest — Lankford & Gowing (1996), *Irrigation and Drainage Systems* 10:193–205 (Sungai Muda scheme, DID design). Crop 112 days and measured net soaking 208.1 mm — Yashima (1982), JARQ 16(2):151–157, https://www.jircas.go.jp/ja/publication/jarq/16/2/151. Saturation 200 mm, 100 mm water layer, percolation 2 mm/day (heavy clay; 5 average) — FAO Training Manual 4 (Brouwer et al., 1989) ch. 4, https://www.fao.org/4/t7202e/t7202e07.htm. Bund irrigation depth 5–20 cm — FAO Training Manual 5 ch. 2, https://www.fao.org/4/s8684e/s8684e03.htm. Kc 1.05 soaking / 1.10 crop — FAO-56. Safe AWD trigger 15 cm below surface and 23.4% water saving — Carrijo et al. (2017) *Field Crops Research* 203:173–180, https://doi.org/10.1016/j.fcr.2016.12.002. Re-flood 5 cm, flooded first 2 weeks and ±1 week around flowering — CTCN AWD page, https://www.ctc-n.org/products/alternate-wetting-and-drying-awd. Drainable porosity 0.05 (0.02–0.10) — **NEEDS SOURCE** (results insensitive).
- Regimes: fixed design schedule; continuous flooding (100 mm); Water Wise = irrigate (≤22.46 mm/day, towards 5 cm) only if the level is, or within 48 h will be, below −15 cm after forecast rain. Forecast cases: perfect (observed today+tomorrow), same-day, noisy (miss p=0.3, false alarm p=0.15; test values, not MET skill), none.
- Results (10-year means): irrigation main/off — fixed 1,280/1,280 mm; continuous flooding 305/637; Water Wise 220–234 / 546–550. **Saving vs continuous flooding: main 23.3–27.7%, off 13.5–14.2% (year 16.7–18.6%)**; vs fixed 57–83%. Stress days ≤0.4 per season. Sensitivity range 8.5–48.2% (most sensitive: bund height, soaking volume). This replaces the asserted 20–30%.
- ERA5 vs MET Malaysia Alor Setar (station 6°7′N 100°22′E, Ahmad et al. 2017; values from Bahrom et al. 2026, Table 2): 2016 1,988 vs 1,904 mm (+4%); 2017 3,865 vs 2,763 (+40%); mean 2,723 (2015–2023) vs 2,262 (2014–2023) (+20%). Station rain days not obtainable (data.gov.my has no historical rainfall dataset; archive.data.gov.my refused connections 28 Nov 2026). Saving changes <2 points with ERA5 rain × 0.83.
- Sensitivity of "days not needed" (main/off): 3-day 83.3/55.6, 48 h 81.3/53.2, same-day 77.3/47.8; threshold 0.45 → 89.0/58.0, 0.49 → 75.2/53.2.
- Proposal text changes: `revision/data/sections.md`.

### Simulation, round 2 changes (28 Nov 2026)
- Storage coefficient below the surface 0.05 -> **0.15 (assumed)**: inside the clay specific-yield range 1-18% (Woessner & Poeter 2020, Table 3, https://books.gw-project.org/hydrogeologic-properties-of-earth-materials-and-principles-of-groundwater-flow/chapter/specific-yield-and-specific-retention/); gives 2.9-day mean non-flooded spells (max 11), consistent with "one to more than ten" days (IWMI, Apreku 2026, https://www.iwmi.org/news/explainer-alternate-wetting-and-drying-irrigation-technique/). Tested 0.05-0.30.
- Water-usage records now per **2.12 ha** farm (Ali et al. 2012). New outputs: `outputs/sim_appendix_h_tables.md`, `outputs/sim_drawdown_check.csv`.
- New results: saving vs continuous flooding main 23.3-27.7% (unchanged), off 14.2-16.4%, year 17.2-20.0%; seasons starting 1 Apr / 1 Oct give 26.6-31.3%; sensitivity range 9.8-48.2%.
- Alor Setar station to ERA5 point: 13.3 km (computed). No published MET Malaysia daily-forecast verification found; noisy-forecast error rates are test assumptions.
- Inlet (design worker): a 4-inch inlet passes 6.71-9.49 L/s, more than the model's 5.51 L/s cap on 2.12 ha, so it does not bind.
- Proposal edits: `revision/data/sections_r2.md`.

### Proposal v3 (integration, round 2, 29 Nov 2026)
- `Water Wise Proposal - v3.docx`, built by `revision/tools/build_v3.py` from v2 (data + design `sections_r2.md`, then the §5 cut plan). Body 2,400 words. Notes: `revision/integration_notes_r2.md`.
- Reference list = `revision/design/references_r2.md`. Added: IRRI Rice Knowledge Bank safe-AWD sheet (n.d.), IWMI/Apreku (2026), Woessner & Poeter (2020), KPKM Budget 2026 Q&A (2025), Minimum Wages Order 2024, DID irrigation-demand dataset (data.gov.my archive, catalogue only), USBR Water Measurement Manual ch. 9 (orifice Cd 0.61), FAO Training Manual 5 = Brouwer et al. (1985). Removed: CTCN (n.d.), Rice Today (2026).
- Cost model and BOM: `revision/design/cost_model.py` -> `bom.csv`, `inlet_sizing.csv`, `cost_comparison.csv`, `sim_sensitivity_cost.csv`, `pilot_budget.csv`, `fig_cost_per_farm.png` (Figure 5 in v3). Myduino DLOS8 RM1,750 still to be confirmed with the supplier.

### Proposal v4 (29 Nov 2026)
- `Water Wise Proposal - v4.docx`, built by `revision/tools/build_v4.py` from v3. Notes: `revision/integration_notes_v4.md`. PDF check: `revision/tools/export_pdf.ps1` (Word COM).
- References now hold only the 18 works cited in the body. The other 17 (incl. Hersbach, Zippenfenig, USBR, the DID dataset and a new ArduPilot Dev Team (n.d.) entry for the JSN-SR04T range) are in "Sources cited only in the appendices" at the end of the appendices. "Retrieved … from" dates dropped.
- DOSM (2025b) checked 29 Nov 2026: the cited PDF (file_20260319122516.pdf) is the 23 Dec 2025 release (embargo line, PDF created 23 Dec 2025); 73.0% is on p. 2. The alternative file_20251223122859.pdf returns 404.

**Data appendix:** `Water Wise Proposal - with Data Appendix.docx` = the proposal + Appendices A–G (sources, method, season results, monthly data, by-year data, internet access, annual summary + daily sample). Built from the CSVs on 28 Nov 2026; original proposal file left unchanged.

**Correction:** 2024 main-season share is 131/153 days = **85.6%** (the original `muda_skip_days_by_year.csv` and Word Figure 2 show 87). Notebook's `figures/fig2_skip_days_by_year.png` has the correct value.

## 4. Open to-dos
Full audit + 14-item prioritised fix list: `evaluation/proposal_evaluation.md` (28 Nov 2026; your version scored 58/90, member chapter 40/90). Added from that audit:
- [ ] Add a simulated daily paddy water balance (fixed schedule vs Water Wise rule) to meet the brief's "simulated data" requirement and to derive the 20–30% saving.
- [ ] Body §6 table: 589 → 590, 200 → 201. Fix the G2 caption (1–14 Feb 2016).
- [ ] Report the sensitivity: rain window (3-day 83.3/55.6%, 2-day 81.3/53.2%, same-day 77.3/47.8%) and soil-moisture threshold (0.45 → 89.0%, 0.49 → 75.2% main season).
- [ ] Paddy hardware: water-level (AWD) sensor and turnout gate instead of pump/drip. Add a roadmap and an architecture diagram.
- [ ] Source or remove "establishments earn 73% of income" and "computer use 64.3/86.5%". Add FAO-56, Hersbach 2020 (ERA5) and the Pang et al. authors to the references.
- [ ] Member chapter: do NOT reuse Table 1 / Figs 2–3 (×10 unit error, implausible maize data, statistics inconsistent with any single sample size).

- [ ] Replace Figure 2 in the Word file with `figures/fig2_skip_days_by_year.png` (2024 = 86%, not 87%).
- [ ] Reword "no simulated data is used" — brief asks for simulated data; state real data replaces it, simulated readings only for prototype testing.
- [ ] Fix 48 h vs 3-day rain window mismatch.
- [ ] Mark SMAP + MET station data as "planned" or actually download them.
- [ ] Strengthen small vs large farm comparison (cost per farmer: single-farm kit vs shared gateway).
- [ ] Verify Agriculture Census and water-footprint figures against the original PDFs.
