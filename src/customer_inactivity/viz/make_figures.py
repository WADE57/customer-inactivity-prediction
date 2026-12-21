"""Figures du README, tracées uniquement à partir des CSV de reports/metrics (aucune donnée brute)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

METRICS = Path("reports/metrics")
OUT = Path("reports/figures")

SURFACE, INK, INK2 = "#ffffff", "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, MUTED = "#257de0", "#f47230", "#9c9c9c"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": AXIS, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1, "axes.axisbelow": True,
    "font.size": 10, "legend.frameon": False,
})


def fr(x, nd=3):
    return f"{x:.{nd}f}".replace(".", ",")


COMMA = FuncFormatter(lambda v, _: fr(v, 1))


def _title(fig, title, subtitle, top=0.97):
    fig.text(0.012, top, title, ha="left", va="top", fontsize=13, fontweight="bold", color=INK)
    fig.text(0.012, top - 0.055, subtitle, ha="left", va="top", fontsize=9.5, color=INK2)


def _save(fig, out, name):
    fig.savefig(Path(out) / f"{name}.png", dpi=150, metadata={"Software": None})
    plt.close(fig)


def calibration(metrics, out):
    val = pd.read_csv(metrics / "validation_calibration_v1.csv")
    test = pd.read_csv(metrics / "test_calibration_v1.csv")
    rv = pd.read_csv(metrics / "rehearsal_val_v1.csv").iloc[0]
    rt = pd.read_csv(metrics / "test_v1.csv").iloc[0]
    assert rv.prob_moyenne < rv.p and rt.prob_moyenne > rt.p, "Le titre ne décrit plus les données"
    fig, ax = plt.subplots(figsize=(7, 7))
    fig.subplots_adjust(top=0.84, bottom=0.14, left=0.12, right=0.95)
    lim = 0.9
    ax.plot([0, 0.8], [0, 0.8], color=INK2, lw=1.5, ls=(0, (6, 4)), zorder=1)
    for df, color in ((val, BLUE), (test, ORANGE)):
        ax.plot(df.prevu, df.observe, color=color, lw=2, marker="o", ms=6, mfc=color,
                mec=SURFACE, mew=1.5, zorder=3)
    ax.text(0.80, 0.852, "Validation", color=INK, fontsize=10, fontweight="bold", ha="left", va="center")
    ax.text(0.80, 0.752, "Test", color=INK, fontsize=10, fontweight="bold", ha="left", va="center")
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, lim)
    ax.set_aspect("equal")
    ax.xaxis.set_major_formatter(COMMA)
    ax.yaxis.set_major_formatter(COMMA)
    ax.set_xlabel("Probabilité d'inactivité prévue (moyenne du décile)")
    ax.set_ylabel("Part observée d'inactifs")
    ax.legend(handles=[
        Line2D([], [], color=BLUE, lw=2, marker="o", ms=6, label="Validation, juin 2011"),
        Line2D([], [], color=ORANGE, lw=2, marker="o", ms=6, label="Test, septembre 2011"),
        Line2D([], [], color=INK2, lw=1.5, ls=(0, (6, 4)), label="Calibration parfaite"),
    ], loc="lower right", fontsize=9)
    _title(fig, "Calibration par décile : le biais s'inverse entre validation et test",
           f"Validation : {fr(rv.prob_moyenne)} prévu pour {fr(rv.p)} observé. "
           f"Test : {fr(rt.prob_moyenne)} prévu pour {fr(rt.p)} observé (surestimation).")
    fig.text(0.012, 0.025, "Seul le classement des clients est exploitable, pas les probabilités brutes.",
             fontsize=9, color=INK2)
    _save(fig, out, "calibration")


def coefficients(metrics, out):
    df = pd.read_csv(metrics / "coefficients_v1.csv").iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(8, 5.8))
    fig.subplots_adjust(top=0.82, bottom=0.12, left=0.25, right=0.96)
    for y, r in enumerate(df.itertuples()):
        c = BLUE if r.signe_stable else MUTED
        ax.plot([r.ic95_bas, r.ic95_haut], [y, y], color=c, lw=2, solid_capstyle="round", zorder=2)
        ax.plot(r.coef, y, "o", ms=7, color=c, mec=SURFACE, mew=1.5, zorder=3)
    ax.axvline(0, color=AXIS, lw=1.2, zorder=1)
    ax.set_yticks(range(len(df)))
    ax.set_yticklabels(df.variable)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(-1.4, 1.4)
    ax.xaxis.set_major_formatter(COMMA)
    ax.set_xlabel("Coefficient (par écart-type de log1p de la variable)")
    ax.legend(handles=[
        Line2D([], [], color=BLUE, lw=2, marker="o", ms=7, label="Intervalle à 95 % qui exclut 0"),
        Line2D([], [], color=MUTED, lw=2, marker="o", ms=7, label="Intervalle qui contient 0"),
    ], loc="lower right", fontsize=9)
    _title(fig, "Coefficients de la régression logistique, avec intervalles à 95 %",
           "Bootstrap par client, entraînement seul. Variables fortement corrélées : ne pas lire un coefficient isolément.")
    _save(fig, out, "coefficients")


def pr_auc(metrics, out):
    v = pd.read_csv(metrics / "validation_v1.csv")
    t = pd.read_csv(metrics / "test_v1.csv").iloc[0]
    rv = pd.read_csv(metrics / "rehearsal_val_v1.csv").iloc[0]
    assert bool(t.critere_atteint), "Le titre ne décrit plus les données"
    names = {"constant": "Constant", "reference_recence": "Référence : récence seule",
             "logreg_12": "Régression logistique", "random_forest": "Forêt aléatoire",
             "gradient_boosting": "Gradient boosting"}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.6), sharex=True,
                                 gridspec_kw={"width_ratios": [1.35, 1]})
    fig.subplots_adjust(top=0.78, bottom=0.14, left=0.2, right=0.97, wspace=0.62)
    n = len(v)
    for i, r in enumerate(v.itertuples()):
        y = n - 1 - i
        a1.barh(y, r.pr_auc, height=0.4, color=BLUE if r.modele == "logreg_12" else MUTED, zorder=2)
        a1.text(r.pr_auc + 0.012, y, fr(r.pr_auc), va="center", fontsize=9.5, color=INK)
    a1.set_yticks(range(n))
    a1.set_yticklabels([names[m] for m in v.modele][::-1])
    a1.set_title("Validation (T = 2011-06-10), modèle retenu en bleu", loc="left", fontsize=10.5, color=INK2)
    a1.set_ylim(-0.6, n - 0.4)

    a2.barh(1, t.pr_auc, height=0.4, color=BLUE, zorder=2)
    a2.barh(0, t.pr_auc_reference, height=0.4, color=MUTED, zorder=2)
    a2.errorbar(t.pr_auc, 1, xerr=[[t.pr_auc - t.ic95_bas], [t.ic95_haut - t.pr_auc]], color=INK, lw=1.5, capsize=4, zorder=4)
    a2.text(t.ic95_haut + 0.012, 1, fr(t.pr_auc), va="center", fontsize=9.5, color=INK)
    a2.text(max(t.pr_auc_reference, t.seuil_critere) + 0.02, 0, fr(t.pr_auc_reference), va="center", fontsize=9.5, color=INK)
    a2.axvline(t.seuil_critere, color=INK2, lw=1.5, ls=(0, (6, 4)), zorder=3)
    a2.text(t.seuil_critere - 0.012, 1.62, f"Seuil du critère {fr(t.seuil_critere)}", ha="right", va="center",
            fontsize=9, color=INK2)
    a2.set_yticks([1, 0])
    a2.set_yticklabels(["Régression logistique", "Référence : récence seule"])
    a2.set_ylim(-0.6, 1.9)
    a2.set_title("Test (T = 2011-09-09), évalué une fois", loc="left", fontsize=10.5, color=INK2)
    for ax in (a1, a2):
        ax.set_xlim(0, 1)
        ax.grid(axis="y", visible=False)
        ax.xaxis.set_major_formatter(COMMA)
        ax.set_xlabel("PR-AUC")
    _title(fig, "Le modèle bat la référence et le seuil fixé à l'avance",
           f"PR-AUC : un modèle sans information obtient la part d'inactifs ({fr(rv.p)} en validation, {fr(t.p)} au test). "
           "Trait noir : intervalle à 95 %.", top=0.97)
    _save(fig, out, "pr_auc")


def robustness(metrics, out):
    df = pd.read_csv(metrics / "validation_robustness_v1.csv")
    labels = {"base": "Base (horizon 90 j)", "sans_repetitions": "Sans lignes répétées",
              "avec_lignes_M": "Avec les lignes « Manual »", "horizon_60": "Horizon 60 jours",
              "horizon_90_train_restreint": "Horizon 90 j, train restreint",
              "horizon_180_train_restreint": "Horizon 180 j, train restreint"}
    assert (df.pr_auc_logreg_12 > df.pr_auc_reference_recence).all(), "Le titre ne décrit plus les données"
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    fig.subplots_adjust(top=0.76, bottom=0.14, left=0.3, right=0.96)
    n = len(df)
    for i, r in enumerate(df.itertuples()):
        y = n - 1 - i
        ax.plot([r.pr_auc_reference_recence, r.pr_auc_logreg_12], [y, y], color=AXIS, lw=2, zorder=1)
        ax.plot(r.pr_auc_reference_recence, y, "o", ms=7, color=MUTED, mec=SURFACE, mew=1.5, zorder=3)
        ax.plot(r.pr_auc_logreg_12, y, "o", ms=7, color=BLUE, mec=SURFACE, mew=1.5, zorder=3)
        ax.text(r.pr_auc_logreg_12 + 0.015, y, fr(r.pr_auc_logreg_12), va="center", fontsize=9.5, color=INK)
    ax.set_yticks(range(n))
    ax.set_yticklabels([f"{labels[v]}\n(inactifs : {fr(p, 3)})" for v, p in zip(df.variante, df.part_inactifs_val)][::-1],
                       fontsize=9)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(0.35, 0.9)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(COMMA)
    ax.set_xlabel("PR-AUC sur la validation")
    fig.legend(handles=[
        Line2D([], [], color=BLUE, marker="o", ls="", ms=7, label="Régression logistique (12 variables)"),
        Line2D([], [], color=MUTED, marker="o", ls="", ms=7, label="Référence : récence seule"),
    ], loc="upper left", bbox_to_anchor=(0.005, 0.875), ncol=2, fontsize=9, columnspacing=1.5)
    _title(fig, "Robustesse : le modèle reste au-dessus de la référence dans toutes les variantes",
           "Changements de nettoyage, d'horizon et de taille d'entraînement. La part d'inactifs change avec l'horizon.")
    _save(fig, out, "robustesse")


def main(metrics=METRICS, out=OUT):
    metrics, out = Path(metrics), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for fn in (calibration, coefficients, pr_auc, robustness):
        fn(metrics, out)
    print("Figures écrites dans", out)


if __name__ == "__main__":
    main()
