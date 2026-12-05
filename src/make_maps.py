import folium
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src import config


def sites_map_png(sites, state, out_file):
    plt.figure(figsize=(9, 9))
    stretch = sites[sites["site_type"] == "stretch"]
    inter = sites[sites["site_type"] == "intersection"]
    plt.scatter(stretch["lng"], stretch["lat"], s=1, color="tab:blue", alpha=0.3, label="road stretch (" + str(len(stretch)) + ")")
    plt.scatter(inter["lng"], inter["lat"], s=1, color="tab:orange", alpha=0.3, label="intersection (" + str(len(inter)) + ")")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.title("All accident sites in " + state + " (2016-2023)")
    plt.legend(markerscale=10)
    plt.gca().set_aspect(1.2)
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    plt.close()


def top_map_png(sites, state, out_file):
    eb = sites[sites["rank_eb"] <= config.TOP_N]
    raw = sites[sites["rank_raw"] <= config.TOP_N]
    plt.figure(figsize=(9, 9))
    plt.scatter(sites["lng"], sites["lat"], s=1, color="lightgrey")
    plt.scatter(raw["lng"], raw["lat"], s=60, facecolors="none", edgecolors="black", label="top " + str(config.TOP_N) + " by raw count")
    plt.scatter(eb["lng"], eb["lat"], s=25, color="red", label="top " + str(config.TOP_N) + " by Empirical Bayes")
    for site_id, row in eb.iterrows():
        if row["rank_eb"] <= 10:
            plt.annotate(str(int(row["rank_eb"])), (row["lng"], row["lat"]), fontsize=9, color="darkred")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.title("Top " + str(config.TOP_N) + " blackspots in " + state)
    plt.legend()
    plt.gca().set_aspect(1.2)
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    plt.close()


def popup_text(row):
    text = "<b>EB rank " + str(int(row["rank_eb"])) + "</b> (raw rank " + str(int(row["rank_raw"])) + ")<br>"
    text = text + str(row["street"]) + ", " + str(row["city"]) + "<br>"
    text = text + "Type: " + row["site_type"] + ", " + row["road_class"] + "<br>"
    text = text + "Accidents 2016-2019: " + str(int(row["before_count"])) + "<br>"
    text = text + "Expected for similar sites: " + str(round(row["predicted"], 1)) + "<br>"
    text = text + "EB estimate: " + str(round(row["eb_expected"], 1)) + "<br>"
    text = text + "Weighted excess (2019 terms): " + str(round(row["weighted_excess_last_year"], 1)) + "<br>"
    text = text + "Accidents 2019: " + str(int(row["count_2019"])) + "<br>"
    text = text + "Accidents 2020-2021: " + str(int(row["after_count"]))
    return text


def top_map_html(sites, out_file):
    eb = sites[sites["rank_eb"] <= config.TOP_N]
    raw = sites[sites["rank_raw"] <= config.TOP_N]
    center = [eb["lat"].mean(), eb["lng"].mean()]
    m = folium.Map(location=center, zoom_start=7, tiles="OpenStreetMap")

    eb_layer = folium.FeatureGroup(name="Top " + str(config.TOP_N) + " Empirical Bayes")
    for site_id, row in eb.iterrows():
        folium.CircleMarker(
            location=[row["lat"], row["lng"]],
            radius=6,
            color="red",
            fill=True,
            fill_opacity=0.8,
            popup=folium.Popup(popup_text(row), max_width=300),
            tooltip="EB rank " + str(int(row["rank_eb"])),
        ).add_to(eb_layer)

    raw_layer = folium.FeatureGroup(name="Top " + str(config.TOP_N) + " raw count", show=False)
    for site_id, row in raw.iterrows():
        folium.CircleMarker(
            location=[row["lat"], row["lng"]],
            radius=9,
            color="black",
            fill=False,
            popup=folium.Popup(popup_text(row), max_width=300),
            tooltip="Raw rank " + str(int(row["rank_raw"])),
        ).add_to(raw_layer)

    eb_layer.add_to(m)
    raw_layer.add_to(m)
    folium.LayerControl().add_to(m)
    m.save(out_file)


def run(sites, state, out_dir):
    sites_map_png(sites, state, out_dir + "/map_all_sites.png")
    top_map_png(sites, state, out_dir + "/map_top50.png")
    top_map_html(sites, out_dir + "/map_top50.html")
