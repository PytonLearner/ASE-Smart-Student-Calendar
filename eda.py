"""
PERSOANA 2 - analiza exploratorie (F3).

- statistici descriptive;
- distribuția evenimentelor pe categorii;
- corelațiile dintre caracteristicile săptămânale (KM);
- distribuția evenimentelor în timp;
- variabilitatea încărcării săptămânale.

Cele două grafice comentate ale persoanei 2:
    p2_grafic1_distributie_lunara.png      - testele, examenele și proiectele pe luni
    p2_grafic2_evenimente_student_saptamana.png - evenimente pe student și săptămână
Restul figurilor sunt suplimentare.

Concluziile sunt rezultate ale simulării, nu concluzii validate despre studenții reali.
"""
import sys
from pathlib import Path

import matplotlib
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402
from config.calendar_utils import MONTHS_RO, read_csv, write_csv  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = settings.RESULTS_DIR / "eda"
FIG = settings.FIGURES_DIR
TASKS = ["n_exams", "n_tests", "n_projects", "n_admin", "n_extracurricular", "n_personal"]


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    events = read_csv(settings.PROCESSED_DIR / "all_events.csv")
    events["date"] = pd.to_datetime(events["date"])
    weekly = read_csv(settings.PROCESSED_DIR / "clustering_dataset.csv")
    for col in settings.KM_FEATURES:
        weekly[col] = weekly[col].astype(int)
    weekly["total_tasks"] = weekly[TASKS].sum(axis=1)

    # --- statistici descriptive
    by_category = events.groupby(["category", "source"]).size().unstack(fill_value=0)
    write_csv(by_category.reset_index(), OUT / "events_by_category_source.csv")
    desc = weekly[settings.KM_FEATURES + ["total_tasks"]].describe().T.round(3)
    desc.index.name = "feature"
    write_csv(desc.reset_index(), OUT / "weekly_descriptive_stats.csv")
    corr = weekly[settings.KM_FEATURES].corr().round(3)
    corr.index.name = "feature"
    write_csv(corr.reset_index(), OUT / "weekly_correlations.csv")
    per_student = weekly.groupby("student_id")["total_tasks"].agg(["sum", "mean", "std", "max"]).round(3)
    write_csv(per_student.reset_index(), OUT / "workload_per_student.csv")

    # --- Grafic 1: distribuția lunară a testelor, examenelor și proiectelor
    academic = events[events["category"].isin(["test", "examen", "proiect"])].copy()
    academic["month"] = academic["date"].dt.to_period("M")
    monthly = academic.groupby(["month", "category"]).size().unstack(fill_value=0)
    months = pd.period_range(settings.CALENDAR_START, settings.CALENDAR_END, freq="M")
    monthly = monthly.reindex(months, fill_value=0)[["test", "examen", "proiect"]]
    fig, ax = plt.subplots(figsize=(11, 4.5))
    monthly.plot(kind="bar", ax=ax, width=0.8, color=["#4C78A8", "#E45756", "#54A24B"])
    ax.set_xticklabels([f"{MONTHS_RO[p.month - 1][:3]} {p.year}" for p in monthly.index], rotation=45, ha="right")
    ax.set(title="Distribuția lunară a testelor, examenelor și proiectelor (date sintetice)",
           xlabel="Luna", ylabel="Număr de evenimente")
    ax.legend(["Teste", "Examene", "Proiecte"])
    fig.tight_layout()
    fig.savefig(FIG / "p2_grafic1_distributie_lunara.png", dpi=150)
    plt.close(fig)
    write_csv(monthly.reset_index().astype(str), OUT / "monthly_academic_events.csv")

    # --- Grafic 2: distribuția numărului de evenimente pe student și săptămână
    counts = weekly["total_tasks"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(counts.index.astype(str), counts.values, color="#4C78A8")
    for x, y in zip(counts.index.astype(str), counts.values):
        ax.text(x, y, f"{y / counts.sum():.1%}", ha="center", va="bottom", fontsize=9)
    ax.set(title="Numărul de sarcini pe student și săptămână",
           xlabel="Sarcini într-o săptămână (fără marcajele vacanțelor/sesiunilor)",
           ylabel="Număr de observații student-săptămână")
    fig.tight_layout()
    fig.savefig(FIG / "p2_grafic2_evenimente_student_saptamana.png", dpi=150)
    plt.close(fig)

    # --- Suplimentar: distribuția pe categorii
    cat_counts = events["category"].value_counts().reindex(settings.CATEGORIES, fill_value=0)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh([settings.CATEGORY_LABELS[c] for c in cat_counts.index], cat_counts.values, color="#72B7B2")
    ax.invert_yaxis()
    ax.set(title="Evenimente pe categorii (toată echipa)", xlabel="Număr de evenimente")
    fig.tight_layout()
    fig.savefig(FIG / "extra_categorii.png", dpi=150)
    plt.close(fig)

    # --- Suplimentar: încărcarea medie pe săptămâni (variabilitate în timp)
    trend = weekly.groupby("week_id")["total_tasks"].agg(["mean", "std"]).reset_index()
    trend["week_id"] = pd.to_datetime(trend["week_id"])
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(trend["week_id"], trend["mean"], marker="o", ms=3, label="medie")
    ax.fill_between(trend["week_id"], (trend["mean"] - trend["std"]).clip(lower=0),
                    trend["mean"] + trend["std"], alpha=0.2, label="± o abatere standard")
    ax.set(title="Încărcarea săptămânală medie a unui student", xlabel="Săptămâna", ylabel="Sarcini")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "extra_incarcare_in_timp.png", dpi=150)
    plt.close(fig)

    # --- Suplimentar: matricea de corelație
    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=45, ha="right")
    ax.set_yticks(range(len(corr)), corr.index)
    for i in range(len(corr)):
        for j in range(len(corr)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=7)
    fig.colorbar(im)
    ax.set_title("Corelații între caracteristicile săptămânale")
    fig.tight_layout()
    fig.savefig(FIG / "extra_corelatii.png", dpi=150)
    plt.close(fig)

    busiest = trend.sort_values("mean", ascending=False).head(3)
    print(f"[EDA] {len(events)} evenimente; săptămâni fără sarcini: {(weekly['total_tasks'] == 0).mean():.1%}; "
          f"maxim sarcini/săptămână: {weekly['total_tasks'].max()}")
    print("[EDA] cele mai încărcate săptămâni (medie pe student): "
          + ", ".join(f"{d:%d.%m.%Y} ({m:.2f})" for d, m in zip(busiest["week_id"], busiest["mean"])))
    print(f"[EDA] figuri salvate în {FIG}")


if __name__ == "__main__":
    run()