import os
import pandas as pd
from src import config


def read_state(data_file, state, cache_file):
    if os.path.exists(cache_file):
        print("  using saved file:", cache_file)
        return pd.read_pickle(cache_file)

    if not os.path.exists(data_file):
        raise FileNotFoundError("Data file not found: " + data_file + "  (see README, step 2)")

    parts = []
    reader = pd.read_csv(data_file, usecols=config.COLUMNS, chunksize=500000, low_memory=False)
    for chunk in reader:
        kept = chunk[chunk["State"] == state]
        parts.append(kept)
        print("  read", len(chunk), "rows, kept", len(kept))

    df = pd.concat(parts, ignore_index=True)
    if len(df) == 0:
        raise ValueError("No accidents found for state " + state)

    df.to_pickle(cache_file)
    return df


def clean_street(street):
    street = street.fillna("UNKNOWN").astype(str).str.upper().str.strip()
    street = street.str.replace(r"\s+", " ", regex=True)
    street = street.str.replace("INTERSTATE ", "I-", regex=False)
    street = street.str.replace(r"\s(N|S|E|W|NB|SB|EB|WB|NORTH|SOUTH|EAST|WEST)$", "", regex=True)
    return street


def clean(df):
    report = {}
    report["rows in state file"] = len(df)

    df = df.drop_duplicates(subset="ID")
    report["after removing repeated IDs"] = len(df)

    df["Start_Time"] = pd.to_datetime(df["Start_Time"].astype(str).str[:19], errors="coerce")
    df = df.dropna(subset=["Start_Time", "Start_Lat", "Start_Lng", "Severity"])
    report["after removing rows with no time or place"] = len(df)

    df["Year"] = df["Start_Time"].dt.year
    df = df[(df["Year"] >= config.FIRST_YEAR) & (df["Year"] <= config.LAST_YEAR)].copy()
    report["after keeping 2016 to 2023"] = len(df)

    df["Lat_Round"] = df["Start_Lat"].round(4)
    df["Lng_Round"] = df["Start_Lng"].round(4)
    df = df.drop_duplicates(subset=["Start_Time", "Lat_Round", "Lng_Round"]).copy()
    report["after removing same time and same place (double reports)"] = len(df)

    df["Hour"] = df["Start_Time"].dt.hour
    df["Street"] = clean_street(df["Street"])
    df["City"] = df["City"].fillna("UNKNOWN")
    df["County"] = df["County"].fillna("UNKNOWN")
    df["Source"] = df["Source"].fillna("UNKNOWN")
    df["Weather_Condition"] = df["Weather_Condition"].fillna("Unknown")

    for col in config.FLAGS:
        df[col] = df[col].astype(str).str.upper().eq("TRUE").astype(int)

    df["Severity"] = df["Severity"].astype(int)
    df["Weight"] = df["Severity"].map(config.SEVERITY_WEIGHTS).fillna(1)
    df["Night"] = (df["Sunrise_Sunset"] == "Night").astype(int)

    df = df.reset_index(drop=True)
    return df, report


def mark_stacked(df):
    lat = df["Start_Lat"].round(config.STACK_DECIMALS).astype(str)
    lng = df["Start_Lng"].round(config.STACK_DECIMALS).astype(str)
    point = lat + "_" + lng
    df["Point_Count"] = point.map(point.value_counts())
    df["Stacked"] = (df["Point_Count"] >= config.STACK_LIMIT).astype(int)
    table = pd.crosstab(df["Year"], [df["Source"], df["Stacked"]])
    new_names = []
    for column in table.columns:
        source = column[0]
        stacked = column[1]
        if stacked == 1:
            new_names.append(source + "_stacked")
        else:
            new_names.append(source + "_normal")
    table.columns = new_names
    share = 100 * df.groupby("Year")["Stacked"].mean()
    table["stacked_share_%"] = share.round(1)
    return df, table


def coverage_table(df):
    table = pd.crosstab(df["Year"], df["Source"])
    table["Total"] = table.sum(axis=1)
    return table
