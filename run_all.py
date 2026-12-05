import os
import argparse
import time
from src import config
from src import load_data
from src import make_sites
from src import model
from src import eb_rank
from src import test_ranking
from src import make_maps
from src import site_sheets
from src import data_checks


def get_args():
    parser = argparse.ArgumentParser(description="Case 3: accident blackspot ranking with Empirical Bayes")
    parser.add_argument("--data", default=config.DATA_FILE, help="path to US_Accidents_March23.csv")
    parser.add_argument("--state", default=config.STATE, help="two-letter state code, e.g. GA")
    parser.add_argument("--out", default=config.OUTPUT_DIR, help="folder for results")
    return parser.parse_args()


def analyse(accidents, state, out_dir, use_checks):
    os.makedirs(out_dir, exist_ok=True)
    accidents = make_sites.add_xy(accidents)
    accidents = make_sites.add_site_type(accidents)
    accidents = make_sites.add_site_id(accidents)

    sites, main_source = make_sites.build_sites(accidents, state)
    sites = make_sites.flag_sudden_drop(sites, use_checks)
    make_sites.site_summary(sites).to_csv(out_dir + "/sites_summary.csv")
    print("  sites:", len(sites), " flagged sudden drop:", int(sites["flag_sudden_drop"].sum()))

    sites, alphas, use_nb, model_table = model.run(sites, out_dir)
    sites = eb_rank.add_eb(sites)
    sites = eb_rank.add_recent_eb(sites)
    sites = eb_rank.add_year_factors(sites)
    sites = eb_rank.add_ranks(sites)
    eb_rank.top_list(sites, "rank_eb").to_csv(out_dir + "/top50_empirical_bayes.csv")
    eb_rank.top_list(sites, "rank_raw").to_csv(out_dir + "/top50_raw_count.csv")

    sites, test_table, coverage_factor, diffs = test_ranking.run(sites, out_dir)

    result = {}
    result["accidents"] = accidents
    result["sites"] = sites
    result["main_source"] = main_source
    result["alphas"] = alphas
    result["use_nb"] = use_nb
    result["model_table"] = model_table
    result["test_table"] = test_table
    result["coverage_factor"] = coverage_factor
    result["diffs"] = diffs
    result["info"] = {"accidents": len(accidents), "sites": len(sites)}
    return result


def write_summary(out_dir, state, clean_report, stacked_count, result, comparison):
    sites = result["sites"]
    test_table = result["test_table"]
    lines = []
    lines.append("# Results for " + state)
    lines.append("")
    lines.append("## 1. Data cleaning")
    for step in clean_report:
        lines.append("- " + step + ": " + str(clean_report[step]))
    lines.append("- found (kept): accidents on stacked GPS points (" + str(config.STACK_LIMIT) + "+ accidents on the exact same point): " + str(stacked_count) + ". They are kept in the main result and removed only in the side check (version 3).")
    lines.append("- accidents used for the main analysis: " + str(result["info"]["accidents"]))
    lines.append("")
    lines.append("## 2. Sites")
    lines.append("- Number of sites: " + str(len(sites)))
    lines.append("- Intersections: " + str(int((sites["site_type"] == "intersection").sum())))
    lines.append("- Road stretches: " + str(int((sites["site_type"] == "stretch").sum())))
    lines.append("- Sites with 0 accidents in 2016-2019 (seen only later): " + str(int((sites["before_count"] == 0).sum())))
    lines.append("- Sites flagged 'sudden drop' (10+ a year in 2016-2018, then a third or less in 2019; kept out of the ranking): " + str(int(sites["flag_sudden_drop"].sum())))
    lines.append("")
    lines.append("## 3. Poisson or negative binomial? (separate model per site type)")
    lines.append(result["model_table"].to_markdown(index=False))
    lines.append("")
    alpha_parts = []
    for site_type in result["alphas"]:
        alpha_parts.append(site_type + " alpha = " + str(round(result["alphas"][site_type], 3)))
    alpha_text = ", ".join(alpha_parts)
    if result["use_nb"]:
        lines.append("Decision: the data is overdispersed, so negative binomial models are used (" + alpha_text + ").")
    else:
        lines.append("Decision: overdispersion is small for at least one site type; negative binomial is still used for EB (" + alpha_text + ").")
    lines.append("")
    lines.append("## 4. Test on 2020-2021 (top " + str(config.TOP_N) + ")")
    lines.append(test_table.to_markdown(index=False))
    lines.append("")
    lines.append("- Main data source used for the coverage check: " + result["main_source"])
    lines.append("- Coverage factor (2020-2021 accidents seen / expected from 2016-2019 model): " + str(round(result["coverage_factor"], 2)))
    for name in result["diffs"]:
        difference = result["diffs"][name][0]
        low = result["diffs"][name][1]
        high = result["diffs"][name][2]
        lines.append("- " + name + ", accidents 2020-2021: " + str(round(difference)) + " (95% bootstrap range " + str(round(low)) + " to " + str(round(high)) + ")")
    eb_row = test_table[test_table["method"].str.startswith("EB weighted")].iloc[0]
    for i, row in test_table.iterrows():
        if row["method"].startswith("EB weighted"):
            continue
        if eb_row["accidents 2020-2021"] > row["accidents 2020-2021"]:
            word = "MORE"
        elif eb_row["accidents 2020-2021"] < row["accidents 2020-2021"]:
            word = "FEWER"
        else:
            word = "THE SAME NUMBER OF"
        lines.append("- Our EB top " + str(config.TOP_N) + " had " + word + " accidents in 2020-2021 than '" + row["method"] + "'.")
    lines.append("")
    lines.append("## 5. Which years to rank with? (chosen without looking at 2020-2021)")
    lines.append("Rank with years up to " + str(config.VALIDATION_YEAR - 1) + ", then count accidents in " + str(config.VALIDATION_YEAR) + " at the top " + str(config.TOP_N) + ".")
    lines.append("")
    lines.append(result["validation"].to_markdown(index=False))
    lines.append("")
    lines.append("## 6. Effect of the data checks (3 versions)")
    lines.append("Shares in each version are out of the accidents used in that version.")
    lines.append("")
    lines.append(comparison.to_markdown(index=False))
    lines.append("")
    with open(out_dir + "/results_summary.md", "w") as f:
        f.write("\n".join(lines))


def main():
    args = get_args()
    state = args.state.upper()
    out_dir = os.path.join(args.out, state)
    os.makedirs(out_dir, exist_ok=True)
    start = time.time()

    print("Step 1/9: reading data for", state)
    raw = load_data.read_state(args.data, state, os.path.join(out_dir, "state_raw.pkl"))
    accidents, clean_report = load_data.clean(raw)
    coverage = load_data.coverage_table(accidents)
    coverage.to_csv(out_dir + "/data_coverage_by_year_source.csv")
    test_ranking.coverage_plot(coverage, out_dir + "/data_coverage.png")
    print("  accidents after cleaning:", len(accidents))

    print("Step 2/9: finding stacked GPS points")
    accidents, stacked_table = load_data.mark_stacked(accidents)
    stacked_table.to_csv(out_dir + "/data_check_stacked_points.csv")
    data_checks.stacked_plot(accidents, out_dir + "/data_check_stacked_points.png")
    stacked_count = int(accidents["Stacked"].sum())
    print("  accidents on stacked points:", stacked_count)

    print("Step 3/9: analysis WITHOUT data checks (for comparison)")
    before_fix = analyse(accidents.copy(), state, os.path.join(out_dir, "before_fixes"), use_checks=False)
    data_checks.problem_examples_plot(before_fix["sites"], out_dir + "/data_check_problem_examples.png")

    print("Step 4/9: side check: stacked points removed")
    unstacked = accidents[accidents["Stacked"] == 0].copy()
    side = analyse(unstacked, state, os.path.join(out_dir, "side_check_stacked_removed"), use_checks=True)

    print("Step 5/9: main analysis: all accidents, sudden-drop check on")
    result = analyse(accidents.copy(), state, out_dir, use_checks=True)
    print(result["model_table"].to_string(index=False))
    print(result["test_table"].to_string(index=False))
    result["sites"][result["sites"]["flag_sudden_drop"] == 1].round(3).to_csv(out_dir + "/data_check_sudden_drop_sites.csv")
    validation = test_ranking.validate_windows(result["sites"])
    validation.to_csv(out_dir + "/validation_window_choice.csv", index=False)
    result["validation"] = validation
    print(validation.to_string(index=False))

    print("Step 6/9: comparing the versions")
    versions = [
        ("1. no data checks", before_fix),
        ("2. sudden-drop check (MAIN)", result),
        ("3. side check: stacked points removed", side),
    ]
    comparison = data_checks.fix_comparison(versions)
    comparison.to_csv(out_dir + "/data_check_fix_comparison.csv", index=False)
    data_checks.fix_comparison_plot(comparison, out_dir + "/data_check_fix_comparison.png")

    print("Step 7/9: making maps")
    make_maps.run(result["sites"], state, out_dir)

    print("Step 8/9: making site sheets for top 3")
    site_sheets.run(result["sites"], result["accidents"], state, out_dir)

    print("Step 9/9: saving tables and summary")
    result["sites"].round(4).to_csv(out_dir + "/all_sites_ranked.csv")
    write_summary(out_dir, state, clean_report, stacked_count, result, comparison)

    print("Done in", round(time.time() - start), "seconds. Results are in", out_dir)


if __name__ == "__main__":
    main()
