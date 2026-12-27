# Finding: does extreme weather break the forecasts?

**In percentage terms, no clear change.** For each degree Fahrenheit above 65, the average
percentage error was <!--n:finding.specs.main.cdd.estimate:.3f-->x<!--/n--> points different
(95% interval <!--n:finding.specs.main.cdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.main.cdd.hi:.3f-->x<!--/n-->). For each degree below 65 it was
<!--n:finding.specs.main.hdd.estimate:.3f-->x<!--/n--> (<!--n:finding.specs.main.hdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.main.hdd.hi:.3f-->x<!--/n-->). Both intervals
include zero.

**In megawatts, yes.** Demand is higher on hot and cold days, so an equal percentage miss is a larger
miss. Measured against each operator's typical demand, error was
<!--n:finding.specs.error_over_median_demand.cdd.estimate:.3f-->x<!--/n--> points higher per degree of heat
(<!--n:finding.specs.error_over_median_demand.cdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.error_over_median_demand.cdd.hi:.3f-->x<!--/n-->) and
<!--n:finding.specs.error_over_median_demand.hdd.estimate:.3f-->x<!--/n--> per degree of cold
(<!--n:finding.specs.error_over_median_demand.hdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.error_over_median_demand.hdd.hi:.3f-->x<!--/n-->).

Holidays were harder in percentage terms: error was <!--n:finding.specs.main.holiday.estimate:.2f-->x<!--/n--> points higher
(<!--n:finding.specs.main.holiday.lo:.2f-->x<!--/n--> to <!--n:finding.specs.main.holiday.hi:.2f-->x<!--/n-->).

## Model

- **Data:** <!--n:finding.specs.main.n_hours:,-->x<!--/n--> scored hours from <!--n:finding.specs.main.operators:d-->x<!--/n--> ranked operators,
  <!--n:finding.first_day:-->x<!--/n--> to <!--n:finding.last_day:-->x<!--/n-->. Source: `core.fct_forecast_hour`.
- **Outcome:** absolute percentage error, |forecast - demand| / demand, in percent.
- **Explained by:** cooling degrees (above 65F), heating degrees (below 65F) and U.S. holiday.
- **Held constant:** each operator's average, and each of the 168 local hours of the week.
- **Interval:** standard errors clustered two ways, by operator and by date. Critical values use a t
  distribution with one less than the number of operators as degrees of freedom.
- **Run it:** `make weather`. Every number here comes from `site/data/finding.json`.

## Other versions

| Version | Heat, points per degree F | Cold, points per degree F |
|---|---|---|
| Main | <!--n:finding.specs.main.cdd.estimate:.3f-->x<!--/n--> (<!--n:finding.specs.main.cdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.main.cdd.hi:.3f-->x<!--/n-->) | <!--n:finding.specs.main.hdd.estimate:.3f-->x<!--/n--> (<!--n:finding.specs.main.hdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.main.hdd.hi:.3f-->x<!--/n-->) |
| Errors capped at 100% | <!--n:finding.specs.ape_capped_at_100.cdd.estimate:.3f-->x<!--/n--> (<!--n:finding.specs.ape_capped_at_100.cdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.ape_capped_at_100.cdd.hi:.3f-->x<!--/n-->) | <!--n:finding.specs.ape_capped_at_100.hdd.estimate:.3f-->x<!--/n--> (<!--n:finding.specs.ape_capped_at_100.hdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.ape_capped_at_100.hdd.hi:.3f-->x<!--/n-->) |
| Capped, since 2023 | <!--n:finding.specs.since_2023.cdd.estimate:.3f-->x<!--/n--> (<!--n:finding.specs.since_2023.cdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.since_2023.cdd.hi:.3f-->x<!--/n-->) | <!--n:finding.specs.since_2023.hdd.estimate:.3f-->x<!--/n--> (<!--n:finding.specs.since_2023.hdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.since_2023.hdd.hi:.3f-->x<!--/n-->) |
| Error over typical demand | <!--n:finding.specs.error_over_median_demand.cdd.estimate:.3f-->x<!--/n--> (<!--n:finding.specs.error_over_median_demand.cdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.error_over_median_demand.cdd.hi:.3f-->x<!--/n-->) | <!--n:finding.specs.error_over_median_demand.hdd.estimate:.3f-->x<!--/n--> (<!--n:finding.specs.error_over_median_demand.hdd.lo:.3f-->x<!--/n--> to <!--n:finding.specs.error_over_median_demand.hdd.hi:.3f-->x<!--/n-->) |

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
- <!--n:finding.share_ape_over_100:.2%-->x<!--/n--> of scored hours have an error over 100%. Capping them narrows
  the intervals and does not change the answer.
