## H2 collection-time follow-up — 2026-12-08

**Direct response timing was recovered for 8 of the 2,336 retained with-video + references calls.** The evidence supports collection beginning in the October 28 pilot and completion around November 3, but the exact first and last call across all 2,336 are still unverified.

- Earliest recovered call start: **2026-10-28 19:54:46.783223 UTC** (15:54:46 EDT).
- Its provider JSON `raw_response.createTime`: **2026-10-28T19:54:47.005195Z**.
- Latest recovered provider `createTime` among these eight: **2026-10-28T19:59:20.047846Z**; last recovered completion: **19:59:34.018075 UTC**. These are subset extrema, not the full run's last call.
- Full-run `summary.json`, `analysis.json`, and `completion_audit.json` have local creation/mtime around **2026-11-03 18:43:25.912 UTC** (13:43 EST). They report the completed 4,672-call context3/context7 experiment. This is indirect completion evidence, not a response timestamp or independently guaranteed end bound. Filesystem dates can be copied or changed.

### Why the eight responses belong to Table 3

The original pilot JSON files remain in `argon_context_20261028/evidence/calls/`. Direct file hashes initially differ from the full-run manifest because the historical subset runner added one metadata field: `reused_from=/home/azureuser/Capstone-14/outputs/argon_context_20261028/calls/<filename>`.

`trace_h2_times.py` reproduces exactly that documented metadata addition and original JSON formatting **in memory**. All eight resulting SHA-256 hashes match `argon_context_full_20261029/retained_call_hashes.json`; that entire 640-entry manifest equals `argon_context10_20261028/verified_results/verified_call_hashes.json`. Each recovered prediction and prompt/completion/cached token count also matches the full73 historical `context_7` export. This verifies exact retained-call identity; it does not assume that matching target IDs alone imply reuse. No source response was changed.

Thus the initial audit's “only indirect dates” description for H2 was too broad: there is direct timing for eight retained calls. The exact full-run minimum/maximum remains missing.

### Checks that did not recover the full interval

- **Response headers:** not retained in the eight recovered call files. Provider `createTime` is in the JSON body, not an HTTP Date header.
- **Git:** no tracked `argon_context*` raw-call objects found across available refs. The full73 publication commit `461593df` is dated 2026-11-13 03:36:42 UTC; earlier publication `612f07f1` is 2026-11-12 23:31:44 UTC. These establish publication, not video collection time.
- **Azure original files:** the VM is now reachable, but the read-only SSH attempt failed authentication (`Permission denied (publickey,password)`). The historical scripts use an interactive password; no credential was retrieved or stored.
- **Vertex usage/billing:** no relevant saved export found in the scoped Capstone directories; no installed/configured local `gcloud`. A read-only browser attempt reached the project's Logs Explorer, but the active account required accepting Google Cloud Terms of Service. No terms were accepted; no logging or billing records were read. The temporary tab was closed.

### Effect on the interpretation

The with-video + references condition includes confirmed **October 28** responses, while no-video responses were collected **November 12–13 UTC**. The conditions therefore remain non-contemporaneous. The best supported approximate collection period is **October 28 to around November 3**, with the November 3 end based only on completion-file metadata. It should not be presented as an exact per-call interval.

Evidence: `h2_time_evidence.json`, `h2_confirmed_call_times.csv`; reproducible with `python3 results/reference_questions_date_audit_20261208/trace_h2_times.py` (offline only). No inference, GPU work, paid queries, or change to existing experiment results; cost estimates remain unchanged.
