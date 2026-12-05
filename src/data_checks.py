import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src import config


def stacked_plot(accidents, out_file):
    years = sorted(accidents["Year"].unique())
    normal = []
    stacked = []
    for year in years:
        this_year = accidents[accidents["Year"] == year]
        stacked.append(int(this_year["Stacked"].sum()))
        normal.append(len(this_year) - int(this_year["Stacked"].sum()))

    names = []
    for year in years:
        names.append(str(year))

    plt.figure(figsize=(8, 5))
    plt.bar(names, normal, label="normal points")
    plt.bar(names, stacked, bottom=normal, color="orange",
            label="stacked points (" + str(config.STACK_LIMIT) + "+ accidents on the exact same spot)")
    plt.ylabel("Accidents")
    plt.title("How often accidents are pinned to the same GPS point")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    plt.close()


def problem_examples_plot(sites_before_fix, out_file, how_many=8):
    top = sites_before_fix.sort_values("rank_raw").head(how_many)
    years = list(range(config.FIRST_YEAR, config.LAST_YEAR + 1))
    plt.figure(figsize=(9, 5))
    for site_id, row in top.iterrows():
        counts = []
        for year in years:
            counts.append(row["count_" + str(year)])
        name = str(row["street"])[:25] + " (#" + str(int(row["rank_raw"])) + ")"
        plt.plot(years, counts, marker="o", label=name)
    start = config.AFTER_YEARS[0] - 0.5
    end = config.AFTER_YEARS[-1] + 0.5
    plt.axvspan(start, end, color="grey", alpha=0.15, label="test years")
    plt.ylabel("Accidents per year")
    plt.title("Top raw-count sites with no data checks: many suddenly vanish after 2018")
    plt.legend(fontsize=7)
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    plt.close()


def fix_comparison(versions):
    rows = []
    for version in versions:
        label = version[0]
        result = version[1]
        for i, test_row in result["test_table"].iterrows():
            row = {}
            row["version"] = label
            row["method"] = test_row["method"]
            row["accidents used"] = result["info"]["accidents"]
            row["sites"] = result["info"]["sites"]
            row["share 2016-2019 %"] = test_row["share of state 2016-2019 %"]
            row["share 2020-2021 %"] = test_row["share of state 2020-2021 %"]
            row["accidents 2020-2021"] = test_row["accidents 2020-2021"]
            row["top sites with 0 accidents in 2019"] = test_row["sites with 0 accidents in 2019"]
            row["top sites with 0 accidents later"] = test_row["sites with 0 accidents later"]
            rows.append(row)
    return pd.DataFrame(rows)


def fix_comparison_plot(comparison, out_file):
    methods = list(comparison["method"].unique())
    versions = list(comparison["version"].unique())
    colors = ["lightgrey", "tab:green", "tab:orange", "tab:blue"]
    x = np.arange(len(methods))
    width = 0.8 / len(versions)

    plt.figure(figsize=(11, 5.5))
    number = 0
    for version in versions:
        part = comparison[comparison["version"] == version]
        part = part.set_index("method").reindex(methods)
        place = x - 0.4 + width / 2 + number * width
        plt.bar(place, part["share 2020-2021 %"], width=width, color=colors[number % 4], label=version)
        number = number + 1

    labels = []
    for method in methods:
        text = method.replace(", ", ",\n")
        text = text.replace(" (", "\n(")
        labels.append(text)
    plt.xticks(x, labels, fontsize=8)
    plt.ylabel("% of 2020-2021 accidents at the top " + str(config.TOP_N) + "\n(of the accidents used in that version)")
    plt.title("Effect of the data checks on the 2020-2021 test")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    plt.close()
