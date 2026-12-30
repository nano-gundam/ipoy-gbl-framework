# How the SE3 data is distributed

PW05-CD-01, Part B. SE3, January 2019 to November 2026: 95 complete months, none missing. This page describes the data. It does not recommend a method for building possible years; that is Part C. Section 7 compares SE3 with the other six markets.

## 1. In short

- **Most months are moderate, and a few are extreme.** The median price is 48 EUR/MWh, but the highest month reached 246. Removing 2022 takes away many extreme months, not all of them.
- **Price, wind and the battery spread are linked.** Prices are usually lower in windy hours, and expensive months usually have a large spread.
- **Daily swings are short, but the price level lasts.** Swings fade in two or three days. The price level can stay for weeks.
- **2019-2021 does not look like today** for prices, capture rates and the battery spread.

## 2. How each value spreads

<img src="figures/SE3_distributions.png" alt="Six histograms of the monthly values, with the 2022 months in orange" width="620">

| Value | Median, all months | Median, without 2022 | 5% to 95%, all months | 5% to 95%, without 2022 |
| --- | --- | --- | --- | --- |
| Price, EUR/MWh | 47.6 | 43.6 | 14 to 136 | 14 to 90 |
| Capture rate, contract version | 0.84 | 0.84 | 0.64 to 0.98 | 0.69 to 0.99 |
| Capture rate, all hours | 0.80 | 0.82 | 0.59 to 0.96 | 0.59 to 0.96 |
| Wind output, GWh per month | 738 | 738 | 406 to 1191 | 397 to 1227 |
| Wind against its year (1 = average) | 0.98 | 0.99 | 0.60 to 1.49 | 0.60 to 1.46 |
| Battery 4-hour spread, EUR/MWh | 46.4 | 43.1 | 10 to 156 | 10 to 91 |

The **capture rate** is the average price that wind receives, divided by the average market price. The **4-hour spread** is the average of the four most expensive hours of a day minus the average of the four cheapest.

**What the 2022 switch changes.** The medians change little. The high end changes a lot: the 95% limit falls from 136 to 90 EUR/MWh for the price, and from 156 to 91 for the spread. The wind values almost do not change.

## 3. The extreme months

"Our data" comes from the files in this repository. "Source says" comes from the linked report or article.

**Price**

| Month | Our data, EUR/MWh | Source says |
| --- | --- | --- |
| Dec 2022 | 246 | Cold, ice on rivers and turbines, weak wind early in the month, two nuclear reactors out for part or all of the month, expensive gas [1] |
| Sep 2022 | 212 | Gas still very expensive, little water in the reservoirs, one reactor out [2] |
| Aug 2022 | 211 | Gas prices rose strongly, less water and less wind than in July [3] |
| Dec 2021 | 176 | Record prices in all of Sweden in December [4]. For the whole year 2021: expensive raw materials and CO2 allowances, less wind, unusual cold [5] |
| Nov 2026 | 167 | Three reactors out, little rain, cold and weak wind at the end of the month [6] |
| Aug 2024 | 7, with 154 hours below zero | Much sun and wind, low demand in the holidays [7] |
| Jul 2020 | 9 | Very much water in the Norwegian reservoirs, and prices at a historic low in Norway [8] |
| Apr 2020 | 9 | Heavy rain and windy weather in the months before, and a very mild winter. The lowest monthly Nordic price until then [9] |

**Capture rate, contract version**

| Month | Our data | Source says |
| --- | --- | --- |
| Nov 2020 | 0.53. Average price 6 EUR/MWh in the windiest third of the hours, 45 in the calmest third. Wind 28% above its year | The Nordic price was negative for the first time, and Sweden had little nuclear power that autumn [10]. No source explains SE3 directly |
| Aug 2026 | 0.59. Windy hours 18, calm hours 104. From 11 to 12 August wind fell by 62% and the daily price rose from 23 to 86 | Less wind and nuclear power, lower water levels, and limited lines from north to south [11] |
| Jun 2020 | 0.60. Windy hours 11, calm hours 41 | Several reactors out, and less capacity on the lines from the north [12]. The link to the capture rate is our reading |

With all hours, the lowest months are August 2024 (0.34), September 2023 (0.46) and November 2020 (0.53). The first two had 154 and 104 hours with a negative price. The contract version leaves these hours out.

**Wind against its year**

| Month | Our data | Source says |
| --- | --- | --- |
| Jan 2022 | 1.62 | Windier than normal, several deep low-pressure systems, storm Malik [13] |
| Feb 2022 | 1.60 | Several windy periods [13] |
| Jan 2020 | 1.55 | Windy weather and an unusually mild winter; the article does not name January [14] |
| Jun 2023 | 0.49 | Weaker wind power in the Nordic countries in one week, 5 to 11 June [15] |
| Aug 2020, Jun 2020 | 0.51, 0.56 | No source found |

**Battery spread.** The three highest months are August 2022 (324 EUR/MWh), September 2022 (291) and December 2021 (184), which are also among the five most expensive months. The lowest are July 2019 (5), July 2020 (8) and February 2019 (8), when prices were flat.

**What we learn**

1. **The 2022 switch does not remove all the extreme prices.** Of the five most expensive months, three are in 2022. December 2021 and November 2026 stay in.
2. **Expensive months usually have several causes at the same time:** cold, weak wind, less nuclear power, little water, expensive gas.
3. **A low capture rate does not mean a low price.** It means a large price difference between windy and calm hours.

## 4. What moves together

<img src="figures/SE3_together.png" alt="Four panels with the links between price, wind, capture rate and spread" width="620">

The number is the Spearman correlation. It compares rankings, so one extreme price does not decide the result. +1 means that two values always rise together, -1 that one falls when the other rises, and 0 that there is no such link.

| Pair | All months | Without 2022 |
| --- | --- | --- |
| Hourly price and wind, inside each month | median -0.52, negative in 94 of 95 months | |
| Monthly price and spread | 0.79 | 0.70 |
| Monthly price and capture rate | -0.28 | -0.10 |
| Monthly capture rate and spread | -0.56 | -0.46 |

**What goes wrong if we draw wind and prices separately:**

- Windy hours would get average prices. The capture rate would then be close to 1, higher than in the real data.
- Weak wind and high prices would meet only by chance. In the real data, 18% of the weak-wind days are also high-price days, almost twice as often as by chance (10%). The worst results would probably look too mild.
- The same is true for the battery: its spread must come from the same prices as the wind income.

## 5. How long it lasts

<img src="figures/SE3_duration.png" alt="Two panels: correlation with later days, and number of days in a row" width="620">

| Days later | 1 | 2 | 3 | 7 | 14 | 30 | 90 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Price | 0.84 | 0.68 | 0.62 | 0.65 | 0.55 | 0.26 | 0.38 |
| Price, month average subtracted | 0.63 | 0.27 | 0.13 | 0.18 | 0.06 | -0.17 | 0.08 |
| Wind | 0.59 | 0.30 | 0.21 | 0.16 | 0.17 | 0.13 | 0.04 |
| Wind, month average subtracted | 0.47 | 0.08 | -0.04 | -0.09 | -0.06 | -0.01 | 0.00 |

- **Day-to-day swings are short.** When we subtract the month average, little is left after two or three days.
- **The price level lasts for weeks.** Without the subtraction, prices 14 days apart still have a correlation of 0.55.
- **Prices follow the week.** The small peaks every 7 days fit the lower weekend prices: about 42 EUR/MWh, against 65 on weekdays.
- **Read the dashed lines with care after about 14 days.** There they show mostly noise and an effect of the subtraction itself.

| Days in a row | Periods | Median | 9 of 10 last at most | Longest |
| --- | --- | --- | --- | --- |
| High price | 103 | 2 | 5 | 25 |
| Weak wind | 169 | 1 | 3 | 7 |

Most periods are short, but a few high-price periods are long. The longest one started on 15 January 2019. "High" means high for its own year: the average in those 25 days was 57 EUR/MWh, which is not high compared with 2022.

Part C uses these results to choose how long a block of days has to be.

## 6. Old years against new years

<img src="figures/SE3_periods.png" alt="Six panels comparing 2019-2021 with 2024-2026, one dot per month" width="620">

| Median | 2019-2021 (36 months) | 2024-2026 (35 months) |
| --- | --- | --- |
| Price, EUR/MWh | 36.1 | 50.5 |
| Capture rate, contract version | 0.91 | 0.82 |
| Capture rate, all hours | 0.91 | 0.75 |
| Wind output, GWh per month | 610 | 846 |
| Wind against its year | 1.00 | 0.98 |
| Battery 4-hour spread, EUR/MWh | 20.4 | 63.4 |

**2019-2021 no longer looks like today.** The median spread is three times larger, the capture rate is lower and the price is higher. Hours with a negative price went from 21 in the first period to about 1,090 in the second. Wind against its own year has a similar spread in both periods, so the pattern of windy and calm months inside a year has not clearly changed. It cannot show windy or calm years, because its average is always about 1.

## 7. The other six markets

The same calculation for the other markets. The figures are in the folder [figures](figures), four for each market, with the same names as for SE3. We looked for the causes of extreme months only for SE3.

**All months**

| Market | Price, EUR/MWh | Capture rate, contract version | 4-hour spread, EUR/MWh | Hourly price and wind | Price 30 days later: all years, 2024-2026 |
| --- | --- | --- | --- | --- | --- |
| SE3 | 48 (14 to 136) | 0.84 (0.64 to 0.98) | 46 (10 to 156) | -0.52, negative in 94 of 95 months | 0.26, 0.19 |
| Netherlands | 80 (29 to 245) | 0.93 (0.82 to 1.09) | 88 (19 to 175) | -0.37, negative in 91 of 95 months | 0.66, 0.38 |
| Germany-Luxembourg | 82 (29 to 232) | 0.90 (0.79 to 1.08) | 81 (22 to 167) | -0.49, negative in 94 of 95 months | 0.60, 0.30 |
| Spain | 70 (21 to 195) | 0.95 (0.82 to 1.12) | 57 (10 to 121) | -0.36, negative in 77 of 95 months | 0.73, 0.52 |
| Italy (IT-SUD) | 113 (39 to 270) | 0.96 (0.91 to 1.00) | 59 (23 to 156) | -0.21, negative in 86 of 95 months | 0.82, 0.69 |
| Poland | 100 (44 to 177) | 0.94 (0.82 to 1.04) | 63 (15 to 170) | -0.31, negative in 79 of 83 months | 0.61, 0.23 |
| Lithuania | 84 (31 to 228) | 0.89 (0.75 to 1.00) | 99 (22 to 186) | -0.28, negative in 90 of 95 months | 0.56, 0.02 |

The first three columns show the median, and the range from 5% to 95% in brackets. The last two are correlations: between hourly price and wind inside each month (median of the months), and between the average price of a day and of the day 30 days later, for all years and for 2024-2026 only.

**Old years against new years** (median of 2019-2021 to median of 2024-2026)

| Market | Price, EUR/MWh | Capture rate, contract version | Capture rate, all hours | 4-hour spread, EUR/MWh |
| --- | --- | --- | --- | --- |
| SE3 | 36 to 51 | 0.91 to 0.82 | 0.91 to 0.75 | 20 to 63 |
| Netherlands | 41 to 88 | 0.93 to 0.92 | 0.92 to 0.88 | 25 to 108 |
| Germany-Luxembourg | 39 to 87 | 0.92 to 0.91 | 0.84 to 0.86 | 29 to 109 |
| Spain | 46 to 70 | 0.94 to 0.98 | 0.94 to 0.95 | 17 to 80 |
| Italy (IT-SUD) | 51 to 115 | 0.95 to 0.96 | 0.95 to 0.96 | 29 to 72 |
| Poland | 55 to 105 | 0.95 to 0.96 | 0.95 to 0.93 | 20 to 114 |
| Lithuania | 45 to 89 | 0.93 to 0.86 | 0.93 to 0.84 | 38 to 124 |

**What is different from SE3**

- **SE3 has the lowest price, the lowest spread and the lowest capture rate.** Prices and spreads rose in all seven markets, and the spread is now 2.5 to 5.6 times larger.
- **The median capture rate in the contract version fell clearly only in SE3 and Lithuania.** With all hours it also fell in the Netherlands. In Spain it did not fall, but the months are now further apart: 5% to 95% went from 0.88 to 0.98 in the old years to 0.81 to 1.20 in the new ones.
- **Windy hours are not always cheap.** In Spain, 17 of the 47 months since 2023 have no negative link between price and wind. In Italy the link is the weakest of the seven.
- **In Spain and Italy, a high or low price level lasts longer.** This is true for all years and for 2024-2026 only. In the other markets, much of the difference from SE3 comes from the 2022 crisis and from the higher price level after it.

**Missing months:** November 2026 for the Netherlands and Germany-Luxembourg (all values except the spread). For wind and capture rates: April 2025 for Spain, August 2019 for Lithuania and all of 2019 for Poland, so the old years of Poland are 2020 and 2021 there.

## 8. Choices made for this study

These are working choices for this page, not new definitions. Gate 2 does not change.

1. **Wind is shown in two ways:** GWh per month, and against the average of its own year. The monthly average grew from 562 GWh in 2019 to 907 GWh in 2026, probably mostly from new turbines. That must not look like windier weather. For 2026, which is not complete, we compare with the latest 12 months. **Neither view shows if a whole year was windy or calm:** GWh mixes the weather with new turbines, and the second view always averages about 1. A calm year is a risk that ES95 should show, so Part C has to find a way to measure it.
2. **The main capture rate is the contract version.** It leaves out hours with a negative price, because this version goes into EV and ES95. The all-hours version, used in Gate 2, is beside it.
3. **The spread uses hourly prices in all years.** Since October 2025 prices come every 15 minutes, which makes the spread about 5% higher. Hourly prices keep the years comparable.
4. **A high-price day is in the top 10% of its year, and a weak-wind day in the lowest 10%.** Other limits would give other lengths.

To make the tables and figures again: `python -m metrics.distributions --zones SE3 NL DE-LU ES IT-SUD PL LT`

## Sources

1. Energimyndigheten, [Nuläget på elmarknaden, December 2022](https://www.energimyndigheten.se/48dc50/globalassets/om-oss/lagesrapporter/elmarknaden/2022/nulaget-pa-elmarknaden-december-2022.pdf)
2. Energimyndigheten, [Nuläget på elmarknaden, September 2022](https://www.energimyndigheten.se/4a81dd/globalassets/om-oss/lagesrapporter/elmarknaden/2022/nulaget-pa-elmarknaden-september-2022.pdf)
3. Energimyndigheten, [Nuläget på elmarknaden, August 2022](https://www.energimyndigheten.se/4a5915/globalassets/om-oss/lagesrapporter/elmarknaden/2022/nulaget-pa-elmarknaden-augusti-2022.pdf)
4. SCB, [Stigande elpriser varierar kraftigt i norr och söder](https://scb.se/hitta-statistik/redaktionellt/stigande-elpriser-varierar-kraftigt-i-norr-och-soder)
5. SVT, [Nu kommer årets dyraste elräkning](https://www.svt.se/nyheter/inrikes/nu-kommer-arets-dyraste-elrakning-de-drabbas-varst), 6 January 2022
6. Vattenfall, [Elmarknaden just nu, 1 December 2026](https://www.placera.se/pressmeddelanden/elmarknaden-just-nu-mildare-och-blasigare-vader-kan-dampa-elpriserna-20261201)
7. Energimyndigheten, [Sveriges energiläge, 27 August 2024](https://energimyndigheten.se/4a4c65/globalassets/om-oss/lagesrapporter/sveriges-energilage/lagesbilder/2024/sveriges-energilage-27-augusti.pdf), page 4
8. NVE, [Kraftsituasjonen, third quarter 2020](https://www.nve.no/media/10990/kraftsituasjonenq3.pdf)
9. Fortum, [What happened to electricity prices](https://www.fortum.com/about-us/blog-podcast/forthedoers-blog/what-happened-electricity-prices), 12 June 2020
10. NVE, [Kraftsituasjonen, fourth quarter and year 2020](https://www.nve.no/media/11490/kraftsituasjonenq4.pdf)
11. Vattenfall, [Elmarknaden just nu, 1 September 2026](https://mb.cision.com/Main/865/4390031/4243403.pdf)
12. NVE, [Kraftsituasjonen, week 25 2020](https://nve.no/media/10226/2020_25_kraftsituasjonen.pdf)
13. SMHI, [Winter 2022](https://www.smhi.se/klimat/klimatet-da-och-nu/arets-och-arstidernas-vader/arets-och-arstidernas-vader-och-vatten/2022-03-02-vintern-2022---forhallandevis-normal)
14. The Local, [Why electricity prices are set for record lows throughout 2020](https://thelocal.se/20200221/why-electricity-prices-are-set-for-record-lows-throughout-2020-in-sweden), 21 February 2020
15. NVE, [Kraftsituasjonen, week 23 2023](https://www.nve.no/media/15674/2023_23_kraftsituasjonen.pdf)
