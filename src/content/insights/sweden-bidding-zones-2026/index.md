---
title: "Sweden’s bidding zones SE1–⁠SE4, month by month, 2026"
summary: "Daily prices and monthly maps of Sweden’s four bidding zones from July to November 2026: production, consumption, flows, prices in euro and kronor, and Svenska kraftnät’s congestion income, which grew from SEK 2.1 billion in July to SEK 7.9 billion in November."
date: 2026-12-28
lang: en
---

The chart shows the daily average day-ahead price in each Swedish bidding zone and Svenska kraftnät’s congestion income per day. The maps below it show each month: production, consumption, flows between the zones and to neighbouring countries, average prices and the congestion income on each border. December and the full year 2026 will be added in January 2027.

## Month by month

Average day-ahead price per MWh, as a simple time average. Prices in SEK are converted with the Riksbank’s monthly average EUR/SEK rate.

| Month | SE1 | SE2 | SE3 | SE4 |
| --- | --: | --: | --: | --: |
| July | €14 · SEK 158 | €16 · SEK 173 | €49 · SEK 536 | €78 · SEK 864 |
| August | €35 · SEK 387 | €40 · SEK 441 | €60 · SEK 666 | €73 · SEK 804 |
| September | €41 · SEK 460 | €46 · SEK 515 | €78 · SEK 873 | €107 · SEK 1,201 |
| October | €27 · SEK 304 | €33 · SEK 364 | €74 · SEK 820 | €140 · SEK 1,566 |
| November | €49 · SEK 540 | €48 · SEK 534 | €167 · SEK 1,852 | €238 · SEK 2,644 |
| **July–November** | €33 · SEK 368 | €36 · SEK 404 | €85 · SEK 944 | €127 · SEK 1,409 |

Svenska kraftnät’s congestion income, SEK million.

| Month | Total | Within Sweden | Interconnectors |
| --- | --: | --: | --: |
| July | 2,057 | 1,699 | 358 |
| August | 1,826 | 1,099 | 727 |
| September | 2,541 | 1,956 | 584 |
| October | 3,897 | 3,470 | 427 |
| November | 7,926 | 7,228 | 697 |
| **July–November** | 18,246 | 15,452 | 2,794 |

## How to read the maps

- **The zones** show production and consumption in GWh, the surplus or deficit, and a data imbalance, explained under Uncertainties. The colour shows the average price.
- **The arrows** show physical flows: blue between the Swedish zones, grey to neighbouring countries. The number above an arrow is the net flow, and out and in are the flows in each direction. The width follows the net flow.
- **The labels** show Svenska kraftnät’s congestion income on each border in SEK million. A red label is negative income, which arises when day-ahead trading sends power from a more expensive to a cheaper zone.
- **Prices:** the first figure is a simple time average of the quarter-hour prices, the method Nord Pool uses. The weighted price weights each quarter-hour by the zone’s consumption and shows what consumption was worth on average.

## Data and method

- **[ENTSO-E Transparency Platform](https://transparency.entsoe.eu):** production, consumption, physical flows and day-ahead prices per quarter-hour.
- **[JAO Nordic publication tool](https://publicationtool.jao.eu/nordic/):** flows in day-ahead trading (SDAC) per border.
- **Congestion income:** the price difference between two zones times the day-ahead flow, for every quarter-hour and border, converted to SEK with the Riksbank’s monthly average EUR/SEK rate.
- **Svenska kraftnät’s share:** all of the income on the borders within Sweden and half on the interconnectors to neighbouring countries. The income between SE4 and Germany goes to Baltic Cable AB.

## Uncertainties

- **Svenska kraftnät’s share on interconnectors** is an assumption. The Swedish Energy Markets Inspectorate’s [report on congestion income in 2025](https://ei.se/download/18.1128535519c985d003d168b/1772175289720/Anv%C3%A4ndning-av-flaskhalsint%C3%A4kter-2025-Ei-PM2026-01.pdf) does not say how the income is split.
- **Reconstruction, not accounts.** The income is based on day-ahead trading, so income from intraday trading is missing. It has not been reconciled with Svenska kraftnät’s accounts.
- **ENTSO-E’s production falls short.** Production, consumption and flows do not add up: 170–344 GWh is missing each month, 1.4 TWh or 2.4% of production over July–November. The gap is even across the day and was smallest in November. That suggests production missing from ENTSO-E’s breakdown by type, or consumption counted too high. The maps show the imbalance by zone. Prices and income are not affected.
- **Gaps.** JAO lacks day-ahead flows for SE2–NO3 for 46 hours in July and for SE2–NO4 for 60 hours in August. The physical flows show this is worth less than SEK 0.1 million. Physical flows are missing for one hour on 4 July on the borders between the Swedish zones and to Lithuania.
- **Rounding.** The figures on the maps are rounded so that every zone balances.

## Download

Unrounded figures as CSV: [by month and zone](/data/sweden-bidding-zones-2026/zones.csv), [by month and border](/data/sweden-bidding-zones-2026/borders.csv) and [by day](/data/sweden-bidding-zones-2026/daily.csv). The chart and each map can be downloaded as PNG below them.

## Code

The Python scripts that download the data, calculate the figures and draw the maps are [on GitHub](https://github.com/jjborje/refficiency.se/tree/main/public/data/sweden-bidding-zones-2026/code), with instructions for running them.
