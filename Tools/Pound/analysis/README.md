# Reading scripted-play results

Plain Python 3 (film_pair.py needs Pillow). Each script reads the result files that
`Tools/Pound/unreal/pound_scripted.py` writes to `Saved/Pound/Scripted/` and prints a table.
Arguments are file-name patterns; the newest match is used. Owner doc: `Docs/scripted-testing.md`.

| Script | Reads | Tells you |
|---|---|---|
| `grab_metrics.py` | (library) | how long and how deep the cat's collision body, head and paws are inside a ledge during a grab |
| `doors_report.py "*_doors*.json"` | the `doors()` set | where each approach ended: outside, on top, or inside a kennel |
| `cling_report.py "*_a.json" "*_b.json"` | `cling_sweep()` / `reach_limit()` runs | per run: on the ledge, taken by the wall cling, or missed |
| `thin_compare.py` | `*_thin_<fps>.json` and `*_thin_<fps>_after.json` | thin-ledge outcomes before and after, jump by jump |
| `mp_report.py` | `*_mp_before.json`, `*_mp_after.json` | a 2-player run: the cat on its owner's machine against the other machine's copy |
| `height_report.py` | `*_height_<fps>.json` | plain jump rise per frame rate |
| `film_pair.py` | two folders of film stills | a before / after film strip |

The rig coordinates in `doors_report.py` are those of `Pound_KitReview` as generated on 2026-12-15.
