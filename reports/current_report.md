# Current Attempt Report

- Generated: 2026-04-25T21:14:44+09:00
- Metrics: `traces/current/metrics.json`
- Baseline: `traces/baseline_cpu100/metrics.json`
- Score: `traces/current/score.json`

## Verdict

VSync取得は成功していますが、game_timer と車座標の address watches が未設定です。この結果はまだ60fps成功判定にも2倍速失敗判定にも使いません。

## Score Summary

| Field | Value |
|---|---:|
| Result | NEEDS_ADDRESS_WATCHES |
| CPU clock percent | 200.000 |
| Emulation speed percent | 100.000 |
| Fast-forward | false |
| Measurement status | address_watches_not_configured |
| GPU render updates status | not_configured |
| Game time ratio vs CPU100 | n/a |
| Car distance ratio vs CPU100 | n/a |
| Unique frame ratio vs CPU100 | n/a |
| Crashed | false |
| Input worked | true |

## Reasons

- VSync tracing worked, but game timer and car-position address watches are not configured yet.
- This run cannot be classified as SUCCESS_CANDIDATE or FAIL_DOUBLE_SPEED until game_time and car_distance metrics are available.
- gpu_render_updates is not configured as a real render-update counter and must not be treated as unique frames.

## Current Metrics

| Field | Value |
|---|---:|
| duration_real_seconds | 145.439 |
| duration_game_seconds | n/a |
| car_distance | n/a |
| unique_frames | n/a |
| vblank_count | 601 |
| expected_psx_seconds | n/a |
| gpu_render_updates | 601 |
| gpu_render_updates_status | not_configured |

## Baseline CPU100 Metrics

| Field | Value |
|---|---:|
| duration_game_seconds | 10.000 |
| car_distance | 100.000 |
| unique_frames | 300 |
| vblank_count | 600 |

## Next Action

PCSX-Redux 側では Emulation speed 100% と fast-forward 無効を維持し、固定ステートと固定入力で `dofile("lua/r4_trace.lua")` を実行してください。
実アドレスの推測や60fpsパッチ候補の作成は、判定ループが安定してから行います。
