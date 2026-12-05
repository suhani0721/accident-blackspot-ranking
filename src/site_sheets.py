import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from src import config

WET_WORDS = ["Rain", "Drizzle", "Snow", "Sleet", "Ice", "Thunder", "Storm", "Fog", "Mist", "Haze", "Hail"]
RUSH_HOURS = [7, 8, 9, 16, 17, 18]


def wet_share(accidents):
    pattern = "|".join(WET_WORDS)
    wet = accidents["Weather_Condition"].astype(str).str.contains(pattern, case=False)
    return wet.mean()


def rush_share(accidents):
    rush = accidents["Hour"].isin(RUSH_HOURS)
    return rush.mean()


def serious_share(accidents):
    serious = accidents["Severity"] >= 3
    return serious.mean()


def suggested_checks(row, here, state):
    checks = []
    if here["Night"].mean() > 1.3 * state["Night"].mean():
        checks.append("Many accidents at night: check street lighting, signs and road markings at night.")
    if wet_share(here) > 1.3 * wet_share(state):
        checks.append("Many accidents in bad weather: check skid resistance, drainage and standing water.")
    if rush_share(here) > 1.3 * rush_share(state):
        checks.append("Many accidents in rush hours: check queues, lane changes and rear-end conflicts.")
    if serious_share(here) > 1.3 * serious_share(state):
        checks.append("More serious accidents than usual: check speeds and roadside hazards.")
    if row["site_type"] == "intersection" and row["signal"] == 1:
        checks.append("Signal-controlled: check signal timing, phases, and whether signals are visible early.")
    if row["site_type"] == "intersection" and row["signal"] == 0:
        checks.append("No signal recorded: check sight distance and who has priority.")
    if row["road_class"] == "interstate":
        checks.append("Interstate location: check ramp merge/diverge lengths and advance signing.")
    if row["crossing"] == 1:
        checks.append("Pedestrian crossing nearby: check crossing visibility and pedestrian phases.")
    checks.append("Visit the site, check police reports and get a traffic count before choosing a fix.")
    return checks


def number(value, digits):
    return str(round(value, digits))


def numbers_text(row):
    years = len(config.BEFORE_YEARS)
    if row["flag_sudden_drop"] == 1:
        check_result = "FAILED"
    else:
        check_result = "passed"
    stacked = 0
    if "stacked_count" in row.index:
        stacked = int(row["stacked_count"])

    lines = []
    lines.append("Location: " + number(row["lat"], 5) + ", " + number(row["lng"], 5))
    lines.append("City / County: " + str(row["city"]) + " / " + str(row["county"]))
    lines.append("Site type: " + row["site_type"] + "   Road class: " + row["road_class"])
    lines.append("Signal: " + str(row["signal"]) + "  Stop: " + str(row["stop"]) + "  Crossing: " + str(row["crossing"]) + "  Junction: " + str(row["junction"]))
    lines.append("")
    lines.append("Accidents 2016-2019 (seen): " + str(int(row["before_count"])) + "  (" + number(row["before_count"] / years, 1) + " per year)")
    lines.append("Expected for similar sites (NB model): " + number(row["predicted_per_year"], 2) + " per year")
    lines.append("Empirical Bayes estimate: " + number(row["eb_expected_per_year"], 2) + " per year  (weight on model = " + number(row["eb_weight"], 3) + ")")
    lines.append("Excess accidents: " + number(row["excess_per_year"], 2) + " per year (4-year average)")
    lines.append("Severity factor: " + number(row["severity_factor"], 2) + "   Weighted excess in 2019 terms: " + number(row["weighted_excess_last_year"], 2))
    lines.append("Data check (sudden drop in 2019): " + check_result + "   Accidents on stacked GPS points here: " + str(stacked))
    lines.append("EB rank: " + str(int(row["rank_eb"])) + "    Raw-count rank: " + str(int(row["rank_raw"])))
    lines.append("Test years: " + str(int(row["after_count"])) + " accidents in 2020-2021")
    return "\n".join(lines)


def year_chart(box, row):
    names = []
    counts = []
    colors = []
    for year in range(config.FIRST_YEAR, config.LAST_YEAR + 1):
        names.append(str(year)[2:])
        counts.append(row["count_" + str(year)])
        if year in config.BEFORE_YEARS:
            colors.append("tab:blue")
        elif year in config.AFTER_YEARS:
            colors.append("tab:red")
        else:
            colors.append("lightgrey")
    box.bar(names, counts, color=colors)
    box.axhline(row["predicted_per_year"], color="black", linestyle="--", label="expected (model)")
    box.set_title("Accidents per year (blue=rank, red=test)", fontsize=9)
    box.legend(fontsize=7)


def notes_text(row, here, state):
    weather = here["Weather_Condition"].value_counts().head(3)
    weather_parts = []
    for name in weather.index:
        weather_parts.append(name + " (" + str(weather[name]) + ")")

    night_here = round(100 * here["Night"].mean())
    night_state = round(100 * state["Night"].mean())

    text = "Top weather: " + ", ".join(weather_parts) + "\n"
    text = text + "Night share: " + str(night_here) + "% (state " + str(night_state) + "%)\n\n"
    text = text + "Suggested checks for the site visit (from data patterns, not a diagnosis):\n"
    for check in suggested_checks(row, here, state):
        text = text + "- " + check + "\n"
    text = text + "\nMap link: https://www.google.com/maps?q=" + number(row["lat"], 5) + "," + number(row["lng"], 5)
    return text


def one_sheet(row, here, state, rank, state_name):
    fig = plt.figure(figsize=(8.27, 11.69))
    title = "Blackspot site sheet #" + str(rank) + " - " + state_name + "\n" + str(row["street"])
    fig.suptitle(title, fontsize=14, fontweight="bold")

    box = fig.add_axes([0.06, 0.66, 0.88, 0.25])
    box.axis("off")
    box.text(0, 1, numbers_text(row), va="top", fontsize=9, family="monospace")

    box = fig.add_axes([0.08, 0.45, 0.38, 0.17])
    year_chart(box, row)

    box = fig.add_axes([0.56, 0.45, 0.38, 0.17])
    hours = here["Hour"].value_counts().reindex(range(24), fill_value=0)
    box.bar(hours.index, hours.values, color="tab:green")
    box.set_title("Accidents by hour of day", fontsize=9)

    box = fig.add_axes([0.08, 0.24, 0.38, 0.15])
    severity = here["Severity"].value_counts().reindex([1, 2, 3, 4], fill_value=0)
    box.bar(["1", "2", "3", "4"], severity.values, color="tab:purple")
    box.set_title("Severity (1 = small traffic impact, 4 = large)", fontsize=9)

    box = fig.add_axes([0.56, 0.24, 0.38, 0.15])
    before = here[here["Year"].isin(config.BEFORE_YEARS)]
    after = here[here["Year"].isin(config.AFTER_YEARS)]
    box.scatter(here["Start_Lng"], here["Start_Lat"], s=4, color="lightgrey")
    box.scatter(before["Start_Lng"], before["Start_Lat"], s=6, color="tab:blue", label="2016-19")
    box.scatter(after["Start_Lng"], after["Start_Lat"], s=6, color="tab:red", label="2020-21")
    box.set_title("Accident points at this site", fontsize=9)
    box.ticklabel_format(useOffset=False)
    box.tick_params(labelsize=6)
    box.legend(fontsize=7)

    box = fig.add_axes([0.06, 0.02, 0.88, 0.18])
    box.axis("off")
    box.text(0, 1, notes_text(row, here, state), va="top", fontsize=8, wrap=True)
    return fig


def run(sites, accidents, state_name, out_dir, how_many=3):
    top = sites[sites["rank_eb"] <= how_many]
    top = top.sort_values("rank_eb")
    pdf = PdfPages(out_dir + "/site_sheets_top3.pdf")
    for site_id, row in top.iterrows():
        rank = int(row["rank_eb"])
        here = accidents[accidents["Site_ID"] == site_id]
        fig = one_sheet(row, here, accidents, rank, state_name)
        fig.savefig(out_dir + "/site_sheet_" + str(rank) + ".png", dpi=120)
        pdf.savefig(fig)
        plt.close(fig)
    pdf.close()
