"""Build Forecasting_Capex_Capstone_Final_Package.pdf from the repository's documents.

    python package/build.py

Needs pandoc, Node with Playwright and Chromium, and matplotlib (not in requirements.txt:
the package PDF is not part of the system). Reads only committed files; no network.
Writes the PDF and the Blackboard submission text to build/package/ (gitignored). Build it from the tagged commit so the cover names it.
"""
import re
import subprocess
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib
matplotlib.use("svg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "package"
OUT = ROOT / "build" / "package"
PDF = OUT / "Forecasting_Capex_Capstone_Final_Package.pdf"

# Chapter title, source file. Each file keeps its own text; its first heading is replaced.
CHAPTERS = [
    ("1. Decision framing", "docs/framing.md"),
    ("2. Data, setup and the scorer (README)", "README.md"),
    ("3. Evaluation contract and experiment plan", "docs/experiment_plan.md"),
    ("4. Experiments", "reports/experiments.md"),
    ("5. H1, H2 and the negative control", "reports/h1_h2.md"),
    ("6. Failure analysis", "docs/failure_analysis.md"),
    ("7. System card", "docs/system_card.md"),
    ("8. Contribution statement", "CONTRIBUTIONS.md"),
    ("9. AI use log (AI_USE.md)", "AI_USE.md"),
    ("Appendix A. Bust label", "reports/bust_label.md"),
    ("Appendix B. Boom dating", "reports/boom_dating.md"),
    ("Appendix C. Failure analysis tables", "reports/failure_analysis.md"),
    ("Appendix D. Evaluation review", "reports/evaluation_review.md"),
]

def r3(v: float) -> str:
    """Round half up to 3 places, as the reports print (0.6485 is 0.649)."""
    return str(Decimal(str(v)).quantize(Decimal("0.001"), ROUND_HALF_UP))


BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e5e5e5"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def axes(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=0, labelsize=9)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def fig_models(path: Path) -> None:
    ex = pd.read_csv(ROOT / "data" / "experiments.csv")
    ci = ex.auc_ci90.str.split("-", expand=True).astype(float)
    labels = ex.model + "  " + ex.description.str.replace(", higher is riskier, no fitting", "")
    y = range(len(ex))[::-1]
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    ax.hlines(list(y), ci[0], ci[1], color=BLUE, linewidth=2)
    ax.plot(ex.pooled_auc, list(y), "o", color=BLUE, markersize=7, markeredgecolor="white", markeredgewidth=1.5)
    for yi, v, hi in zip(y, ex.pooled_auc, ci[1]):
        ax.annotate(r3(v), (hi, yi), xytext=(6, -3), textcoords="offset points", fontsize=8, color=INK)
    ax.axvline(0.70, color=INK, linewidth=1, linestyle=(0, (3, 2)))
    ax.text(0.703, -0.75, "acceptance bar 0.70", fontsize=8, color=INK)
    ax.axvline(0.5, color=MUTED, linewidth=1)
    ax.set_yticks(list(y), labels, fontsize=8.5, color=INK)
    ax.set_xlim(0.3, 0.9)
    ax.set_ylim(-0.9, len(ex) - 0.5)
    ax.set_xlabel("Pooled held-out AUC", fontsize=9, color=MUTED)
    axes(ax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fig_h1(path: Path) -> None:
    h = pd.read_csv(ROOT / "data" / "h1_h2.csv")
    h = h[["layer", "era_auc", "perm_p"]]
    names = {"energy": "Energy vs merchant power", "chips": "Chips vs semiconductor fabs",
             "infrastructure": "Data centers vs telecom fiber",
             "applications (negative control)": "Applications vs past builders"}
    y = range(len(h))[::-1]
    fig, ax = plt.subplots(figsize=(6.6, 2.1))
    ax.hlines(list(y), 0.5, h.era_auc, color=BLUE, linewidth=2)
    ax.plot(h.era_auc, list(y), "o", color=BLUE, markersize=7, markeredgecolor="white", markeredgewidth=1.5)
    for yi, v, p in zip(y, h.era_auc, h.perm_p):
        ax.annotate(f"{r3(v)} (p {r3(p)})", (v, yi), xytext=(8, -3), textcoords="offset points", fontsize=8, color=INK)
    ax.axvline(0.5, color=INK, linewidth=1)
    ax.set_yticks(list(y), [names.get(l, l) for l in h.layer], fontsize=8.5, color=INK)
    ax.set_xlim(0.45, 1.1)
    ax.set_ylim(-0.6, len(h) - 0.4)
    ax.set_xlabel("Era-classifier AUC (0.5 = indistinguishable)", fontsize=9, color=MUTED)
    axes(ax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def chapter(i: int, title: str, src: str) -> str:
    text = (ROOT / src).read_text()
    text = re.sub(r"\A# .*\n", "", text)  # the chapter title replaces the file's own
    return f'<h1 id="ch{i}">{title}</h1>\n\n<div class="ch{i}">\n\n*Source: `{src}`*\n\n{text}\n\n</div>\n'


def contents() -> str:
    rows = "\n".join(f"- [{t}](#ch{i})" for i, (t, _) in enumerate(CHAPTERS))
    return f'<h1 id="contents">Contents</h1>\n\n{rows}\n'



def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig_models(OUT / "fig_models.svg")
    fig_h1(OUT / "fig_h1.svg")
    commit = git("rev-parse", "HEAD")
    tag = git("describe", "--tags", "--exact-match")
    url = re.sub(r"^.*github\.com[:/]|\.git$", "", git("remote", "get-url", "origin"))
    url = "https://github.com/" + re.sub(r"^.*?/git/", "", url)
    dirty = " (working tree has uncommitted changes)" if git("status", "--porcelain", "--untracked-files=no") else ""
    over = (HERE / "overview.md").read_text()
    over = (over.replace("{{repo_url}}", url).replace("{{commit}}", commit[:12])
            .replace("{{tag}}", (f"(tag `{tag}`)" if tag else "(no tag)") + dirty)
            .replace("{{date}}", date.today().isoformat()))
    md = over + "\n" + contents() + "\n" + "\n".join(chapter(i, t, s) for i, (t, s) in enumerate(CHAPTERS))
    (OUT / "package.md").write_text(md)
    subprocess.run(["pandoc", "package.md", "-o", "package.html", "--standalone", "--embed-resources",
                    "--css", str(HERE / "style.css"),
                    "--metadata", "title=Final System and Evidence Package",
                    "--from", "gfm", "--no-highlight"],
                   cwd=OUT, check=True)
    subprocess.run(["node", str(HERE / "render.js"), str(OUT / "package.html"), str(PDF)], check=True)
    sub = ((HERE / "submission_text.md").read_text().replace("{{commit}}", commit[:12])
           .replace("{{tagname}}", tag or "(no tag)"))
    (OUT / "submission_text.txt").write_text(sub)
    print(PDF)


if __name__ == "__main__":
    main()
