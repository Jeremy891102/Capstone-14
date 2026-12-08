"""Run every item of the paper TODO batch from the repository root; each item runs on its own and a failure or a
reproduction mismatch stops only that item.

    /Users/jeremy/Documents/Codex/2026-10-06/git/work/baseline-report-env/bin/python results/paper_analyses_20261207/run_all.py
(Python 3.12, numpy 2.5.4, matplotlib 3.11.2.) No model calls, no GPU, no network: the VM2 extracts are in inputs/.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ITEMS = ["item09_order", "item10_balanced", "item11_reweight", "item12_attention", "item13_14_per_call/collect_calls.py",
         "item13_14_per_call", "item40_holm", "item41_rescue_table", "item43_cc4d_rescue", "item44_decoy_range",
         "settings_followups"]


def main():
    status = {}
    for item in ITEMS:
        script = HERE / item if item.endswith(".py") else HERE / item / "analyze.py"
        r = subprocess.run([sys.executable, str(script)], cwd=HERE.parents[1], capture_output=True, text=True)
        (script.parent / f"{script.stem}_stdout.txt").write_text(r.stdout + (("\nSTDERR:\n" + r.stderr) if r.stderr else ""))
        status[item] = "ok" if r.returncode == 0 else f"STOPPED ({r.stderr.strip().splitlines()[-1] if r.stderr else r.returncode})"
        print(f"{item:40} {status[item]}")
    return 0 if all(v == "ok" for v in status.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
