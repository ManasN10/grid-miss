# Finding: does extreme weather break the forecasts?

**In percentage terms, no clear change.** For each degree Fahrenheit above 65, the average
percentage error was <!--n:finding.specs.main.cdd.estimate:.3f-->−0.032<!--/n--> points different
(95% interval <!--n:finding.specs.main.cdd.lo:.3f-->−0.083<!--/n--> to <!--n:finding.specs.main.cdd.hi:.3f-->0.018<!--/n-->). For each degree below 65 it was
<!--n:finding.specs.main.hdd.estimate:.3f-->−0.040<!--/n--> (<!--n:finding.specs.main.hdd.lo:.3f-->−0.102<!--/n--> to <!--n:finding.specs.main.hdd.hi:.3f-->0.021<!--/n-->). Both intervals
include zero.

**In megawatts, yes.** Demand is higher on hot and cold days, so an equal percentage miss is a larger
miss. Measured against each operator's typical demand, error was
<!--n:finding.specs.error_over_median_demand.cdd.estimate:.3f-->0.088<!--/n--> points higher per degree of heat
(<!--n:finding.specs.error_over_median_demand.cdd.lo:.3f-->0.061<!--/n--> to <!--n:finding.specs.error_over_median_demand.cdd.hi:.3f-->0.114<!--/n-->) and
<!--n:finding.specs.error_over_median_demand.hdd.estimate:.3f-->0.032<!--/n--> per degree of cold
(<!--n:finding.specs.error_over_median_demand.hdd.lo:.3f-->0.009<!--/n--> to <!--n:finding.specs.error_over_median_demand.hdd.hi:.3f-->0.054<!--/n-->).

Holidays were harder in percentage terms: error was <!--n:finding.specs.main.holiday.estimate:.2f-->0.48<!--/n--> points higher
(<!--n:finding.specs.main.holiday.lo:.2f-->0.27<!--/n--> to <!--n:finding.specs.main.holiday.hi:.2f-->0.69<!--/n-->).

## Model

- **Data:** <!--n:finding.specs.main.n_hours:,-->2,794,513<!--/n--> scored hours from <!--n:finding.specs.main.operators:d-->41<!--/n--> ranked operators,
  <!--n:finding.first_day:-->2019-01-07<!--/n--> to <!--n:finding.last_day:-->2026-12-23<!--/n-->. Source: `core.fct_forecast_hour`.
- **Outcome:** absolute percentage error, |forecast - demand| / demand, in percent.
- **Explained by:** cooling degrees (above 65F), heating degrees (below 65F) and U.S. holiday.
- **Held constant:** each operator's average, and each of the 168 local hours of the week.
- **Interval:** standard errors clustered two ways, by operator and by date. Critical values use a t
  distribution with one less than the number of operators as degrees of freedom.
- **Run it:** `make weather`. Every number here comes from `site/data/finding.json`.

## Other versions

| Version | Heat, points per degree F | Cold, points per degree F |
|---|---|---|
| Main | <!--n:finding.specs.main.cdd.estimate:.3f-->−0.032<!--/n--> (<!--n:finding.specs.main.cdd.lo:.3f-->−0.083<!--/n--> to <!--n:finding.specs.main.cdd.hi:.3f-->0.018<!--/n-->) | <!--n:finding.specs.main.hdd.estimate:.3f-->−0.040<!--/n--> (<!--n:finding.specs.main.hdd.lo:.3f-->−0.102<!--/n--> to <!--n:finding.specs.main.hdd.hi:.3f-->0.021<!--/n-->) |
| Errors capped at 100% | <!--n:finding.specs.ape_capped_at_100.cdd.estimate:.3f-->−0.014<!--/n--> (<!--n:finding.specs.ape_capped_at_100.cdd.lo:.3f-->−0.036<!--/n--> to <!--n:finding.specs.ape_capped_at_100.cdd.hi:.3f-->0.008<!--/n-->) | <!--n:finding.specs.ape_capped_at_100.hdd.estimate:.3f-->−0.011<!--/n--> (<!--n:finding.specs.ape_capped_at_100.hdd.lo:.3f-->−0.025<!--/n--> to <!--n:finding.specs.ape_capped_at_100.hdd.hi:.3f-->0.003<!--/n-->) |
| Capped, since 2023 | <!--n:finding.specs.since_2023.cdd.estimate:.3f-->−0.018<!--/n--> (<!--n:finding.specs.since_2023.cdd.lo:.3f-->−0.046<!--/n--> to <!--n:finding.specs.since_2023.cdd.hi:.3f-->0.010<!--/n-->) | <!--n:finding.specs.since_2023.hdd.estimate:.3f-->−0.016<!--/n--> (<!--n:finding.specs.since_2023.hdd.lo:.3f-->−0.035<!--/n--> to <!--n:finding.specs.since_2023.hdd.hi:.3f-->0.004<!--/n-->) |
| Error over typical demand | <!--n:finding.specs.error_over_median_demand.cdd.estimate:.3f-->0.088<!--/n--> (<!--n:finding.specs.error_over_median_demand.cdd.lo:.3f-->0.061<!--/n--> to <!--n:finding.specs.error_over_median_demand.cdd.hi:.3f-->0.114<!--/n-->) | <!--n:finding.specs.error_over_median_demand.hdd.estimate:.3f-->0.032<!--/n--> (<!--n:finding.specs.error_over_median_demand.hdd.lo:.3f-->0.009<!--/n--> to <!--n:finding.specs.error_over_median_demand.hdd.hi:.3f-->0.054<!--/n-->) |

## Limits

- This is a pattern, not a cause. Heat arrives with vacations, solar output and plant outages.
- One slope per direction is a simplification. A record cold snap may behave unlike ten mild ones,
  and the averages here would hide it.
- Up to five airport stations stand in for an operator's whole territory. For operators that span
  many states this blurs the weather, which pulls slopes toward zero.
- The temperature is what happened, not what was forecast. Part of a miss on a hot day is the
  weather forecast's miss.
- Some operators' forecast and demand may cover different territory. The operator averages absorb a
  steady gap, but not one that changes with the seasons.
- <!--n:finding.share_ape_over_100:.2%-->0.62%<!--/n--> of scored hours have an error over 100%. Capping them narrows
  the intervals and does not change the answer.
