# EV and ES95: the two numbers

PW05-CD-01, Part A. This page does not choose a definition. The open choices are in part 4.

## 1. The two numbers

**EV (expected value).** EV is the average result we expect over many contract years, good and bad together. The specification calculates it as the mean; the option for historical data uses the median, the result in the middle, which shows a typical year instead.

**ES95 (expected shortfall at 95%).** ES95 is the average result of the worst 5% of cases. It shows how much we lose when things go badly, so a number closer to zero, or above zero, is better.

**Example.** Two countries can have the same EV and a very different risk. Each country has 200 simulated years:

| Country | 190 years | 10 worst years | EV (mean) | ES95 |
| --- | --- | --- | --- | --- |
| A | +2% each | -10% each | +1.4% | -10% |
| B | +4% each | -48% each | +1.4% | -48% |

With EV only, A and B look equal. ES95 shows that a bad year in B costs almost five times more.

## 2. What the six SE3 years tell us

The return is the result divided by the PPA payment. The result in EUR/MWh is per MWh of expected wind output.

| Contract year | Return | PPA price, EUR/MWh | Result, EUR/MWh |
| --- | --- | --- | --- |
| 2020 | -35.6% | 37.06 | -13.18 |
| 2021 | +137.0% | 17.01 | +23.30 |
| 2022 | +11.0% | 58.24 | +6.43 |
| 2023 | -14.5% | 89.95 | -13.03 |
| 2024 | -11.5% | 45.92 | -5.29 |
| 2025 | -3.5% | 34.26 | -1.20 |

| Years used | Mean return | Median return | Mean, EUR/MWh | Median, EUR/MWh |
| --- | --- | --- | --- | --- |
| All six years | +13.8% | -7.5% | -0.49 | -3.24 |
| Without 2021 | -10.8% | -11.5% | -5.25 | -5.29 |
| Without 2022 and 2023 (crisis switch) | +21.6% | -7.5% | +0.91 | -3.24 |

- **Four of the six years lose money.**
- **One year decides the average.** In 2021 the market price rose from 21 to 66 EUR/MWh after the contract price was fixed. The percentage is also large because the PPA price that year was only 17 EUR/MWh.
- **The crisis switch does not remove the extreme year.** It removes 2022 and 2023 but keeps 2021, so the average goes up, not down.

To print these numbers: `python -m metrics.ev_es --zone SE3`

## 3. What the six years cannot tell us

- **They give no ES95.** 5% of six years is less than one year. The formula would only return the worst year, 2020.
- **They probably do not include a very bad year.** If years were independent, there is a 74% chance (0.95^6) that six years include none of the worst 5%.
- **They do not show all the risks.** The back-test leaves out the battery and imbalance. It also keeps the wind volume the same every year, so it does not show volume risk.

## 4. Questions for Methodology

**Q1. Mean or median for EV?**

- Mean: counts the size of every gain and every loss. One extreme year can change it a lot.
- Median: shows a typical year and is less sensitive to one extreme year. It does not show how large the gains and losses are.

**Q2. Years, months or weeks for ES95?**

- Years: match the risk, because the contract runs for one year. They need a simulation.
- Months or weeks: are real data (83 months since January 2020, about 360 weeks). But a bad week is not a bad year.

**Q3. What is the right minimum number of results?**

- Years: the specification uses 200, so the worst 5% is 10 years. A higher minimum gives a more stable ES95 but needs more simulated years.
- Months and weeks: there is no minimum today. With 83 months, the worst 5% is only 5 months; with 360 weeks, it is 18 weeks.

**Q4. Percent or EUR as the main number?** The specification reports both.

- Percent: easy to compare between countries. It becomes very large when the PPA price is low, as in 2021.
- EUR: shows the real size of the gain or loss. It is harder to compare between countries with different prices.
- The choice matters: for SE3 the mean return is positive (+13.8%), but the mean in EUR/MWh is slightly negative (-0.49).
