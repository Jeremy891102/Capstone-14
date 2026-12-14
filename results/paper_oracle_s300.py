"""Table 8 (tab:oracle): "Was the step done correctly?" on the 300 sampled CC4D steps, four conditions, three models.

Usage: python results/paper_oracle_s300.py S300_JSON PER_STEP_CSV FILL_DIR
  S300_JSON: Argon's paired_bool.json (VM ~/argon_oracle_20261125/results/cc4d_fullvideo_argon_s300/): the 300
    steps, their group and Argon's answers at k=8, single-step full video and clip.
  PER_STEP_CSV: experiments/qwen_oracle_skipretry_20261210/results/per_step.csv on branch
    codex/qwen-oracle-single-20261207: Qwen answers at k=8 (forward run) and with clips, all 951 steps.
  FILL_DIR: the VM's ~/qwen_tab8_fill_20261210: Qwen answers at k=1 (original prompt) and with the single-step
    prompt on the full video, the same requests as Argon's with the Qwen model and generation settings.
Argon's k=1 column is not in S300_JSON; it is printed by the Argon oracle analysis (70.5 / 47.0).
BA = mean of accuracy on steps done correctly and on steps done wrong without an Order error; intervals are
95% paired bootstrap intervals over recordings (2,000 draws) for the change from the column to the left.
"""

import csv
import glob
import json
import pathlib
import sys

import numpy as np

GROUPS = (("done correctly", "true"), ("no Order", "false"), ("Order only", "false"))


def fill(path):
    out = {}
    for d in map(pathlib.Path, glob.glob(str(path / "responses/*/"))):
        res = json.load(open(d / "result.json"))
        assert res["passed"], d
        content = json.load(open(d / "response.json"))["choices"][0]["message"]["content"]
        rec = res["report_id"].split("__")[0]
        out.update({(rec, f): v for f, v in json.loads(content).items() if f.endswith("_correct")})
    return out


def table(steps, pred):
    """Per step: recording, group, answer (lower-cased string), correct."""
    want = dict(GROUPS)
    rows = []
    for s in steps:
        a = str(pred[s["recording"], s["field"]]).lower()
        rows.append((s["recording"], s["group"], a, a == want.get(s["group"])))
    return rows


def ba(rows, idx):
    acc = [np.mean([rows[i][3] for i in idx if rows[i][1] == g]) for g in ("done correctly", "no Order")]
    return 100 * np.mean(acc)


def main(s300, per_step, fill_dir):
    steps = json.load(open(s300))
    per = {}
    for r in csv.DictReader(open(per_step)):
        per.setdefault(r["condition"], {})[r["recording"], r["field_id"]] = r["predicted"]
    fill_dir = pathlib.Path(fill_dir)
    cols = {"Argon": {"k8": {(s["recording"], s["field"]): s["k8"] for s in steps},
                      "single full": {(s["recording"], s["field"]): s["fullvideo"] for s in steps},
                      "single clip": per["Argon_oracle"]}}
    for m in ("32B", "122B"):
        cols[m] = {"k8": per[f"{m}_k8"], "k1": fill(fill_dir / m / "k1_original_s300"),
                   "single full": fill(fill_dir / m / "fullvideo_single_s300"), "single clip": per[f"{m}_oracle"]}
    recs = sorted({s["recording"] for s in steps})
    by_rec = [[i for i, s in enumerate(steps) if s["recording"] == r] for r in recs]
    draws = [np.concatenate([by_rec[j] for j in d])
             for d in np.random.default_rng(20261202).integers(0, len(recs), (2000, len(recs)))]
    for m, conds in cols.items():
        print(m)
        prev = None
        for name, pred in conds.items():
            rows = table(steps, pred)
            allidx = range(len(rows))
            cells = [f"BA {ba(rows, allidx):5.1f}"]
            for g, _ in GROUPS:
                cells.append(f"{g} {100 * np.mean([r[3] for r in rows if r[1] == g]):5.1f}")
            cells.append(f"says true {100 * np.mean([r[2] == 'true' for r in rows]):5.1f}")
            cells.append(f"not_visible {sum(r[2] == 'not_visible' for r in rows):3d}")
            if prev is not None:
                d = [ba(rows, i) - ba(prev, i) for i in draws]
                cells.append(f"dBA {ba(rows, allidx) - ba(prev, allidx):+5.1f} "
                             f"[{np.percentile(d, 2.5):+5.1f}, {np.percentile(d, 97.5):+5.1f}]")
            print(f"  {name:12} " + "  ".join(cells))
            prev = rows


if __name__ == "__main__":
    main(*sys.argv[1:4])
