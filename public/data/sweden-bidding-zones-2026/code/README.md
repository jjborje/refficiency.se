# Code for Sweden's bidding zones, July–November 2026

The scripts behind https://refficiency.se/zibaldone/insights/sweden-bidding-zones-2026/. They download the data, calculate every published figure and draw the maps and the chart. The method and its uncertainties are described on the page.

| File | What it does |
| --- | --- |
| `entsoe_se_v2.bat` | Downloads production, consumption, physical flows and prices for SE1–SE4 from ENTSO-E |
| `entsoe_jao.bat` | Downloads prices and consumption for the neighbouring zones from ENTSO-E, and day-ahead flows per border from JAO |
| `rates.csv` | The Riksbank's monthly average EUR/SEK rate |
| `load.py` | Settings, input files and border definitions, including Svenska kraftnät's share of the income on each border |
| `aggregate.py` | Averages, weighted prices, flows and congestion income by month and day, and a list of data gaps |
| `rounding2.py` | Rounds the figures on the maps so that every zone balances |
| `mapgen_en.py`, `chartgen.py`, `build_images.py` | Draw the maps and the daily chart |
| `site_files.py` | Writes the CSV files, images, interactive page and thumbnail, and prints the tables in the text |

## Run it

The raw data is not included. Downloading it needs your own key for [ENTSO-E's API](https://transparency.entsoe.eu), which the scripts ask for and store in your user folder, outside this repository. The two `.bat` files are Python scripts that also start from the Windows command line. On other systems, run them with `python -x`.

```
entsoe_se_v2.bat ALL 2026-07-01 2026-11-30
entsoe_jao.bat 2026-07-01 2026-11-30
pip install pandas numpy cairosvg pillow
python aggregate.py
python build_images.py
python site_files.py
```

`site_files.py` overwrites the insight's files in this clone, so `git diff` shows any difference from what is published. Differences that are only PNG compression, or hundredths in the thumbnail, don't matter. The images need the Inter font. Folders and period can be changed with the environment variables listed in `load.py`. ENTSO-E can revise its data, so a later download may give slightly different figures.
