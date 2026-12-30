"""Write outputs/reports/more_data_results.md and its chart from the result files. No number is typed by hand."""
import json

import matplotlib

from earthmine import config

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, SOFT, GRID, BLUE = "#191919", "#666666", "#e4e4e4", "#257de0"
SETS = {"all": "All gold systems", "undeveloped": "Undeveloped deposits, no mine within 1 km"}


def load(stage):
    p = config.REPORTS / f"results_more_data_{stage}.json"
    return json.loads(p.read_text()) if p.exists() else None


def pts(c):
    return f"{100 * c['gain']:+.1f} ({100 * c['ci'][0]:+.1f} to {100 * c['ci'][1]:+.1f})"


def table(scores, ref):
    a, u = scores["all"], scores["undeveloped"]
    na, nu = (next(iter(s.values()))["n_systems"] for s in (a, u))
    out = [f"| Step | All systems ({na}) | Change | Undeveloped deposits ({nu}) | Change |", "|---|---|---|---|---|"]
    for n in a:
        same = n == ref
        out.append(f"| {n} | {100 * a[n]['capture_10']:.1f}% | {'-' if same else pts(a[n]['change'])} | "
                   f"{100 * u[n]['capture_10']:.1f}% | {'-' if same else pts(u[n]['change'])} |")
    return out + [""]


def chart(scores, dest):
    names = [n for n in scores["all"] if n != "0 core"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 0.42 * len(names) + 1.7), sharey=True, dpi=200)
    y = range(len(names))[::-1]
    for ax, (k, title) in zip(axes, SETS.items(), strict=True):
        c = [scores[k][n]["change"] for n in names]
        ax.axvline(0, color=SOFT, lw=1.5, ls=(0, (4, 2.7)), zorder=1)
        ax.hlines(y, [100 * v["ci"][0] for v in c], [100 * v["ci"][1] for v in c], color=BLUE, lw=2, zorder=2)
        ax.scatter([100 * v["gain"] for v in c], y, s=70, color=BLUE, edgecolor="white", lw=1.5, zorder=3)
        ax.set_title(f"{title} (n = {next(iter(scores[k].values()))['n_systems']})", loc="left", fontsize=10, color=INK)
        ax.set_xlabel("Change in share captured, points (95% interval)", fontsize=9, color=SOFT)
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=SOFT, length=0, labelsize=9)
        ax.spines[:].set_visible(False)
    axes[0].set_yticks(list(y), names, color=INK)
    fig.suptitle("Change from the core model when data is added, top 10% of land. Dashed line = no change.",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(dest)


def main():
    o, w, k = load("original"), load("wide"), load("locked")
    md = ["# Does more data help? Results", "",
          "The plan, steps and selection rule were fixed first: see `docs/methods.md`. Percentages are the "
          "share "
          "of unseen gold systems captured in the top 10% of land. Changes are in points against the core model, with "
          "95% intervals. An interval that includes zero means no reliable effect.", ""]
    if w:
        md += ["## Test B: all four training districts", "", *table(w["scores"], "0 core"),
               "![Change by step](../maps/more_data_steps.png)", "",
               f"Final recipe by the fixed rule: **{w['chosen']}**.", ""]
        chart(w["scores"], config.MAPS / "more_data_steps.png")
    if k:
        md += ["## Test C: Agnew-Wiluna, locked and used once", "",
               *table(k["scores"], "core, trained on Eastern Goldfields only")]
    if o:
        md += ["## Test A: original Eastern Goldfields folds", "", *table(o["scores"], "0 core")]
    for stage, title, ref in (
            ("granite", "Exploratory: granite types, all four training districts", "0 core"),
            ("ideas", "Exploratory: ideas for lifting the ceiling, original folds", "2 + extra geophysics")):
        x = load(stage)
        if x:
            md += [f"## {title}", "", "Added after earlier results had been seen, so treat any gain as a lead to "
                   f"confirm. Changes are against \"{ref}\".", "", *table(x["scores"], ref)]
    notes = config.ROOT / "configs" / "more_data_notes.md"
    if notes.exists():
        md += [notes.read_text()]
    (config.REPORTS / "more_data_results.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
