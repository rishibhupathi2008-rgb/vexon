from typing import TypedDict

import pandas as pd
from langgraph.graph import END, START, StateGraph

from . import literature, stats
from .llm import ask

MAX_REVISIONS = 2


class State(TypedDict, total=False):
    question: str
    path: str
    x: str
    y: str
    synthetic: bool
    plan: dict
    papers: list
    gaps: dict
    profile: dict
    hypotheses: dict
    results: dict
    issues: list
    route: str
    revisions: int
    report: str


def lead(s):
    return {"revisions": 0, "plan": ask("You are the research lead. Outline the study plan.",
            {"question": s["question"]},
            "Search literature, profile data, test one relationship, critique, report.")}


def lit(s):
    # On revision, retry with the variable names as the query.
    query = f"{s['x']} {s['y']}" if s.get("route") == "literature" else s["question"]
    papers = literature.search(query)
    gaps = ask("Summarize these papers and identify research gaps.", {"papers": papers},
               "Not assessed: no language model output. Read the listed sources.") if papers else {
               "text": "No literature was retrieved, so no gaps can be claimed.", "source": "rule"}
    return {"papers": papers, "gaps": gaps}


def data(s):
    return {"profile": stats.profile(pd.read_csv(s["path"]))}


def hypothesis(s):
    x, y = s["x"], s["y"]
    return {"hypotheses": {"null": f"There is no linear association between {x} and {y}.",
                           "alternative": f"There is a linear association between {x} and {y}."}}


def experiment(s):
    robust = s.get("route") == "experiment" or s.get("results", {}).get("robust", False)
    return {"results": stats.analyze(pd.read_csv(s["path"]), s["x"], s["y"], robust)}


def critic(s):
    r, issues, route = s["results"], [], "report"
    if r["n"] < 30:
        issues.append("Small sample (n < 30): estimates are unstable.")
    if r["normality_p"] < 0.05:
        issues.append("Residuals are not normal; compare with Spearman.")
    if r["bp_p"] < 0.05:
        issues.append("Heteroscedasticity detected" + ("; HC3 errors used." if r["robust"] else "."))
        if not r["robust"]:
            route = "experiment"
    if (r["pearson_p"] < 0.05) != (r["spearman_p"] < 0.05):
        issues.append("Pearson and Spearman disagree on significance.")
    if not s["papers"]:
        issues.append("No supporting literature retrieved.")
        if route == "report" and s.get("route") != "literature":
            route = "literature"
    revisions = s["revisions"]
    if route != "report" and revisions < MAX_REVISIONS:
        revisions += 1
    else:
        route = "report"
    return {"issues": issues, "route": route, "revisions": revisions}


def report(s):
    r = s["results"]
    decision = "Reject" if r["slope_p"] < 0.05 else "Fail to reject"
    discussion = ask("Discuss these results cautiously.",
                     {"question": s["question"], "results": r, "issues": s["issues"]},
                     "The statistics describe association in this dataset only.")
    refs = "\n".join(f"- {p['title']} ({p['year']}). https://doi.org/{p['doi']}"
                     for p in s["papers"]) or "None retrieved."
    note = "\n> The dataset is synthetic sample data. Results are not scientific findings.\n" if s["synthetic"] else ""
    table = "\n".join(f"- {k}: {v:.4g}" if isinstance(v, float) else f"- {k}: {v}" for k, v in r.items())
    limits = "\n".join(f"- {i}" for i in s["issues"] + ["Observational data cannot show causation."])
    return {"report": f"""# Research report
{note}
## Question
{s['question']}
## Literature review ({s['gaps']['source']})
{s['gaps']['text']}
## Methodology
Pearson, Spearman and OLS of {s['y']} on {s['x']}; rows with missing values dropped.
## Hypotheses
- H0: {s['hypotheses']['null']}
- H1: {s['hypotheses']['alternative']}
## Results
{table}

**Decision (alpha = 0.05, OLS slope):** {decision} H0.
## Discussion ({discussion['source']})
{discussion['text']}
## Limitations
{limits}
## Conclusion
{decision} H0 for {s['x']} and {s['y']} in this dataset.
## References (retrieved by search; relevance not verified)
{refs}
"""}


def build():
    g = StateGraph(State)
    for name, fn in [("lead", lead), ("literature", lit), ("data", data), ("hypothesis", hypothesis),
                     ("experiment", experiment), ("critic", critic), ("report", report)]:
        g.add_node(name, fn)
    for a, b in [(START, "lead"), ("lead", "literature"), ("literature", "data"), ("data", "hypothesis"),
                 ("hypothesis", "experiment"), ("experiment", "critic"), ("report", END)]:
        g.add_edge(a, b)
    g.add_conditional_edges("critic", lambda s: s["route"], ["report", "experiment", "literature"])
    return g.compile()
