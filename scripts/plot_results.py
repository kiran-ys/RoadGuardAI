"""Turn the CSVs from evaluate.py / robustness.py into report-ready charts and Markdown tables.

Usage: python scripts/plot_results.py   (reads results/*.csv, writes results/*.png and results/tables.md)
"""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

R = Path("results"); R.mkdir(exist_ok=True)
md = []
BLUE, AMBER = "#4FA3D9", "#F2B233"

if (R / "model_comparison.csv").exists():
    df = pd.read_csv(R / "model_comparison.csv")
    md += ["## Model comparison", df.to_markdown(index=False), ""]
    metrics = ["precision", "recall", "f1", "mAP50", "mAP50_95"]
    ax = df.set_index("model")[metrics].T.plot.bar(figsize=(9, 4), color=[BLUE, AMBER, "#8C6BB1", "#5BB381"][:len(df)])
    ax.set_ylabel("Score"); ax.set_ylim(0, 1); ax.set_title("Detection accuracy by model"); plt.xticks(rotation=0)
    plt.tight_layout(); plt.savefig(R / "model_comparison.png", dpi=150); plt.close()
    ax = df.plot.bar(x="model", y="fps", legend=False, color=BLUE, figsize=(5, 4))
    ax.set_ylabel("Frames per second"); ax.set_title("Inference speed"); plt.xticks(rotation=0)
    plt.tight_layout(); plt.savefig(R / "model_speed.png", dpi=150); plt.close()

if (R / "robustness.csv").exists():
    df = pd.read_csv(R / "robustness.csv")
    base = df.loc[df.condition == "original", "mAP50"].iloc[0]
    df["drop_vs_original"] = (df["mAP50"] - base).round(4)
    md += ["## Robustness (mAP50 under different conditions)", df.to_markdown(index=False), ""]
    ax = df.plot.bar(x="condition", y="mAP50", legend=False, color=[AMBER if c == "original" else BLUE for c in df.condition], figsize=(7, 4))
    ax.set_ylabel("mAP50"); ax.set_title("Performance under lighting and shadow changes"); plt.xticks(rotation=0)
    plt.tight_layout(); plt.savefig(R / "robustness.png", dpi=150); plt.close()

if (R / "local_domain.csv").exists():
    df = pd.read_csv(R / "local_domain.csv")
    md += ["## Local-domain study (Indian roads)", df.to_markdown(index=False), ""]

(R / "tables.md").write_text("\n".join(md) or "No result CSVs found yet.\n")
print("Charts and tables written to", R)
