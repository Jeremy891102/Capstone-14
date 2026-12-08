"""#9 Forward vs reversed question order (CC4D; Argon and Qwen3-VL-32B; every k).

Run from the repository root: python results/paper_analyses_20261207/item09_order/analyze.py
1. Reproduce the draft's position numbers (results/cc4d_k32_reg.py, Section 7.7 point estimates); stop on mismatch.
2. Per-question agreement between the forward and reversed run at the same k:
   - answer agreement: Qwen from the raw predictions (VM2 extract), all types; Argon only for the yes/no questions,
     with a true/false ground truth, whose answer follows from correctness, the not_visible flag and the truth (the raw Argon predictions are
     on VM1, which this batch could not read). The derivation is validated on Qwen's raw yes/no answers.
   - correctness agreement (both right or both wrong), both models, all types, with the agreement expected if the two
     runs were independent given each run's accuracy.
3. Position effect: correct ~ log2(position in the call) + question fixed effects. Each question appears once per order
   at each k, so the fixed-effects logit is the conditional logit on discordant forward/reversed pairs:
   P(forward right | exactly one right) = logistic(b * (log2 pos_fwd - log2 pos_rev)). Cluster-robust (recording)
   sandwich SEs and a recording bootstrap (shared CC4D indices). Also the paired linear version (pp per doubling) and a
   variant with an order term.
All questions of the runs are used (performed and not-done steps, recording-level questions).
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import (CC4D_KS, CC4D_NAMES, ROOT, cc4d_boot, cc4d_qwen_raw, cc4d_rows, cc4d_truth, ci, fmt,  # noqa: E402
                    run_item, write_csv)

OUT = Path(__file__).resolve().parent
MODELS = ["argon", "qwen32b"]


# ----------------------------------------------------------------------------- step 1: reproduce Section 7.7
def reproduce_77():
    """Point estimates of results/cc4d_k32_reg.py (linear probability, question FE, performed/normal questions)."""
    expected = {  # results/cc4d_k32_reg_out.txt and results/cc4d_k32_reg_qwen_out.txt, rows "all" / "position only"
        "argon": {"all": (-0.19, -0.41, -0.29), "position only": (-0.51, -0.29)},
        "qwen32b": {"all": (-1.37, +0.81, -0.82), "position only": (+0.11, -0.83)},
    }
    rows = []
    for m in MODELS:
        R = cc4d_rows(m, "video")
        y = np.array([r["ok"] for r in R], float)
        keep = np.array([r["nd"] == 0 for r in R])
        _, qi = np.unique([r["rep"] + "|" + r["f"] for r in R], return_inverse=True)
        X = {"batch": np.log2(np.array([r["n"] for r in R], float)),
             "after": np.log2(np.array([r["end"] for r in R], float) + 1),
             "rev": np.array([r["o"] == "rev" for r in R], float)}

        def fit(names):
            w = keep.astype(float)
            sw = np.bincount(qi, w)
            dm = lambda v: v - (np.bincount(qi, w * v) / np.maximum(sw, 1e-9))[qi]  # noqa: E731
            Z = np.column_stack([dm(X[n]) for n in names])
            A = np.einsum("ni,n,nj->ij", Z, w, Z)
            return np.linalg.lstsq(A, np.einsum("ni,n,n->i", Z, w, dm(y)), rcond=None)[0] * 100

        for spec, names in (("all", ["batch", "after", "rev"]), ("position only", ["after", "rev"])):
            got = fit(names)
            for n, g, e in zip(names, got, expected[m][spec]):
                rows.append(dict(model=CC4D_NAMES[m], spec=spec, regressor=n, reproduced_pp=round(float(g), 4),
                                 draft_pp=e, match=round(float(g), 2) == e))
    write_csv(OUT / "reproduction_section77.csv", rows)
    bad = [r for r in rows if not r["match"]]
    if bad:
        sys.exit(f"#9: Section 7.7 not reproduced: {bad}")
    return rows


# ----------------------------------------------------------------------------- helpers
def by_question(R):
    """(k, order) -> {(rec, field): row}"""
    out = defaultdict(dict)
    for r in R:
        out[r["k"], r["o"]][r["rep"], r["f"]] = r
    return out


def derived_bool_answer(r, truth):
    if r["nv"]:
        return "not_visible"
    t = truth[r["rep"], r["f"]]
    return t if r["ok"] else (not t)


def norm_answer(v):
    return json.dumps(sorted(v) if isinstance(v, list) else v, sort_keys=True)


def logit_fit(d, y, z=None, iters=50):
    """Logistic regression without intercept on covariate d (and optional extra column z). Returns beta."""
    X = d[:, None] if z is None else np.column_stack([d, z])
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        g = X.T @ (y - p)
        H = (X * (p * (1 - p))[:, None]).T @ X
        step = np.linalg.solve(H, g)
        b += step
        if np.abs(step).max() < 1e-10:
            break
    return b, X


def cluster_se(b, X, y, groups):
    p = 1 / (1 + np.exp(-X @ b))
    H = (X * (p * (1 - p))[:, None]).T @ X
    s = X * (y - p)[:, None]
    G = np.unique(groups)
    S = np.zeros((X.shape[1], X.shape[1]))
    for g in G:
        sg = s[groups == g].sum(0)
        S += np.outer(sg, sg)
    S *= len(G) / (len(G) - 1)
    Hi = np.linalg.inv(H)
    return np.sqrt(np.diag(Hi @ S @ Hi))


def main():
    repro = reproduce_77()
    print("Section 7.7 reproduced:", len(repro), "coefficients")
    boot = cc4d_boot()
    truth = cc4d_truth()
    raw = cc4d_qwen_raw()
    qraw = {(k, o): {(s["report_id"], s["field_id"]): s for s in raw[f"video|{o}|{k}"]["fields"]}
            for k in CC4D_KS for o in ("fwd", "rev")}

    # validate the yes/no derivation on Qwen's raw answers
    checked = mismatched = 0
    q = by_question(cc4d_rows("qwen32b", "video"))
    for (k, o), d in q.items():
        for key, r in d.items():
            if r["a"] == "bool" and isinstance(truth[key], bool):
                s = qraw[k, o][key]
                pred = s["predicted"]
                pred = "not_visible" if (pred == "not_visible" or r["nv"]) else pred
                checked += 1
                mismatched += derived_bool_answer(r, truth) != pred
            assert bool(qraw[k, o][key]["correct"]) == bool(r["ok"]), (k, o, key)
    derivation = dict(bool_answers_checked=checked, derived_vs_raw_mismatches=mismatched)
    print("derivation check:", derivation)
    if mismatched:
        sys.exit("#9: yes/no answer derivation disagrees with Qwen raw answers")

    agree_rows, pos_rows = [], []
    for m in MODELS:
        Q = by_question(cc4d_rows(m, "video"))
        for k in CC4D_KS:
            f, rv = Q[k, "fwd"], Q[k, "rev"]
            assert set(f) == set(rv)
            keys = sorted(f)
            types = sorted({f[x]["a"] for x in keys})
            for t in ["all", *types]:
                ks = [x for x in keys if t == "all" or f[x]["a"] == t]
                den = boot.sums((x[0], 1) for x in ks)
                row = dict(model=CC4D_NAMES[m], k=k, answer_type=t, questions=len(ks))
                # correctness agreement and its independence expectation
                same = boot.sums((x[0], f[x]["ok"] == rv[x]["ok"]) for x in ks)
                pf, df = boot.ratio(boot.sums((x[0], f[x]["ok"]) for x in ks), den, 1)
                pr, dr = boot.ratio(boot.sums((x[0], rv[x]["ok"]) for x in ks), den, 1)
                p, d = boot.ratio(same, den)
                e_p, e_d = (pf * pr + (1 - pf) * (1 - pr)) * 100, (df * dr + (1 - df) * (1 - dr)) * 100
                for lab, t3 in (("correctness_agreement", ci(p, d)), ("independence_expected", ci(e_p, e_d)),
                                ("agreement_minus_expected", ci(p - e_p, d - e_d))):
                    row.update({f"{lab}_pct": t3[0], f"{lab}_ci_low": t3[1], f"{lab}_ci_high": t3[2]})
                # answer agreement
                if m == "qwen32b":
                    a = boot.sums((x[0], norm_answer(qraw[k, "fwd"][x]["predicted"]) ==
                                   norm_answer(qraw[k, "rev"][x]["predicted"])) for x in ks)
                    src = "raw predictions (VM2)"
                elif t in ("all", "bool"):
                    ks_b = [x for x in ks if f[x]["a"] == "bool" and isinstance(truth[x], bool)]
                    a = boot.sums((x[0], derived_bool_answer(f[x], truth) == derived_bool_answer(rv[x], truth))
                                  for x in ks_b)
                    den = boot.sums((x[0], 1) for x in ks_b)
                    src = ("yes/no questions with a true/false answer only (not-done steps excluded: a wrong answer there "
                           "can be true or false); answers derived from correctness + not_visible flag + truth")
                    row["answer_agreement_questions"] = len(ks_b)
                else:
                    a, src = None, "not available (raw Argon answers are on VM1)"
                if a is not None:
                    t3 = ci(*boot.ratio(a, den))
                    row.update(answer_agreement_pct=t3[0], answer_agreement_ci_low=t3[1], answer_agreement_ci_high=t3[2])
                row["answer_agreement_source"] = src
                agree_rows.append(row)

        # ---- position effect
        def pairs(kset):
            P = []
            for k in kset:
                f, rv = Q[k, "fwd"], Q[k, "rev"]
                for x in sorted(f):
                    a, b = f[x], rv[x]
                    pa, pb = a["n"] - a["end"], b["n"] - b["end"]
                    P.append((x[0], np.log2(pa), np.log2(pb), a["ok"], b["ok"]))
            return P

        for label, kset in [*((k, [k]) for k in CC4D_KS), ("pooled", CC4D_KS)]:
            P = pairs(kset)
            rec = np.array([p[0] for p in P])
            xf, xr = np.array([p[1] for p in P]), np.array([p[2] for p in P])
            yf, yr = np.array([p[3] for p in P], float), np.array([p[4] for p in P], float)
            disc = yf != yr
            d, y, g = (xf - xr)[disc], yf[disc], rec[disc]
            b, X = logit_fit(d, y)
            se = cluster_se(b, X, y, g)
            b2, X2 = logit_fit(d, y, np.ones(len(d)))
            se2 = cluster_se(b2, X2, y, g)
            # paired linear (pp per doubling): (yf - yr) on (xf - xr), no intercept, all pairs
            dd, dy = xf - xr, yf - yr
            lin = float(dd @ dy / (dd @ dd)) * 100
            # bootstrap: resample recordings with the shared index matrix
            ri = {u: i for i, u in enumerate(boot.units)}
            gi = np.array([ri[u] for u in g])
            gall = np.array([ri[u] for u in rec])
            bs, bl = [], []
            for draw in boot.idx:
                w = np.bincount(draw, minlength=len(boot.units)).astype(float)
                wd, wa = w[gi], w[gall]
                bb = 0.0
                for _ in range(30):  # weighted Newton for one parameter
                    p_ = 1 / (1 + np.exp(-bb * d))
                    step = (wd * d * (y - p_)).sum() / (wd * d * d * p_ * (1 - p_)).sum()
                    bb += step
                    if abs(step) < 1e-10:
                        break
                bs.append(bb)
                bl.append((wa * dd * dy).sum() / (wa * dd * dd).sum() * 100)
            bs, bl = np.array(bs), np.array(bl)
            nd_f, nd_r = int(((yf == 1) & (yr == 0)).sum()), int(((yf == 0) & (yr == 1)).sum())
            pos_rows.append(dict(
                model=CC4D_NAMES[m], k=label, questions=len(P), discordant_pairs=int(disc.sum()),
                fwd_only_right=nd_f, rev_only_right=nd_r, recordings=len(set(rec)),
                logit_slope_per_doubling=float(b[0]), cluster_se=float(se[0]),
                cluster_ci_low=float(b[0] - 1.96 * se[0]), cluster_ci_high=float(b[0] + 1.96 * se[0]),
                boot_ci_low=float(np.quantile(bs, .025)), boot_ci_high=float(np.quantile(bs, .975)),
                odds_ratio_per_doubling=float(np.exp(b[0])),
                with_order_term_slope=float(b2[0]), with_order_term_ci_low=float(b2[0] - 1.96 * se2[0]),
                with_order_term_ci_high=float(b2[0] + 1.96 * se2[0]), order_term_fwd_vs_rev=float(b2[1]),
                order_term_ci_low=float(b2[1] - 1.96 * se2[1]), order_term_ci_high=float(b2[1] + 1.96 * se2[1]),
                paired_linear_pp_per_doubling=lin, paired_linear_ci_low=float(np.quantile(bl, .025)),
                paired_linear_ci_high=float(np.quantile(bl, .975))))

    write_csv(OUT / "agreement.csv", agree_rows)
    write_csv(OUT / "position_effect.csv", pos_rows)
    (OUT / "checks.json").write_text(json.dumps(dict(
        derivation=derivation, reproduction="results/cc4d_k32_reg.py Section 7.7 point estimates, 2 decimals",
        population="all questions in the video runs (both orders, every k), incl. not-done steps",
        position="1-based position in the call = call length - questions after it"), indent=2) + "\n")
    for r in agree_rows:
        if r["answer_type"] == "all":
            print(r["model"], r["k"], "answer", f"{r.get('answer_agreement_pct', float('nan')):.1f}",
                  "correctness", f"{r['correctness_agreement_pct']:.1f}", "expected", f"{r['independence_expected_pct']:.1f}")
    for r in pos_rows:
        print(r["model"], r["k"], f"logit {r['logit_slope_per_doubling']:+.3f} [{r['cluster_ci_low']:+.3f}, {r['cluster_ci_high']:+.3f}]",
              f"lin {r['paired_linear_pp_per_doubling']:+.2f} [{r['paired_linear_ci_low']:+.2f}, {r['paired_linear_ci_high']:+.2f}]")


if __name__ == "__main__":
    run_item(main)
