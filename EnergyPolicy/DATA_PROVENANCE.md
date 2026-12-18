# Data provenance

| File | Source | Licence | Processing |
|---|---|---|---|
| system_2023.csv, system_2024.csv | Bunnak, P., 2025. Thai Power System: Hourly Power Generation, Demand, and Cross-Border Flows, v1.0 [dataset]. Zenodo. https://doi.org/10.5281/zenodo.17109911 (data collected from EGAT) | CC BY 4.0 | Unchanged copies (MD5 426d0db764f75780f589a8aeb6b1ef65 and 5c1f09d6641ad6addb6f282f981e808a) |
| india_hourly_load_2019_2024.csv | Vashisht, S., n.d. Hourly Load India – Electrical Load Forecasting [dataset]. Kaggle. https://www.kaggle.com/datasets/shubhamvashisht/hourly-load-india-electrical-load-forecasting (compiled from Grid India and regional load despatch centre data) | CC BY 4.0 | Load workbook only; columns renamed (national, north, west, east, south, northeast, MW); values unchanged |
| brazil_hourly_load_2023/2024/2025.csv | ONS, Curva de Carga Horária [dataset]. https://dados.ons.org.br/dataset/curva-carga | CC BY 4.0 (Creative Commons Attribution) | Subsystems N/NE/S/SE pivoted to columns; system_total = sum; unit MWmed (hourly mean MW) |

Coverage: Thailand 2023–2024; India 1 Jan 2019 – 30 Apr 2024 (46,728 hours, no gaps); Brazil 2023–2025
(26,304 hours, no gaps), SIN only.

Known limitations: the Indian series is a third-party compilation; its national maxima agree in date and hour
with GRID-INDIA reports and lie 0.78–3.25% below official monthly peak-met figures (Table S1), but its full
hourly provenance and timestamp convention are undocumented. The ONS dictionary does not state a time zone;
checks against ONS daily bulletins support local hour-beginning stamps.
