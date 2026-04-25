# R4 60fps Lab

R4: Ridge Racer Type 4 を内部60fps化するための解析プロジェクトです。

このプロジェクトの目的は、単なるエミュレータの早送りやCPU高速化ではなく、ゲーム速度を通常のまま保ちながら、ユニーク描画フレーム数を約2倍に増やすことです。

---

## 目的

目標は以下です。

- CPU clock 200% は許可する
- ただし CPU 200% は処理性能の余裕として使うだけ
- Emulation speed は必ず100%
- Fast-forwardは禁止
- ゲーム内時間は通常速度のまま
- 車速・移動距離も通常速度のまま
- ユニーク描画フレーム数を約30fps相当から約60fps相当に増やす

つまり、目標は以下です。

```text
CPU 200%で処理余裕を作る
+
ゲーム速度はbaseline_cpu100と同じに保つ
+
描画だけ約60fps相当にする
```

CPU 200%によってゲーム全体が2倍速になった状態は、60fps化ではなく失敗です。

---

## 重要な区別

| 項目 | 判定 | 説明 |
|---|---|---|
| CPU clock 200% | 許可 | 処理性能の余裕として使う |
| Emulation speed 200% | 禁止 | ただの早送り |
| Fast-forward | 禁止 | ただの早送り |
| Frame interpolation | 対象外 | 本物の内部60fpsではない |
| Game speed 2x | 失敗 | ゲーム全体が速くなっている |
| Render 60fps + game speed 1x | 成功候補 | 目標に近い |

重要：

```text
CPU 200%だから失敗なのではない。
CPU 200%でゲーム速度まで2倍になるのが失敗。
```

---

## 成功条件

パッチは以下を満たしたときのみ成功候補とします。

1. CPU clock は200%まで許可
2. Emulation speed は100%
3. Fast-forward は無効
4. 実時間10秒でゲーム内時間も約10秒進む
5. 車の移動距離が baseline_cpu100 とほぼ同じ
6. ユニーク描画フレーム数が baseline_cpu100 の約2倍
7. クラッシュしない
8. 入力不能にならない
9. メニュー・レース開始・走行が破綻しない

---

## 失敗条件

以下のどれかに当てはまる場合は失敗です。

- Emulation speed が100%ではない
- Fast-forward が有効
- ゲーム内時間が約2倍進む
- 車の移動距離が約2倍になる
- FPS表示だけ増えて、ゲーム全体が早送りになっている
- 画面が60fpsっぽく見えてもゲーム速度が変わっている
- クラッシュする
- 入力できない
- レース進行が壊れる

特に重要：

```text
unique_frame_ratio が約2.0でも、
game_time_ratio または car_distance_ratio が約2.0なら失敗。
```

---

## 使用するエミュレータ

主な解析用：

- PCSX-Redux

確認用：

- DuckStation

PCSX-Reduxは、メモリ・命令・VBlank・描画処理の解析に使います。

DuckStationは、最終的な動作確認や比較用に使います。

---

## PCSX-Redux 自動試行錯誤の考え方

このプロジェクトでは、CodexがPCSX-ReduxのGUIを直接目視操作することを目的にしません。

Codexは、スクリプトとLuaファイルを通してPCSX-Reduxを間接的に制御します。

理想的な流れは以下です。

```text
Codex
  ↓
patches/candidates/ にパッチ候補を書く
  ↓
scripts/run_attempt.py を実行する
  ↓
PCSX-Redux が固定ステート・固定入力でテストを行う
  ↓
lua/r4_trace.lua が trace と metrics を出力する
  ↓
scripts/score_result.py が成功/失敗を判定する
  ↓
traces/current/score.json をCodexが読む
  ↓
Codexが次の仮説を作る
```

---

## 自動試行錯誤の1サイクル

1. Codexが仮説を立てる
2. パッチ候補を作る
3. `scripts/run_attempt.py` を実行する
4. PCSX-Reduxで同じステートから同じ入力を再生する
5. LuaスクリプトでVBlank、PC、RA、GPU更新、ゲーム内タイマー、車の座標などを記録する
6. `metrics.json` を出力する
7. `score_result.py` が `score.json` を作る
8. Codexが結果を読み、成功・失敗・部分成功を判断する
9. `notes/patch_log.md` に記録する
10. 次のパッチ候補へ進む

重要：

```text
CodexはFPS表示だけで成功判断しない。
成功判断の根拠は score.json と current_report.md。
```

---

## 完全自動化と半自動化

PCSX-Reduxの環境やビルドによっては、コマンドラインからISO読み込み・ステート読み込み・Lua実行を完全に自動化できない場合があります。

そのため、このプロジェクトでは2段階で進めます。

---

### Phase A: 半自動モード

最初は半自動で構いません。

人間がPCSX-Reduxを起動し、Lua Consoleで以下のように実行します。

```lua
dofile("lua/r4_trace.lua")
```

その後、Luaが `traces/current/metrics.json` を出力します。

Codexは以下を行います。

```text
metrics.json を読む
↓
score_result.py を実行
↓
score.json を作る
↓
current_report.md を作る
↓
失敗理由を記録する
```

---

### Phase B: 完全自動モード

最終的には、`scripts/run_attempt.py` だけで1回の試行を完了できるようにします。

理想的な処理：

```text
run_attempt.py
  ↓
PCSX-Redux起動
  ↓
R4起動
  ↓
race_start.state 読み込み
  ↓
r4_current_patch.lua 適用
  ↓
固定入力を再生
  ↓
指定秒数または指定VBlank数だけ実行
  ↓
trace出力
  ↓
metrics.json作成
  ↓
score_result.py実行
  ↓
current_report.md作成
```

最初から完全自動にこだわらず、まずは半自動で判定環境を完成させます。

---

## ディレクトリ構成

```text
r4-60fps-lab/
├─ README.md
├─ AGENTS.md
├─ .gitignore
│
├─ config/
│  ├─ project.yaml
│  ├─ thresholds.yaml
│  └─ test_profiles.yaml
│
├─ roms/
│  └─ README.md
│
├─ bios/
│  └─ README.md
│
├─ states/
│  ├─ README.md
│  ├─ race_start.state
│  └─ menu_start.state
│
├─ inputs/
│  ├─ baseline_replay.json
│  └─ simple_accel_30s.json
│
├─ patches/
│  ├─ active/
│  │  └─ r4_current_patch.lua
│  ├─ candidates/
│  ├─ rejected/
│  └─ known_failures/
│     ├─ cpu_2x_without_timing_fix.md
│     └─ emulation_speed_2x_is_invalid.md
│
├─ scripts/
│  ├─ run_attempt.py
│  ├─ run_pcsx_redux.py
│  ├─ score_result.py
│  ├─ compare_runs.py
│  ├─ analyze_trace.py
│  └─ make_report.py
│
├─ lua/
│  ├─ r4_trace.lua
│  ├─ r4_memory_watch.lua
│  ├─ r4_apply_patch.lua
│  ├─ r4_input_replay.lua
│  └─ r4_exit_after.lua
│
├─ traces/
│  ├─ baseline_cpu100/
│  ├─ baseline_cpu200_no_patch/
│  ├─ known_fail_cpu200_double_speed/
│  └─ current/
│
├─ captures/
│  ├─ baseline_cpu100/
│  ├─ baseline_cpu200_no_patch/
│  └─ current/
│
├─ reports/
│  ├─ baseline_cpu100_report.md
│  ├─ baseline_cpu200_no_patch_report.md
│  └─ current_report.md
│
└─ notes/
   ├─ findings.md
   ├─ hypotheses.md
   ├─ address_map.md
   ├─ failed_attempts.md
   └─ patch_log.md
```

---

## ROMとBIOSについて

このプロジェクトでは、以下を前提とします。

- 自分で所有しているR4から吸い出したディスクイメージを使う
- 自分のPS1またはPS2から吸い出したBIOSを使う
- ROMやBIOSはGit管理しない
- ROM本体を直接編集しない
- BIOSを編集しない
- ROM、BIOS、著作物そのものを共有・アップロード・配布しない

`roms/` と `bios/` の中身は `.gitignore` で除外します。

---

## テストプロファイル

このプロジェクトでは、最低限以下のテストを使います。

---

### baseline_cpu100

通常速度の基準です。

```text
CPU clock: 100%
Emulation speed: 100%
Patch: none
Purpose: 正常なゲーム時間・車速・移動距離を測る
```

ここでは60fpsが出なくても構いません。

これはゲーム速度の正解データです。

---

### baseline_cpu200_no_patch

CPU 200%だけで何が起きるかを確認します。

```text
CPU clock: 200%
Emulation speed: 100%
Patch: none
Purpose: CPU overclockだけでゲーム速度が変わるか確認する
```

---

### current_cpu200_patch

現在のパッチを試す本命テストです。

```text
CPU clock: 200%
Emulation speed: 100%
Patch: patches/active/r4_current_patch.lua
Purpose: 60fps化とゲーム速度維持の両立を確認する
```

---

### known_fail_cpu200_double_speed

既知の失敗例です。

```text
CPU clock: 200%
Emulation speed: 100%
Patch: なし、またはゲーム速度が2倍になるパッチ
Purpose: AIが2倍速化を失敗と判定できるか確認する
```

---

## 測定する指標

テストでは以下を記録します。

- CPU clock percent
- Emulation speed percent
- 実時間
- ゲーム内時間
- 車の移動距離
- ユニーク描画フレーム数
- VBlank数
- GPU描画更新数
- クラッシュ有無
- 入力可否

---

## metrics.json

各テストでは、以下のような `metrics.json` を出力します。

```json
{
  "cpu_clock_percent": 200,
  "emulation_speed_percent": 100,
  "fast_forward": false,
  "duration_real_seconds": 10.0,
  "duration_game_seconds": 10.1,
  "car_distance": 122.2,
  "unique_frames": 590,
  "vblank_count": 600,
  "gpu_render_updates": 590,
  "crashed": false,
  "input_worked": true
}
```

---

## score.json の判定

各テストの結果は以下に出力します。

```text
traces/current/score.json
```

主な判定項目：

```text
game_time_ratio_vs_cpu100
car_distance_ratio_vs_cpu100
unique_frame_ratio_vs_cpu100
```

---

### 成功候補の例

```json
{
  "result": "SUCCESS_CANDIDATE",
  "cpu_clock_percent": 200,
  "emulation_speed_percent": 100,
  "fast_forward": false,
  "game_time_ratio_vs_cpu100": 1.01,
  "car_distance_ratio_vs_cpu100": 1.02,
  "unique_frame_ratio_vs_cpu100": 1.95
}
```

---

### 失敗例

```json
{
  "result": "FAIL_DOUBLE_SPEED",
  "cpu_clock_percent": 200,
  "emulation_speed_percent": 100,
  "fast_forward": false,
  "game_time_ratio_vs_cpu100": 2.01,
  "car_distance_ratio_vs_cpu100": 2.00,
  "unique_frame_ratio_vs_cpu100": 1.98
}
```

この場合、描画フレームは増えていますが、ゲーム速度も2倍なので失敗です。

---

## 基本ワークフロー

1. `baseline_cpu100` を測定する
2. `baseline_cpu200_no_patch` を測定する
3. `known_fail_cpu200_double_speed` を保存する
4. `score_result.py` が2倍速を失敗判定できるか確認する
5. PCSX-ReduxとLuaでVBlank・PC・RA・GPU更新ログを取る
6. 偶数VBlankと奇数VBlankの差分を見る
7. フレームカウンタ・描画スキップ・VSync待ち候補を探す
8. 小さいパッチを1つだけ試す
9. `run_attempt.py` を実行する
10. `score.json` と `current_report.md` を読む
11. 成功・部分成功・失敗を記録する
12. 次の仮説に進む

---

## パッチ作成ルール

パッチは必ず可逆的にします。

最初からROM本体を書き換えてはいけません。

優先順位：

1. Luaメモリパッチ
2. GameShark形式
3. エミュレータ用チート形式
4. PPFなどのバイナリパッチ
5. 最後にROM改変

各パッチには必ず以下を記録します。

- 試行番号
- 対象アドレス
- 元の値
- 変更後の値
- 仮説
- 期待される効果
- 実際の結果
- 成功/失敗理由
- 次にやること

---

## 探すべきもの

まず以下を探します。

- メインループ
- VBlank待ち
- フレームカウンタ
- 描画スキップ処理
- 2フレームに1回だけ描画する分岐
- ゲーム内タイマー
- 車の速度
- 車の座標
- 物理更新
- カメラ更新
- アニメーション更新

特に重要な処理：

```text
frame_counter & 1
VSyncを2回待つ処理
renderを1回おきに呼ぶ処理
updateとrenderが結合している処理
timer += 1
position += velocity
```

---

## 60fps化後に2倍速になる場合

描画を60fps化した結果、ゲームも2倍速になる場合があります。

その場合は、描画制限の解除には成功している可能性があります。

次にやるべきことは、以下の補正です。

- ゲーム内タイマー加算値の補正
- 車の速度・座標更新の補正
- 物理deltaの補正
- アニメーション更新の補正
- 敵車AI更新の補正
- カメラ更新の補正

理想は以下です。

```text
描画: 60fps
ゲーム時間: 等倍
車速: 等倍
物理: 等倍
```

---

## Codexへの基本方針

Codexには以下の方針で作業させます。

```text
CPU 200%は許可します。
ただし、CPU 200%は処理性能の余裕として使うだけです。

成功条件は、ゲーム速度をbaseline_cpu100と同じに保ちながら、
ユニーク描画フレーム数を約2倍にすることです。

Emulation speed 200%やfast-forwardは使わないでください。

unique_frame_ratioが約2.0でも、
game_time_ratioやcar_distance_ratioが約2.0なら失敗です。

PCSX-Reduxは、Codexが直接GUI操作するのではなく、
run_attempt.py と Lua trace script を通じて使います。
```

---

## 現在の優先タスク

1. フォルダ構成を作る
2. `config/project.yaml` を作る
3. `config/test_profiles.yaml` を作る
4. `config/thresholds.yaml` を作る
5. `AGENTS.md` を作る
6. `scripts/score_result.py` を作る
7. `scripts/run_attempt.py` を作る
8. `scripts/run_pcsx_redux.py` を作る
9. `lua/r4_trace.lua` を作る
10. `baseline_cpu100/metrics.json` を作る
11. `known_fail_cpu200_double_speed/metrics.json` を作る
12. CPU 200%でゲーム速度2倍になるケースをFAIL判定できるようにする
13. PCSX-Redux半自動テストを動かす
14. その後、実際の解析に入る

---

## 注意

このプロジェクトの目的は、違法コピーや配布用パッチの収集ではありません。

自分で所有しているゲームを、自分の環境で解析・研究することを前提とします。

ROM、BIOS、著作物そのものは共有・アップロード・配布しません。