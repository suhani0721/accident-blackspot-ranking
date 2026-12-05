import numpy as np
import pandas as pd
from src import config
from src import model


def year_columns(years):
    columns = []
    for year in years:
        columns.append("count_" + str(year))
    return columns


def eb_score_for_years(sites, years):
    copy = sites.copy()
    copy["before_count"] = copy[year_columns(years)].sum(axis=1)
    copy, alphas, use_nb, table = model.run(copy, None, save=False)

    expected = copy["predicted"]
    seen = copy["before_count"]
    weight = 1 / (1 + copy["alpha"] * expected)
    eb = weight * expected + (1 - weight) * seen
    excess = eb - expected
    return excess * sites["severity_factor"]


def add_recent_eb(sites):
    sites["recent_weighted_excess"] = eb_score_for_years(sites, config.RECENT_YEARS)
    return sites


def add_eb(sites):
    years = len(config.BEFORE_YEARS)
    expected = sites["predicted"]
    seen = sites["before_count"]

    weight = 1 / (1 + sites["alpha"] * expected)
    sites["eb_weight"] = weight
    sites["eb_expected"] = weight * expected + (1 - weight) * seen
    sites["excess"] = sites["eb_expected"] - expected

    total_seen = seen.sum()
    if total_seen < 1:
        total_seen = 1
    state_severity = sites["before_weighted"].sum() / total_seen
    site_severity = sites["before_severity"].fillna(state_severity)
    sites["severity_factor"] = site_severity / state_severity
    sites["weighted_excess"] = sites["excess"] * sites["severity_factor"]

    sites["eb_expected_per_year"] = sites["eb_expected"] / years
    sites["excess_per_year"] = sites["excess"] / years
    sites["weighted_excess_per_year"] = sites["weighted_excess"] / years
    return sites


def add_year_factors(sites):
    last_year = "count_" + str(config.BEFORE_YEARS[-1])
    group = sites["site_type"] + "_" + sites["road_class"]

    share_of_group = {}
    for name in group.unique():
        in_group = sites[group == name]
        all_years = in_group["before_count"].sum()
        if all_years < 1:
            all_years = 1
        share_of_group[name] = in_group[last_year].sum() / all_years

    sites["last_year_share"] = group.map(share_of_group)
    sites["predicted_last_year"] = sites["predicted"] * sites["last_year_share"]
    sites["eb_expected_last_year"] = sites["eb_expected"] * sites["last_year_share"]
    sites["weighted_excess_last_year"] = sites["weighted_excess"] * sites["last_year_share"]
    return sites


def rank_by(sites, columns, only_checked):
    if only_checked:
        pool = sites[sites["flag_sudden_drop"] == 0]
    else:
        pool = sites
    pool = pool.sort_values(columns, ascending=False)

    ranks = pd.Series(len(sites) + 1, index=sites.index)
    ranks[pool.index] = np.arange(1, len(pool) + 1)
    return ranks.astype(int)


def add_ranks(sites):
    last_year = "count_" + str(config.BEFORE_YEARS[-1])
    sites["rank_eb"] = rank_by(sites, ["weighted_excess_last_year"], True)
    sites["rank_eb_expected"] = rank_by(sites, ["eb_expected_last_year"], True)
    sites["rank_eb_recent"] = rank_by(sites, ["recent_weighted_excess"], True)
    sites["rank_raw"] = rank_by(sites, ["before_count", "before_weighted"], False)
    sites["rank_raw_checked"] = rank_by(sites, ["before_count", "before_weighted"], True)
    sites["rank_raw_last_year"] = rank_by(sites, [last_year, "before_count"], False)
    return sites


def top_list(sites, rank_column):
    columns = ["street", "city", "county", "site_type", "road_class", "lat", "lng",
               "before_count", "count_" + str(config.BEFORE_YEARS[-1]), "predicted", "eb_expected",
               "excess", "severity_factor", "weighted_excess", "weighted_excess_last_year",
               "recent_weighted_excess", "flag_sudden_drop", "rank_eb", "rank_eb_recent",
               "rank_raw", "rank_raw_checked"]
    top = sites[sites[rank_column] <= config.TOP_N]
    top = top.sort_values(rank_column)
    return top[columns].round(3)
