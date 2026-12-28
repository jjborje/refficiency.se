---
title: "Elområden SE1–SE4 månad för månad 2026"
summary: "Monthly maps of Sweden’s four bidding zones from July to November 2026: production, consumption, flows, prices and Svenska kraftnät’s congestion income, which grew from SEK 2.1 billion in July to SEK 7.9 billion in November."
date: 2026-12-28
lang: sv
piece: elomraden
mini: zones
---

Kartorna visar Sveriges fyra elområden månad för månad från juli till november 2026: produktion, förbrukning, flöden mellan elområdena och mot grannländerna, medelpriser och Svenska kraftnäts flaskhalsintäkt per gräns. Välj månad ovanför kartan. December och helåret 2026 läggs till i januari 2027.

## Månad för månad

Medelpris dagen före i euro per MWh, som enkelt tidsmedel, och Svenska kraftnäts flaskhalsintäkt i miljoner kronor.

| Månad | SE1 | SE2 | SE3 | SE4 | Flaskhalsintäkt | varav inom Sverige |
| --- | --: | --: | --: | --: | --: | --: |
| Juli | 14 | 16 | 49 | 78 | 2 057 | 1 699 |
| Augusti | 35 | 40 | 60 | 73 | 1 826 | 1 099 |
| September | 41 | 46 | 78 | 107 | 2 541 | 1 956 |
| Oktober | 27 | 33 | 74 | 140 | 3 897 | 3 470 |
| November | 49 | 48 | 167 | 238 | 7 926 | 7 228 |
| **Juli–november** | 33 | 36 | 85 | 127 | 18 246 | 15 452 |

## Så läser du kartan

- **Elområdena** visar produktion och förbrukning i GWh, överskott eller underskott och en differens i datan, som förklaras under Osäkerheter. Färgen anger medelpriset.
- **Pilarna** visar fysiska flöden: blå mellan de svenska elområdena, grå mot grannländerna. Talet ovanför pilen är nettoflödet, och ut och in är flödet åt vardera hållet. Pilens bredd följer nettoflödet.
- **Etiketterna** visar Svenska kraftnäts flaskhalsintäkt på gränsen i miljoner kronor. En röd etikett är en negativ intäkt, som uppstår när dagen före-handeln för el från ett dyrare till ett billigare område.
- **Priserna:** den första siffran är ett enkelt tidsmedel av kvartspriserna, samma metod som Nord Pool använder. Det volymvägda priset vägs med områdets förbrukning varje kvart och visar vad förbrukningen i snitt var värd.

## Data och metod

- **[ENTSO-E Transparency Platform](https://transparency.entsoe.eu):** produktion, förbrukning, fysiska flöden och dagen före-priser per kvart.
- **[JAO:s nordiska publiceringsverktyg](https://publicationtool.jao.eu/nordic/):** flöden i dagen före-handeln (SDAC) per gräns.
- **Flaskhalsintäkt:** prisskillnaden mellan områdena gånger dagen före-flödet, för varje kvart och gräns, omräknat till kronor med Riksbankens månadsmedel för EUR/SEK.
- **Svenska kraftnäts andel:** hela intäkten på gränserna inom Sverige och hälften på förbindelserna till grannländerna. Intäkten mellan SE4 och Tyskland går till Baltic Cable AB.

## Osäkerheter

- **Svenska kraftnäts andel på utlandsförbindelserna** är ett antagande. Energimarknadsinspektionens [rapport om flaskhalsintäkter 2025](https://ei.se/download/18.1128535519c985d003d168b/1772175289720/Anv%C3%A4ndning-av-flaskhalsint%C3%A4kter-2025-Ei-PM2026-01.pdf) anger inte hur intäkten delas.
- **Rekonstruktion, inte bokföring.** Intäkterna bygger på dagen före-handeln, så intäkter från intradagshandeln saknas. De har inte stämts av mot Svenska kraftnäts räkenskaper.
- **Produktionen enligt ENTSO-E räcker inte.** Produktion, förbrukning och flöden går inte ihop: varje månad saknas 170–344 GWh, sammanlagt 1,4 TWh eller 2,4 % av produktionen. Differensen är jämn över dygnet och var minst i november. Det tyder på produktion som saknas i ENTSO-E:s uppdelning per kraftslag, eller förbrukning som räknats för högt. Kartorna visar differensen per elområde. Priser och intäkter påverkas inte.
- **Luckor.** JAO saknar dagen före-flöden för SE2–NO3 i 46 timmar i juli och för SE2–NO4 i 60 timmar i augusti. De fysiska flödena visar att det motsvarar mindre än 0,1 miljoner kronor. Fysiska flöden saknas en timme den 4 juli på gränserna mellan de svenska elområdena och mot Litauen.
- **Avrundning.** Talen på kartorna är avrundade så att varje elområde går ihop.

## Ladda ner

Månadsvärdena utan avrundning finns som CSV för [elområdena](/data/elomraden-2026/zoner.csv) och för [gränserna](/data/elomraden-2026/granser.csv). Varje karta kan laddas ner som PNG under kartan.
