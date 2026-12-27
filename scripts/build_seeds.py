"""Rebuild the reference seeds from official tables.

Inputs: EIA-930 reference tables, the GHCNh station list and Census metro
populations. The choice of cities per operator is ours; weights are the 2024
population of each city's metro or micro area, scaled to sum to 1.
"""

import argparse
import datetime as dt
from pathlib import Path

import holidays
import pandas as pd

SEEDS = Path(__file__).resolve().parent.parent / "dbt" / "seeds"
EIA_REF = "https://www.eia.gov/electricity/930-content/EIA930_Reference_Tables.xlsx"
EIA_ABOUT = "https://www.eia.gov/electricity/930-content/about.html"
STATIONS = "https://noaa-ghcnh-pds.s3.amazonaws.com/hourly/doc/ghcnh-station-list.csv"
CBSA = (
    "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/metro/totals/"
    "cbsa-est2024-alldata.csv"
)

ZONES = {
    "Eastern": "America/New_York",
    "Central": "America/Chicago",
    "Mountain": "America/Denver",
    "Arizona": "America/Phoenix",
    "Pacific": "America/Los_Angeles",
}
# EIA lists these as "Arizona" (Mountain Standard Time); their load follows local clocks.
ZONE_OVERRIDES = {"EPE": "America/Denver", "PNM": "America/Denver", "WACM": "America/Denver"}

# Named by EIA under "Impact of pseudo-ties and dynamic scheduling on demand forecast".
PSEUDO_TIE = ["AVA", "FPC", "GVL", "LGEE", "PSEI", "SEC", "SPA", "TEPC"]

# operator -> [(ICAO station, start of the Census area name)]
CITIES = {
    "AEC": [("KMGM", "Montgomery, AL"), ("KDHN", "Dothan, AL")],
    "AECI": [("KSGF", "Springfield, MO"), ("KCOU", "Columbia, MO"), ("KJLN", "Joplin, MO")],
    "AVA": [("KGEG", "Spokane"), ("KLWS", "Lewiston, ID")],
    "AZPS": [("KPHX", "Phoenix"), ("KFLG", "Flagstaff"), ("KPRC", "Prescott"), ("KNYL", "Yuma")],
    "BANC": [("KSMF", "Sacramento"), ("KRDD", "Redding"), ("KMOD", "Modesto")],
    "BHBA": [("KRAP", "Rapid City"), ("KCYS", "Cheyenne")],
    "BPAT": [
        ("KEUG", "Eugene"),
        ("KPSC", "Kennewick"),
        ("KOLM", "Olympia"),
        ("KSLE", "Salem, OR"),
    ],
    "CHPD": [("KEAT", "Wenatchee")],
    "CISO": [
        ("KLGB", "Los Angeles"),
        ("KOAK", "San Francisco"),
        ("KONT", "Riverside"),
        ("KSAN", "San Diego"),
        ("KFAT", "Fresno"),
    ],
    "CPLE": [("KRDU", "Raleigh"), ("KFAY", "Fayetteville, NC"), ("KILM", "Wilmington, NC")],
    "CPLW": [("KAVL", "Asheville")],
    "DOPD": [("KEAT", "Wenatchee")],
    "DUK": [("KCLT", "Charlotte-"), ("KGSO", "Greensboro"), ("KGSP", "Greenville-Anderson")],
    "EPE": [("KELP", "El Paso, TX"), ("KLRU", "Las Cruces")],
    "ERCO": [
        ("KDFW", "Dallas"),
        ("KIAH", "Houston"),
        ("KSAT", "San Antonio"),
        ("KAUS", "Austin-"),
        ("KMFE", "McAllen"),
    ],
    "FMPP": [("KMCO", "Orlando"), ("KLAL", "Lakeland")],
    "FPC": [("KPIE", "Tampa"), ("KMCO", "Orlando"), ("KOCF", "Ocala")],
    "FPL": [
        ("KMIA", "Miami-"),
        ("KRSW", "Cape Coral"),
        ("KSRQ", "North Port"),
        ("KMLB", "Palm Bay"),
        ("KDAB", "Deltona"),
    ],
    "GCPD": [("KMWH", "Moses Lake")],
    "GVL": [("KGNV", "Gainesville, FL")],
    "HST": [("KHST", "Miami-")],
    "IID": [("KIPL", "El Centro")],
    "IPCO": [("KBOI", "Boise"), ("KTWF", "Twin Falls"), ("KPIH", "Pocatello")],
    "ISNE": [
        ("KBOS", "Boston"),
        ("KPVD", "Providence"),
        ("KBDL", "Hartford"),
        ("KPWM", "Portland-South"),
        ("KMHT", "Manchester"),
    ],
    "JEA": [("KJAX", "Jacksonville, FL")],
    "LDWP": [("KBUR", "Los Angeles")],
    "LGEE": [("KSDF", "Louisville"), ("KLEX", "Lexington-")],
    "MISO": [
        ("KDTW", "Detroit-"),
        ("KMSP", "Minneapolis"),
        ("KSTL", "St. Louis"),
        ("KIND", "Indianapolis"),
        ("KMSY", "New Orleans"),
    ],
    "NEVP": [("KLAS", "Las Vegas-"), ("KRNO", "Reno")],
    "NSB": [("KDAB", "Deltona")],
    "NWMT": [
        ("KBIL", "Billings"),
        ("KMSO", "Missoula"),
        ("KBZN", "Bozeman"),
        ("KGTF", "Great Falls"),
        ("KHLN", "Helena"),
    ],
    "NYIS": [
        ("KLGA", "New York"),
        ("KBUF", "Buffalo"),
        ("KROC", "Rochester, NY"),
        ("KALB", "Albany-"),
        ("KSYR", "Syracuse"),
    ],
    "PACE": [("KSLC", "Salt Lake City"), ("KOGD", "Ogden"), ("KPVU", "Provo"), ("KIDA", "Idaho F")],
    "PACW": [("KMFR", "Medford"), ("KYKM", "Yakima"), ("KRDM", "Bend")],
    "PGE": [("KPDX", "Portland-Van"), ("KSLE", "Salem, OR")],
    "PJM": [
        ("KORD", "Chicago"),
        ("KDCA", "Washington-"),
        ("KPHL", "Philadelphia"),
        ("KPIT", "Pittsburgh"),
        ("KCLE", "Cleveland, OH"),
    ],
    "PNM": [("KABQ", "Albuquerque"), ("KSAF", "Santa Fe")],
    "PSCO": [("KDEN", "Denver"), ("KGXY", "Greeley"), ("KGJT", "Grand Junction")],
    "PSEI": [("KSEA", "Seattle"), ("KBLI", "Bellingham"), ("KOLM", "Olympia")],
    "SC": [("KMYR", "Myrtle Beach"), ("KCHS", "Charleston-North")],
    "SCEG": [("KCAE", "Columbia, SC"), ("KCHS", "Charleston-North")],
    "SCL": [("KBFI", "Seattle")],
    "SEC": [("KOCF", "Ocala")],
    "SOCO": [
        ("KATL", "Atlanta"),
        ("KBHM", "Birmingham"),
        ("KMOB", "Mobile"),
        ("KSAV", "Savannah"),
        ("KGPT", "Gulfport"),
    ],
    "SPA": [("KSGF", "Springfield, MO")],
    "SRP": [("KPHX", "Phoenix")],
    "SWPP": [
        ("KMCI", "Kansas City"),
        ("KOKC", "Oklahoma City"),
        ("KTUL", "Tulsa"),
        ("KOMA", "Omaha"),
        ("KICT", "Wichita, KS"),
    ],
    "SWPW": [("KCOS", "Colorado Springs"), ("KFNL", "Fort Collins")],
    "TAL": [("KTLH", "Tallahassee")],
    "TEC": [("KTPA", "Tampa")],
    "TEPC": [("KTUS", "Tucson")],
    "TIDC": [("KMOD", "Modesto")],
    "TPWR": [("KTIW", "Seattle")],
    "TVA": [
        ("KBNA", "Nashville"),
        ("KMEM", "Memphis"),
        ("KTYS", "Knoxville"),
        ("KCHA", "Chattanooga"),
        ("KHSV", "Huntsville, AL"),
    ],
    "WACM": [("KCOS", "Colorado Springs"), ("KFNL", "Fort Collins")],
    "WALC": [("KIGM", "Lake Havasu"), ("KNYL", "Yuma")],
}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--eia-ref", default=EIA_REF)
    p.add_argument("--stations", default=STATIONS)
    p.add_argument("--cbsa", default=CBSA)
    a = p.parse_args()
    SEEDS.mkdir(parents=True, exist_ok=True)

    ref = pd.read_excel(a.eia_ref, sheet_name="BAs")
    ref = ref[ref["U.S. BA"] == "Yes"]
    gen_only = ref["Generation Only BA"] == "Yes"
    ops = pd.DataFrame(
        {
            "operator_id": ref["BA Code"],
            "operator_name": ref["BA Name"].str.strip(),
            "region": ref["Region/Country Code"],
            "timezone": ref["Time Zone"].str.strip().map(ZONES),
            "is_generation_only": gen_only,
            "retired_on": pd.to_datetime(ref["Retirement Date"], errors="coerce").dt.date,
        }
    )
    ops["timezone"] = ops["operator_id"].map(ZONE_OVERRIDES).fillna(ops["timezone"])
    assert ops["timezone"].notna().all(), ops[ops["timezone"].isna()]
    ops.sort_values("operator_id").to_csv(SEEDS / "operators.csv", index=False)

    rows = [
        (o, "EIA says pseudo-ties make its forecast and actual demand not comparable", EIA_ABOUT)
        for o in PSEUDO_TIE
    ]
    rows += [
        (o, "Generation only: reports no demand or demand forecast", EIA_ABOUT)
        for o in ops.loc[gen_only.to_numpy(), "operator_id"]
    ]
    pd.DataFrame(sorted(rows), columns=["operator_id", "reason", "source"]).to_csv(
        SEEDS / "excluded_operators.csv", index=False
    )

    st = pd.read_csv(a.stations, dtype=str)
    st = st[st["ICAO"].notna()].drop_duplicates("ICAO").set_index("ICAO")
    st.loc["KCHS", "GHCN_ID"] = "USW00013880"  # the KCHS label sits on a closed naval station
    st.loc["KCYS"] = st.loc["KFEW"]  # NOAA files Cheyenne's airport under the air base code
    pop = pd.read_csv(a.cbsa, encoding="latin-1")
    pop = pop[pop["LSAD"].isin(["Metropolitan Statistical Area", "Micropolitan Statistical Area"])]
    out = []
    for op, cities in CITIES.items():
        found = []
        for icao, name in cities:
            hit = pop[pop["NAME"].str.startswith(name)]
            assert len(hit) == 1, (op, name, list(hit["NAME"]))
            assert icao in st.index, (op, icao)
            found.append((icao, hit.iloc[0]["NAME"], int(hit.iloc[0]["POPESTIMATE2024"])))
        total = sum(f[2] for f in found)
        for i, (icao, name, n) in enumerate(found):
            w = round(n / total, 6)
            if i == len(found) - 1:
                w = round(1 - sum(r[4] for r in out if r[0] == op), 6)
            out.append((op, st.loc[icao, "GHCN_ID"], icao, name, w, "Census CBSA-EST2024"))
    cols = ["operator_id", "station_id", "icao", "city_area", "weight", "source"]
    pd.DataFrame(out, columns=cols).to_csv(SEEDS / "ba_station_map.csv", index=False)

    days = holidays.country_holidays("US", years=range(2019, dt.date.today().year + 3))
    hol = pd.DataFrame(sorted(days.items()), columns=["holiday_date", "holiday_name"])
    hol.to_csv(SEEDS / "us_holidays.csv", index=False)


if __name__ == "__main__":
    main()
