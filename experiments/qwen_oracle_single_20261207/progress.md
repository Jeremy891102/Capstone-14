2026-12-07：VM 空間 gate 已解除；4 A100 空閒。新 worktree 從 Argon 0c182d16 建立。尚未 GPU 推論。

2026-12-07：951 prompt/Argon HTTP video base64 SHA256逐一核對通過；本機原Argon資料、prompt與builder SHA256和VM完全一致。F/122B 100步重用審核通過，fresh CPU token counts也全部符合。32B/122B CPU全951完成，最大207449/207473。sequence PID2832909；32B pilot server PID2832916；無新推論完成。先兩模型各10步，均通過才跑剩餘。
驗證：新validation/bootstrap 5 tests通過。既有全suite：254 passed、3 skipped、1 deselected、1 failed；失敗為test_mock_run_works_without_gemini_sdk，Conda python啟動即已載入google namespace（單獨python -c證實）。在未修改的Argon原worktree同一測試重現，並非此次變更回歸；未改環境或既有測試。
工具錯誤：曾讀錯ponytail skill路徑，已改正；freeze_comparators最初root層級與ignored data路徑錯誤，已改為讀既有Argon來源，凍結1901fields成功。TDD先見缺module失敗，再實作validation通過。

32B pilot10完成：格式錯誤0、所有input tokens符合CPU，6237–29841；延遲平均5.286s、2.400–9.118s，剩941步按calls外推4974s。122B pilot於21:35:49 UTC啟動。分析perfect-answer整合自檢通過，synthetic evidence僅在獨立/tmp目錄，不混入正式結果。

完成pipeline原始server.log含terminal trailing whitespace，不能修改封存bytes；程式與報告whitespace check排除server.log。僅重啟本機等待收集的finisher（新PID 92340），未觸碰VM推論。

2026-12-07 16:57 EST：32B正式第84 call cc4d-15_29__step11出現四GPU allocator OOM warnings（各配置2.820669440GB但僅剩2.247229440GB）。該call仍HTTP200合法JSON，實際/預期input均70894；依使用者規則停整個序列，未再送call。32B共94回應，93乾淨、1受OOM影響；122B試跑10+重用F100，正式批次未啟動。4GPU0MiB、無compute PID。未調任何設定重跑。
停止證據已回存：report.md、oom_evidence.json、results/stopped_summary.json、results/per_call_partial.csv（204筆）、raw及transfer_stopped.json。完整951/753分析未執行，不可取代論文數字。下一步須由使用者決定32B記憶體啟動設定；禁止自動續跑。
