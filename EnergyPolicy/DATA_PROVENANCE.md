# Data provenance

| File | Source | Licence | Processing |
|---|---|---|---|
| system_2023.csv, system_2024.csv | Bunnak, P., 2025. Thai Power System: Hourly Power Generation, Demand, and Cross-Border Flows, v1.0 [dataset]. Zenodo. https://doi.org/10.5281/zenodo.17109911 (data collected from EGAT) | CC BY 4.0 (as shown on the Zenodo record) | Unchanged copies (MD5 426d0db764f75780f589a8aeb6b1ef65 and 5c1f09d6641ad6addb6f282f981e808a) |
| india_hourly_load_2019_2024.csv | Vashisht, S., n.d. Hourly Load India – Electrical Load Forecasting [dataset]. Kaggle. https://www.kaggle.com/datasets/shubhamvashisht/hourly-load-india-electrical-load-forecasting (compiled from Grid India and regional load despatch centre data) | CC BY 4.0 (Kaggle metadata, licenseName "Attribution 4.0 International", retrieved 17 Dec 2026) | Load workbook only; columns renamed (national, north, west, east, south, northeast, MW); values unchanged |
| brazil_hourly_load_2023/2024/2025.csv | ONS, Curva de Carga Horária [dataset]. https://dados.ons.org.br/dataset/curva-carga | Creative Commons Attribution, as listed on the ONS open-data portal (version not stated there) | Subsystems N/NE/S/SE pivoted to columns; system_total = sum; unit MWmed (hourly mean MW) |

Coverage: Thailand 2023–2024; India 1 Jan 2019 – 30 Apr 2024 (46,728 hours, no gaps); Brazil 2023–2025
(26,304 hours, no gaps), SIN only.

## Sources used to check timestamps and magnitudes (Supplementary Table S1)
- ONS daily operation bulletins, section "Demanda Máxima": https://sdro.ons.org.br/SDRO/DIARIO/YYYY_MM_DD/HTML/16_DemandaMaxima.html ;
  SIN record of 102,477 MW at 14:37 on 15 Mar 2024 in the bulletin of 2 May 2024 (p. 39):
  https://sdro.ons.org.br/SDRO/DIARIO/2024_05_02/HTML/16_DemandaMaxima.html
- GRID-INDIA, "Peak demand day – 2024 vs 2023", Annexure I to the Minutes of the 91st Meeting of the Forum of
  Regulators (8 June 2024), p. 16: https://forumofregulators.gov.in/Data/Meetings/Minutes/91.pdf
- Ministry of Power, answer to Rajya Sabha Unstarred Question No. 790 (2 December 2024), Annexure I, monthly
  all-India peak demand and peak met:
  https://www.powermin.gov.in/static/uploads/2025/08/50d54a5086413c73cae469f8772e248f.pdf
- Jain, P., 2024. Gauging Gas-based Power's Role in Meeting India's Peak Electricity Demand. IEEFA briefing note,
  Tables 1–2: https://ieefa.org/resources/gauging-gas-based-powers-role-meeting-indias-peak-electricity-demand

## Known limitations
The Indian series is a third-party compilation; its national maxima agree in date and hour with GRID-INDIA reports
(two of three in the same hour, one an hour later) and lie 0.78–3.25% below official monthly peak-met figures, but
its full hourly provenance, regional records and timestamp convention are undocumented. The ONS dictionary does not
state a time zone; checks against ONS daily bulletins support local hour-beginning stamps.
