"""Write outputs/reports/validation_report.md from the result files. No number is typed by hand."""
import csv
import json

from earthmine import config

R = config.REPORTS


def load(n):
    return json.loads((R / f"results_{n}.json").read_text())


def pct(v):
    return f"{100 * v:.1f}%"


def table(rows):
    out = ["| Approach | Top 1% | Top 5% | Top 10% | 95% interval, top 10% | ROC-AUC | PR-AUC |", "|---|---|---|---|---|---|---|"]
    for n, m in rows.items():
        ci = m.get("capture_10_ci")
        ci = f"{pct(ci[0])} to {pct(ci[1])}" if ci else "-"
        out.append(f"| {n.replace('|core', '').replace('_', ' ')} | {pct(m['capture_1'])} | {pct(m['capture_5'])} | "
                   f"{pct(m['capture_10'])} | {ci} | {m['roc_auc']:.3f} | {m['pr_auc']:.3f} |")
    return out + [""]


def rng(v):
    return f"{100 * v['gain']:+.1f} ({100 * v['ci'][0]:+.1f} to {100 * v['ci'][1]:+.1f})"


def gain(g):
    out = ["| Land searched | Gain in systems captured | 95% interval |", "|---|---|---|"]
    for k, v in g.items():
        out.append(f"| {k.replace('_', ' ').replace('pct', '%')} | {100 * v['gain']:+.1f} points | "
                   f"{100 * v['ci'][0]:+.1f} to {100 * v['ci'][1]:+.1f} |")
    return out + [""]


def main():
    t, c, f, s = load("tune"), load("checks"), load("final"), load("cellsize")
    leak = load("surface_leak")
    v = config.load("pilot.yaml")["validation"]
    ml, rule = f"{c['chosen_model']}|core", c["best_simple_rule"]
    k = ml.replace("|core", "").replace("_", " ")
    g10, h10 = c["gain_over_best_simple_rule"]["top_10pct"], f["gain_over_best_simple_rule"]["top_10pct"]
    sig = "is not statistically distinguishable from zero" if h10["ci"][0] <= 0 else "is statistically significant"
    md = ["# Validation report", "",
          "Percentages are the share of withheld gold systems that fall in the highest-ranked part of the land. "
          "Every system counts equally. Random selection of 10% of the land captures about 10%.", "",
          "## Result", "",
          f"- On the locked Laverton district, {k} captured {pct(f['test'][ml]['capture_10'])} of known systems in the "
          f"top 10% of land. The hand-written geological score captured {pct(f['test'][rule]['capture_10'])}.",
          f"- The model's gain over that rule there, {100 * h10['gain']:+.1f} points, {sig}.",
          f"- In cross-validation the gain was {100 * g10['gain']:+.1f} points "
          f"({100 * g10['ci'][0]:+.1f} to {100 * g10['ci'][1]:+.1f}). The model was chosen on those same folds, so this "
          "is slightly optimistic.",
          "- On undeveloped deposits far from any mine, the machine-learning model did not beat the simple rule. "
          "See the next section.", "",
          "## Does it find gold, or find mines?", "",
          "Most labels are mined sites, so a model can score well by recognising mining districts or pits. "
          "Undeveloped deposits are the closest available stand-in for a new discovery.", "",
          "| Withheld systems | Count | Geological score | " + k + " | " + k + " + surface layers |",
          "|---|---|---|---|---|",
          *[f"| {n} | {v['systems']} | {pct(v['capture_10']['A_geological_score'])} | {pct(v['capture_10'][ml])} | "
            f"{pct(v['capture_10']['with_surface_layers'])} |" for n, v in leak.items()], "",
          "| Withheld systems | Gain from surface layers | Gain of model over rule |", "|---|---|---|",
          *[f"| {n} | {rng(v['surface_gain'])} | {rng(v['model_gain_over_rule'])} |" for n, v in leak.items()], "",
          "Top 10% of land, development area, points with 95% intervals. Surface layers help only on mined sites, so "
          "they detect disturbance and stay out of the model. This comparison was added after the main results were "
          "seen, and the undeveloped groups are small. Treat it as a strong warning, not a precise measurement.", "",
          "## Method", "",
          f"- {t['dev_cells']:,} development cells of {t['cell_m']} m holding {t['dev_systems']} gold systems. "
          f"{t['test_cells']:,} cells and {t['test_systems']} systems in the locked district.",
          f"- {v['folds']} folds of {v['block_m'] // 1000} km blocks. Training cells within {v['buffer_m'] // 1000} km of a "
          "test cell are removed. A system is never split.",
          "- Unlabelled land is not treated as barren. Each model bag samples it afresh.",
          "- Core features only: geology, structure, magnetics, gravity. No drilling, geochemistry, tenements, "
          "distance to mines or surface imagery.",
          "- Intervals come from resampling whole blocks.", "",
          "## Cross-validation, development area", "", *table(c["cv"]),
          "`exploration density` ranks land by past drilling. It is a reference, not a rival: holes are drilled around "
          "deposits because they were found, so it cannot be used to find new ones.", "",
          f"Gain of {k} over the best simple rule ({rule.replace('_', ' ')}):", "",
          *gain(c["gain_over_best_simple_rule"]),
          "## Locked test: Laverton, used once", "", *table(f["test"]), *gain(f["gain_over_best_simple_rule"]),
          "## Inside greenstone only", "",
          "Separating greenstone from granite is easy. This is the harder and more useful question. Percentages here "
          "are of greenstone land.", "", "Development area:", "", *table(c["inside_greenstone_only"]),
          "Laverton:", "", *table(f["inside_greenstone_only"]),
          "## What each data type adds (development area)", "", *table({ml: c["cv"][ml], **c["feature_sets"]}),
          "Surface layers and geochemistry can reflect mining or sampling that followed discovery. Any gain from them "
          "is not evidence that they find new deposits.", "",
          "## Sanity checks", "",
          f"- Shuffled labels: ROC-AUC {c['shuffled_labels']['roc_auc']:.3f}, top 10% capture "
          f"{pct(c['shuffled_labels']['capture_10'])}. Both should be near chance.",
          f"- Ordinary random split, for comparison only: top 10% capture "
          f"{pct(c['random_split_for_comparison_only']['capture_10'])}, against {pct(c['cv'][ml]['capture_10'])} with "
          "spatial validation. The difference is leakage between neighbours.",
          "- Stricter labels (deposits, open pits, declines and shafts only):", "", *table(c["strict_labels"]),
          "## Capture in the top 10% by fold", "", "| Fold | " + k + " | " + rule.replace("_", " ") + " |", "|---|---|---|"]
    for i, r in c["by_fold"].items():
        md.append(f"| {i} | {pct(r[ml]['capture_10'])} | {pct(r[rule]['capture_10'])} |")
    md += ["", "## Cell size", "", "| Cell | " + k + ", top 10% | Geological score, top 10% |", "|---|---|---|"]
    for cell, r in s.items():
        md.append(f"| {cell} m | {pct(r['model']['capture_10'])} | {pct(r['A_geological_score']['capture_10'])} |")
    imp = list(csv.DictReader((R / "shap_importance.csv").open()))[:12]
    md += ["", "## Features the model leans on", "", "These are associations, not causes.", "",
           "| Feature | Group | Mean absolute SHAP | Direction |", "|---|---|---|---|"]
    md += [f"| {r['feature']} | {r['group']} | {float(r['mean_abs_shap']):.4f} | "
           f"{'higher raises score' if float(r['direction']) > 0 else 'lower raises score'} |" for r in imp]
    md += ["", "## Not done", "",
           "- Discovery-date backtest: the public MINEDEX extract has no discovery dates.",
           "- Weighting by deposit size: the extract has no resource figures, so a small working counts like a major mine.",
           "- Check of geological assumptions by an economic geologist.", ""]
    (config.REPORTS / "validation_report.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
