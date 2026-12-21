"""Exploratory segment scan. Reads outcomes for Half A only (see analysis_plan.md)."""
from nudge import config as c, data, stats

SEGMENTS = ["affinity", "customer_type", "recency_band", "history_band", "channel"]

if __name__ == "__main__":
    df = data.load()
    a = df[df.half == "A"]
    out = stats.segment_effects(a, SEGMENTS)
    out.to_csv(c.REPORTS / "half_a_exploration.csv", index=False)
    print(a.groupby("arm").size().to_dict(), "| affinity:", a.affinity.value_counts().to_dict())
    print(out[["segment", "level", "metric", "arm", "n_treat", "mean_control", "diff", "lo", "hi"]]
          .round(4).to_string(index=False))
