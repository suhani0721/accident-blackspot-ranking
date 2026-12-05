import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src import config
from src import eb_rank

METHODS = {
    "EB weighted excess (our ranking)": "rank_eb",
    "EB expected accidents": "rank_eb_expected",
    "EB on recent years only": "rank_eb_recent",
    "Raw count 2016-2019, same data checks": "rank_raw_checked",
    "Raw count 2016-2019 (simple method)": "rank_raw",
    "Raw count last year (2019)": "rank_raw_last_year",
}


def short_label(text):
    text = text.replace(", ", ",\n")
    text = text.replace(" (", "\n(")
    return text


def percent(part, whole):
    return round(100 * part / whole, 2)


def add_future_excess(sites):
    ratio = len(config.AFTER_YEARS) / len(config.BEFORE_YEARS)
    coverage = sites["after_count"].sum() / (sites["predicted"].sum() * ratio)
    sites["after_predicted"] = sites["predicted"] * ratio * coverage
    sites["after_excess"] = sites["after_count"] - sites["after_predicted"]
    return sites, coverage


def compare(sites):
    n = config.TOP_N
    last_year = "count_" + str(config.BEFORE_YEARS[-1])
    total_before = sites["before_count"].sum()
    total_after = sites["after_count"].sum()
    total_after_weighted = sites["after_weighted"].sum()
    total_main = sites["after_count_main_source"].sum()
    if total_main < 1:
        total_main = 1
    raw_top = sites[sites["rank_raw"] <= n].index

    rows = []
    for name in METHODS:
        column = METHODS[name]
        top = sites[sites[column] <= n]

        same_as_raw = 0
        for site in top.index:
            if site in raw_top:
                same_as_raw = same_as_raw + 1

        row = {}
        row["method"] = name
        row["accidents 2016-2019"] = int(top["before_count"].sum())
        row["share of state 2016-2019 %"] = percent(top["before_count"].sum(), total_before)
        for year in config.AFTER_YEARS:
            row["accidents " + str(year)] = int(top["count_" + str(year)].sum())
        row["accidents 2020-2021"] = int(top["after_count"].sum())
        row["share of state 2020-2021 %"] = percent(top["after_count"].sum(), total_after)
        row["severity-weighted 2020-2021"] = round(top["after_weighted"].sum(), 1)
        row["share weighted %"] = percent(top["after_weighted"].sum(), total_after_weighted)
        row["share main source only %"] = percent(top["after_count_main_source"].sum(), total_main)
        row["excess over model 2020-2021"] = round(top["after_excess"].sum(), 1)
        row["sites with 0 accidents later"] = int((top["after_count"] == 0).sum())
        row["sites with 0 accidents in 2019"] = int((top[last_year] == 0).sum())
        row["same sites as raw list"] = same_as_raw
        rows.append(row)

    return pd.DataFrame(rows)


def bootstrap(sites, column_a, column_b, rounds=1000):
    n = config.TOP_N
    list_a = sites[sites[column_a] <= n]["after_count"].values
    list_b = sites[sites[column_b] <= n]["after_count"].values
    dice = np.random.default_rng(1)

    differences = []
    for i in range(rounds):
        pick_a = dice.choice(list_a, size=len(list_a), replace=True)
        pick_b = dice.choice(list_b, size=len(list_b), replace=True)
        differences.append(pick_a.sum() - pick_b.sum())

    low = float(np.percentile(differences, 2.5))
    high = float(np.percentile(differences, 97.5))
    difference = float(list_a.sum() - list_b.sum())
    return difference, low, high


def validate_windows(sites):
    n = config.TOP_N
    target = "count_" + str(config.VALIDATION_YEAR)
    eb_name = "EB top " + str(n) + ": accidents in " + str(config.VALIDATION_YEAR)
    raw_name = "raw top " + str(n) + ": accidents in " + str(config.VALIDATION_YEAR)
    checked = sites[sites["flag_sudden_drop"] == 0]

    rows = []
    for years in config.VALIDATION_WINDOWS:
        raw_score = checked[eb_rank.year_columns(years)].sum(axis=1)
        raw_top = raw_score.sort_values(ascending=False).head(n).index

        eb_score = eb_rank.eb_score_for_years(sites, years)
        eb_score = eb_score[checked.index]
        eb_top = eb_score.sort_values(ascending=False).head(n).index

        row = {}
        row["years used to rank"] = str(years)
        row[eb_name] = int(sites.loc[eb_top, target].sum())
        row[raw_name] = int(sites.loc[raw_top, target].sum())
        rows.append(row)
    return pd.DataFrame(rows)


def top_n_curve(sites, out_file):
    total_after = sites["after_count"].sum()
    sizes = list(range(10, 210, 10))
    plt.figure(figsize=(8, 5))
    for name in METHODS:
        column = METHODS[name]
        shares = []
        for size in sizes:
            picked = sites[sites[column] <= size]
            shares.append(100 * picked["after_count"].sum() / total_after)
        plt.plot(sizes, shares, marker="o", label=name)
    plt.axvline(config.TOP_N, color="grey", linestyle="--")
    plt.xlabel("Number of sites picked (ranked with 2016-2019 data)")
    plt.ylabel("% of the state's 2020-2021 accidents at those sites")
    plt.title("Which ranking finds the sites that had accidents later?")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    plt.close()


def before_after_plot(table, out_file):
    labels = []
    for name in table["method"]:
        labels.append(short_label(name))
    x = np.arange(len(labels))
    plt.figure(figsize=(11, 5.5))
    plt.bar(x - 0.2, table["share of state 2016-2019 %"], width=0.4, label="2016-2019 (used to rank)")
    plt.bar(x + 0.2, table["share of state 2020-2021 %"], width=0.4, label="2020-2021 (test)")
    plt.xticks(x, labels, fontsize=8)
    plt.ylabel("% of all state accidents at the top " + str(config.TOP_N) + " sites")
    plt.title("Regression to the mean: how much each top-" + str(config.TOP_N) + " list drops in the test years")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    plt.close()


def coverage_plot(coverage, out_file):
    plt.figure(figsize=(8, 5))
    bottom = np.zeros(len(coverage))
    for source in coverage.columns:
        if source == "Total":
            continue
        plt.bar(coverage.index.astype(str), coverage[source], bottom=bottom, label=source)
        bottom = bottom + coverage[source].values
    plt.ylabel("Accidents in the data")
    plt.title("Accidents per year and data source (coverage changes)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    plt.close()


def run(sites, out_dir):
    sites, coverage_factor = add_future_excess(sites)
    table = compare(sites)
    table.to_csv(out_dir + "/ranking_test_2020_2021.csv", index=False)
    top_n_curve(sites, out_dir + "/ranking_test_top_n_curve.png")
    before_after_plot(table, out_dir + "/ranking_test_before_after.png")

    diffs = {}
    diffs["EB excess list minus simple raw list"] = bootstrap(sites, "rank_eb", "rank_raw")
    diffs["EB excess list minus raw list with same data checks"] = bootstrap(sites, "rank_eb", "rank_raw_checked")
    diffs["EB expected list minus raw list with same data checks"] = bootstrap(sites, "rank_eb_expected", "rank_raw_checked")
    return sites, table, coverage_factor, diffs
