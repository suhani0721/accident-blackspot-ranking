import numpy as np
import pandas as pd
import patsy
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src import config

CATEGORY_FEATURES = ["site_type", "road_class"]
NUMBER_FEATURES = ["signal", "stop", "crossing", "junction", "area_density"]


def is_full_rank(sites, parts):
    if len(parts) == 0:
        return True
    formula = "before_count ~ " + " + ".join(parts)
    y, table = patsy.dmatrices(formula, sites)
    columns = table.shape[1]
    rank = np.linalg.matrix_rank(table)
    return rank == columns


def make_formula(sites):
    parts = []
    for col in CATEGORY_FEATURES:
        if sites[col].nunique() > 1:
            parts.append("C(" + col + ")")
    for col in NUMBER_FEATURES:
        if sites[col].nunique() > 1:
            if is_full_rank(sites, parts + [col]):
                parts.append(col)
            else:
                print("  dropping feature", col, "because it repeats other features")
    if len(parts) == 0:
        parts.append("1")
    return "before_count ~ " + " + ".join(parts)


def fit_poisson(sites, formula):
    model = smf.glm(formula, data=sites, family=sm.families.Poisson())
    return model.fit()


def fit_negative_binomial(sites, formula):
    model = smf.negativebinomial(formula, data=sites)
    return model.fit(disp=0, maxiter=500)


def compare_models(sites, poisson, nb):
    alpha = nb.params["alpha"]
    poisson_guess = poisson.predict(sites)
    nb_guess = nb.predict(sites)

    spread = poisson.pearson_chi2 / poisson.df_resid
    test_value = 2 * (nb.llf - poisson.llf)
    p_value = 0.5 * stats.chi2.sf(test_value, 1)
    if p_value < 0.001:
        p_text = "< 0.001"
    else:
        p_text = str(round(p_value, 4))

    zeros_seen = int((sites["before_count"] == 0).sum())
    zeros_poisson = float(np.exp(-poisson_guess).sum())
    zeros_nb = float(((1 + alpha * nb_guess) ** (-1 / alpha)).sum())

    rows = []
    rows.append(["Pearson chi2 / degrees of freedom (Poisson)", round(spread, 2), "near 1 means Poisson is fine; much bigger means overdispersion"])
    rows.append(["NB dispersion alpha", round(alpha, 3), "0 would mean Poisson"])
    rows.append(["AIC Poisson", round(poisson.aic, 1), "smaller is better"])
    rows.append(["AIC Negative binomial", round(nb.aic, 1), "smaller is better"])
    rows.append(["Likelihood ratio (NB vs Poisson)", round(test_value, 1), "test of alpha = 0"])
    rows.append(["p-value of likelihood ratio", p_text, "small means NB is needed"])
    rows.append(["Sites with 0 accidents: seen", zeros_seen, ""])
    rows.append(["Sites with 0 accidents: Poisson expects", round(zeros_poisson, 1), ""])
    rows.append(["Sites with 0 accidents: NB expects", round(zeros_nb, 1), ""])
    table = pd.DataFrame(rows, columns=["check", "value", "meaning"])

    use_nb = False
    if spread > 1.2 and p_value < 0.05:
        use_nb = True
    return table, alpha, use_nb


def mean_variance_plot(sites, alpha, out_file, site_type):
    data = sites[["predicted", "before_count"]].copy()
    order = data["predicted"].rank(method="first")
    data["group"] = pd.qcut(order, 20, labels=False)
    groups = pd.DataFrame()
    groups["mean_pred"] = data.groupby("group")["predicted"].mean()
    groups["mean_seen"] = data.groupby("group")["before_count"].mean()
    groups["var_seen"] = data.groupby("group")["before_count"].var()

    x = np.linspace(groups["mean_pred"].min(), groups["mean_pred"].max(), 100)
    plt.figure(figsize=(7, 5))
    plt.scatter(groups["mean_seen"], groups["var_seen"], color="black", label="sites grouped by prediction")
    plt.plot(x, x, color="blue", label="Poisson: variance = mean")
    plt.plot(x, x + alpha * x * x, color="red", label="Negative binomial: variance = mean + alpha x mean^2")
    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("Mean accidents per site, 2016-2019")
    plt.ylabel("Variance of accidents per site")
    plt.title("Is Poisson enough? " + site_type + " sites\n(points far above the blue line = overdispersion)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    plt.close()


def run(sites, out_dir, save=True):
    sites["predicted"] = 0.0
    sites["predicted_poisson"] = 0.0
    alphas = {}
    tables = []
    use_nb_all = True
    text = ""

    for site_type in ["intersection", "stretch"]:
        all_of_type = sites[sites["site_type"] == site_type].copy()
        good_sites = all_of_type[all_of_type["flag_sudden_drop"] == 0].copy()
        if len(good_sites) < 30:
            continue
        formula = make_formula(good_sites)
        if save:
            print("  " + site_type + " model:", formula)
        poisson = fit_poisson(good_sites, formula)
        nb = fit_negative_binomial(good_sites, formula)

        sites.loc[all_of_type.index, "predicted"] = nb.predict(all_of_type)
        sites.loc[all_of_type.index, "predicted_poisson"] = poisson.predict(all_of_type)
        good_sites["predicted"] = nb.predict(good_sites)

        table, alpha, use_nb = compare_models(good_sites, poisson, nb)
        table.insert(0, "site_type", site_type)
        tables.append(table)
        alphas[site_type] = alpha
        if use_nb == False:
            use_nb_all = False

        if save:
            plot_file = out_dir + "/model_mean_variance_" + site_type + ".png"
            mean_variance_plot(good_sites, alpha, plot_file, site_type)
        line = "=" * 30
        text = text + line + " " + site_type.upper() + " SITES " + line + "\n"
        text = text + "POISSON MODEL\n" + str(poisson.summary()) + "\n\n"
        text = text + "NEGATIVE BINOMIAL MODEL\n" + str(nb.summary()) + "\n\n"

    sites["alpha"] = sites["site_type"].map(alphas)
    sites["predicted_per_year"] = sites["predicted"] / len(config.BEFORE_YEARS)

    table = pd.concat(tables, ignore_index=True)
    if save:
        table.to_csv(out_dir + "/model_check.csv", index=False)
        with open(out_dir + "/model_summary.txt", "w") as f:
            f.write(text)
    return sites, alphas, use_nb_all, table
