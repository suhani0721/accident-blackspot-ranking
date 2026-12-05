import re
import numpy as np
import pandas as pd
from src import config


def add_xy(df):
    middle_lat = df["Start_Lat"].mean()
    df["X"] = df["Start_Lng"] * 111320 * np.cos(np.radians(middle_lat))
    df["Y"] = df["Start_Lat"] * 110540
    return df


def add_site_type(df):
    near_junction = df["Traffic_Signal"] + df["Stop"] + df["Give_Way"] + df["Roundabout"] + df["Junction"]
    df["Site_Type"] = "stretch"
    df.loc[near_junction > 0, "Site_Type"] = "intersection"
    return df


def cell_number(values, size):
    return np.floor(values / size).astype(int).astype(str)


def add_site_id(df):
    small_x = cell_number(df["X"], config.INTERSECTION_CELL_M)
    small_y = cell_number(df["Y"], config.INTERSECTION_CELL_M)
    big_x = cell_number(df["X"], config.STRETCH_CELL_M)
    big_y = cell_number(df["Y"], config.STRETCH_CELL_M)

    intersection_id = "I_" + small_x + "_" + small_y
    stretch_id = "S_" + df["Street"] + "_" + big_x + "_" + big_y

    df["Site_ID"] = stretch_id
    is_intersection = df["Site_Type"] == "intersection"
    df.loc[is_intersection, "Site_ID"] = intersection_id[is_intersection]
    return df


def road_class(street, state):
    if street.startswith("I-") or " I-" in street:
        return "interstate"
    if state in config.HIDDEN_INTERSTATES:
        low = config.HIDDEN_INTERSTATES[state][0]
        high = config.HIDDEN_INTERSTATES[state][1]
        found = re.search(r"\b" + state + r"-(\d+)\b", street)
        if found:
            number = int(found.group(1))
            if number >= low and number <= high:
                return "interstate"
    highway_words = ["US-", "US HIGHWAY", "HWY", "HIGHWAY", "FWY", "FREEWAY", "EXPY",
                     "EXPRESSWAY", "PKWY", "PARKWAY", "STATE ROUTE", "SR-", "ROUTE", state + "-"]
    for word in highway_words:
        if word in street:
            return "highway"
    return "local"


def most_common(df, column):
    counts = df.groupby(["Site_ID", column]).size()
    counts = counts.reset_index(name="n")
    counts = counts.sort_values(["Site_ID", "n"], ascending=[True, False])
    counts = counts.drop_duplicates(subset="Site_ID")
    counts = counts.set_index("Site_ID")
    return counts[column]


def count_in_years(df, years, value=None):
    part = df[df["Year"].isin(years)]
    if value is None:
        return part.groupby("Site_ID").size()
    return part.groupby("Site_ID")[value].sum()


def build_sites(df, state):
    g = df.groupby("Site_ID")

    sites = pd.DataFrame(index=g.size().index)
    sites["site_type"] = g["Site_Type"].first()
    sites["street"] = most_common(df, "Street")
    sites["city"] = most_common(df, "City")
    sites["county"] = most_common(df, "County")
    sites["lat"] = g["Start_Lat"].mean()
    sites["lng"] = g["Start_Lng"].mean()
    sites["x"] = g["X"].mean()
    sites["y"] = g["Y"].mean()
    sites["total_count"] = g.size()
    if "Stacked" in df.columns:
        sites["stacked_count"] = g["Stacked"].sum()

    streets = sites["street"].unique()
    class_of_street = {}
    for s in streets:
        class_of_street[s] = road_class(s, state)
    sites["road_class"] = sites["street"].map(class_of_street)

    sites["signal"] = (g["Traffic_Signal"].mean() >= 0.5).astype(int)
    sites["stop"] = (g["Stop"].mean() >= 0.5).astype(int)
    sites["crossing"] = (g["Crossing"].mean() >= 0.5).astype(int)
    sites["junction"] = (g["Junction"].mean() >= 0.5).astype(int)

    area_x = cell_number(sites["x"], config.AREA_CELL_M)
    area_y = cell_number(sites["y"], config.AREA_CELL_M)
    sites["area"] = area_x + "_" + area_y
    sites_in_area = sites["area"].value_counts()
    sites["area_density"] = np.log1p(sites["area"].map(sites_in_area))

    year_counts = pd.crosstab(df["Site_ID"], df["Year"])
    for year in range(config.FIRST_YEAR, config.LAST_YEAR + 1):
        if year in year_counts.columns:
            sites["count_" + str(year)] = year_counts[year]
        else:
            sites["count_" + str(year)] = 0

    sites["before_count"] = count_in_years(df, config.BEFORE_YEARS)
    sites["before_weighted"] = count_in_years(df, config.BEFORE_YEARS, "Weight")
    sites["after_count"] = count_in_years(df, config.AFTER_YEARS)
    sites["after_weighted"] = count_in_years(df, config.AFTER_YEARS, "Weight")

    main_source = df["Source"].value_counts().index[0]
    same_source = df[df["Source"] == main_source]
    sites["after_count_main_source"] = count_in_years(same_source, config.AFTER_YEARS)

    sites = sites.fillna(0)
    for col in ["before_count", "after_count", "after_count_main_source"]:
        sites[col] = sites[col].astype(int)

    sites["before_severity"] = np.nan
    has_accidents = sites["before_count"] > 0
    sites.loc[has_accidents, "before_severity"] = sites["before_weighted"] / sites["before_count"]

    sites.index.name = "site_id"
    return sites, main_source


def flag_sudden_drop(sites, use_checks):
    early_columns = []
    for year in config.DROP_EARLY_YEARS:
        early_columns.append("count_" + str(year))
    check_column = "count_" + str(config.DROP_CHECK_YEAR)

    sites["early_mean"] = sites[early_columns].mean(axis=1)
    big_before = sites["early_mean"] >= config.DROP_MIN_EARLY_MEAN
    small_after = sites[check_column] <= config.DROP_RATIO * sites["early_mean"]

    sites["flag_sudden_drop"] = 0
    if use_checks:
        sites.loc[big_before & small_after, "flag_sudden_drop"] = 1
    return sites


def site_summary(sites):
    groups = sites.groupby(["site_type", "road_class"])["total_count"]
    table = pd.DataFrame()
    table["sites"] = groups.size()
    table["accidents"] = groups.sum()
    table["mean_per_site"] = groups.mean()
    return table.round(2)
