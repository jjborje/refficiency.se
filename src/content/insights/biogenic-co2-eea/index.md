---
title: "Biogenic CO₂ from point sources in the EEA"
summary: "Industry and energy plants in the EEA emitted an estimated 168 Mt of biogenic CO₂ in 2024, with a parameter range of 155 to 173 Mt. Broken down by country, sector and facility."
date: 2026-11-23
lang: en
ownTitle: true
---

## Data and code

Source: [European Environment Agency, Industrial Reporting database v16](https://doi.org/10.2909/657ac3cb-affa-4295-a4a9-27b4f539adab), February 2026.

All the code is public, in Python with pandas, and is [on GitHub](https://github.com/jjborje/refficiency.se/tree/main/public/data/biogenic-co2-eea) together with the results:

1. [estimate.py](/data/biogenic-co2-eea/estimate.py) calculates the estimate from three tables in the database: `F1_4_Air_Releases_Facilities`, `F5_2_LCP_Energy_Emissions` and `F7_1_IED_WI_coWI`.
2. [export.py](/data/biogenic-co2-eea/export.py) assigns it to sectors and writes the files behind the charts and the downloads.
