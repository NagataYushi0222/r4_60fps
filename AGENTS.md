# R4 60fps Reverse Engineering Agent Instructions

このファイルは、Codexがこのプロジェクトで作業するときに必ず守るルールです。

---

## Goal

Create a real internal 60fps patch for R4: Ridge Racer Type 4.

The goal is not emulator fast-forward.

The goal is:

```text
CPU clock may be 200%
Emulation speed must be 100%
Fast-forward must be off
Game speed must match baseline_cpu100
Unique rendered frames should be about 2x baseline_cpu100
```

CPU overclocking is allowed only as performance headroom.

CPU overclocking itself is not the success condition.

---

## Absolute Rules

- Do not modify files under `roms/`.
- Do not modify files under `bios/`.
- Do not download ROMs.
- Do not download BIOS files.
- Do not download copyrighted assets.
- Do not use emulator fast-forward.
- Do not set emulation speed above 100%.
- Do not call game-speed doubling a success.
- Do not claim success based on FPS display alone.
- Do not create permanent binary patches before reversible memory patches work.
- Do not patch multiple unrelated addresses in one attempt.
- Every attempt must be logged.

---

## CPU Clock Policy

CPU clock 200% is allowed.

Reason:

```text
R4 may not have enough performance headroom at CPU 100%.
CPU 200% can be used to give the game enough processing time for 60fps rendering.
```

However:

```text
CPU 200% must not make the game logic run 2x faster.
```

Allowed:

```text
CPU clock: 200%
Emulation speed: 100%
Fast-forward: off
Game speed: 1x
Render: about 60fps
```

Not allowed:

```text
CPU clock: 200%
Emulation speed: 100%
Game speed: 2x
```

Also not allowed:

```text
Emulation speed: 200%
Fast-forward: on
```

---

## Definition of Success

A patch is successful only if all of the following are true:

1. CPU clock is allowed to be 200%.
2. Emulation speed is exactly 100%.
3. Fast-forward is disabled.
4. Real time and game time progress at approximately the same rate as `baseline_cpu100`.
5. Car distance and speed remain close to `baseline_cpu100`.
6. Unique rendered frames are approximately 2x `baseline_cpu100`.
7. The game remains controllable.
8. The game does not crash.
9. Menus and race start still work.

---

## Definition of Failure

A patch is a failure if any of the following are true:

- Emulation speed is not 100%.
- Fast-forward is enabled.
- Game timer advances around 2x faster than baseline.
- Car distance is around 2x larger than baseline.
- The game becomes uncontrollable.
- The game crashes.
- The race progression breaks.
- Unique frames increase, but game speed also increases.
- Success is based only on an FPS counter.

Important:

```text
A result with 2x unique frames but 2x game speed is FAIL_DOUBLE_SPEED.
```

---

## Known Failure

CPU 200% without a timing fix may produce double game speed.

Failure pattern:

```text
CPU clock: 200%
Emulation speed: 100%
Unique frames: about 2x
Game timer: about 2x
Car distance: about 2x
```

Conclusion:

```text
This is not a valid 60fps patch.
This means render/update/timing are still coupled.
```

Next action:

```text
Keep CPU 200% if needed for performance.
Search for timer, physics, car movement, animation, or update-step correction.
```

---

## PCSX-Redux Automation Rules

Codex must not rely on visual guessing.

Codex must use PCSX-Redux through project scripts and Lua trace files.

The expected automation loop is:

1. Create one patch candidate.
2. Activate the patch.
3. Run `python scripts/run_attempt.py`.
4. Read `traces/current/score.json`.
5. Read `reports/current_report.md`.
6. Decide whether the result is `SUCCESS_CANDIDATE`, `PARTIAL`, or `FAIL`.
7. Append the result to `notes/patch_log.md`.
8. If the result is `FAIL`, explain why before trying another patch.

Codex must not manually claim success based on FPS display alone.

The only valid success signal is `score.json`.

If `score.json` says `FAIL_DOUBLE_SPEED`, Codex must treat the attempt as failed even if unique frames increased.

---

## PCSX-Redux Control Model

PCSX-Redux is controlled indirectly.

Codex should edit and run:

- `scripts/run_attempt.py`
- `scripts/run_pcsx_redux.py`
- `lua/r4_trace.lua`
- `lua/r4_apply_patch.lua`
- `lua/r4_input_replay.lua`
- `lua/r4_exit_after.lua`

Codex should read:

- `traces/current/metrics.json`
- `traces/current/score.json`
- `reports/current_report.md`
- `notes/findings.md`
- `notes/hypotheses.md`
- `notes/address_map.md`
- `notes/patch_log.md`

Codex should write:

- `notes/hypotheses.md`
- `notes/patch_log.md`
- `patches/candidates/`
- `patches/active/`
- `reports/current_report.md`

Codex must not edit:

- `roms/`
- `bios/`

---

## Automation Phases

### Phase A: Semi-Automatic Mode

If full command-line control of PCSX-Redux is not ready, use semi-automatic mode.

In semi-automatic mode:

1. Human opens PCSX-Redux.
2. Human loads the game and savestate.
3. Human runs Lua from PCSX-Redux Lua Console.
4. Lua writes `traces/current/metrics.json`.
5. Codex runs `scripts/score_result.py`.
6. Codex reads `score.json`.
7. Codex writes the result to `patch_log.md`.

Semi-automatic mode is acceptable at the start.

---

### Phase B: Fully Automatic Mode

In fully automatic mode:

1. Codex runs `python scripts/run_attempt.py`.
2. `run_attempt.py` launches PCSX-Redux.
3. PCSX-Redux loads the game.
4. PCSX-Redux loads the savestate.
5. Lua applies the active patch.
6. Lua replays fixed input.
7. Lua records trace and metrics.
8. `score_result.py` creates `score.json`.
9. `make_report.py` creates `current_report.md`.
10. Codex reads the result and decides the next step.

The long-term goal is for Codex to complete one full attempt by running only:

```bash
python scripts/run_attempt.py
```

---

## Required Workflow for Every Attempt

For every patch attempt:

1. Write the hypothesis to `notes/hypotheses.md`.
2. Create a new patch file under `patches/candidates/`.
3. Use only one main patch idea per attempt.
4. Record the target address, original value, and patched value.
5. Activate the patch by copying or referencing it in `patches/active/r4_current_patch.lua`.
6. Run `python scripts/run_attempt.py`.
7. Read `traces/current/score.json`.
8. Read `reports/current_report.md`.
9. Decide the result.
10. Append the attempt to `notes/patch_log.md`.
11. If it failed, explain why before making another attempt.

---

## Patch Log Format

Every patch attempt must include:

```text
Attempt number:
Date/time:
Patch file:
Target address:
Original value:
Patched value:
Hypothesis:
Expected effect:
Test profile:
Result:
Score summary:
Failure reason:
Next action:
```

---

## Scoring Priority

Always prioritize correctness over FPS.

A result with more frames but wrong game speed is a failure.

Priority order:

1. Emulation speed must be 100%.
2. Fast-forward must be off.
3. Game speed must match baseline.
4. Car distance/speed must match baseline.
5. Unique frames should increase.
6. Game must not crash.
7. Input must work.

Do not accept a result just because it looks smooth.

---

## Valid Results

Use only these result names:

```text
SUCCESS_CANDIDATE
PARTIAL
NEEDS_ADDRESS_WATCHES
FAIL_DOUBLE_SPEED
FAIL_EMULATION_SPEED
FAIL_CRASH
FAIL_INPUT
FAIL_NO_FRAME_INCREASE
FAIL_BAD_TIMING
FAIL_UNKNOWN
```

---

## Expected score.json Fields

`traces/current/score.json` should contain at least:

```json
{
  "result": "FAIL_UNKNOWN",
  "cpu_clock_percent": 200,
  "emulation_speed_percent": 100,
  "fast_forward": false,
  "game_time_ratio_vs_cpu100": 1.0,
  "car_distance_ratio_vs_cpu100": 1.0,
  "unique_frame_ratio_vs_cpu100": 1.0,
  "crashed": false,
  "input_worked": true,
  "reasons": []
}
```

---

## Strategy

Do not randomly patch addresses.

Use this order:

1. Establish `baseline_cpu100`.
2. Establish `baseline_cpu200_no_patch`.
3. Establish `known_fail_cpu200_double_speed`.
4. Verify that `score_result.py` correctly rejects double speed.
5. Identify main loop.
6. Identify VBlank wait logic.
7. Identify frame counter.
8. Identify render skip logic.
9. Identify game timer.
10. Identify physics/car movement step.
11. Try small reversible patches.
12. If render becomes 60fps but game speed doubles, search for timing correction.
13. Only after reversible patches work, consider permanent patch formats.

---

## What to Search For

Look for logic similar to:

```text
frame_counter & 1
VSync called twice
render called every other VBlank
update and render tied together
game timer increment per update
car position integration per update
```

Likely MIPS patterns:

```text
andi reg, reg, 1
beq / bne around frame counter checks
addiu frame_counter, frame_counter, 1
jal VSync
jal DrawSync
branches that skip rendering or simulation
```

---

## If 60fps Causes Double Speed

If a patch increases unique frames but also doubles game speed, do not call it success.

Instead, classify it as:

```text
FAIL_DOUBLE_SPEED
```

Then investigate:

- game timer increment
- physics delta
- car position integration
- acceleration step
- animation step
- camera update step
- opponent AI update step
- race progression timer

Goal:

```text
Render frequency: 60fps
Game simulation speed: 1x
Timer speed: 1x
Car speed: 1x
```

---

## What Not To Do

Do not do any of the following:

- Do not edit the ROM directly.
- Do not edit the BIOS.
- Do not use emulation speed 200%.
- Do not use fast-forward.
- Do not declare success from FPS display.
- Do not patch many unrelated addresses at once.
- Do not skip logging.
- Do not ignore `FAIL_DOUBLE_SPEED`.
- Do not use guessed addresses without evidence.
- Do not change regions in the middle of analysis.
- Do not mix addresses from different game versions.

---

## First Task

Before attempting any real 60fps patch, complete the testing loop.

The first goal is:

```text
Codex runs or assists with run_attempt.py
↓
metrics.json is produced
↓
score_result.py creates score.json
↓
CPU 200% double-speed cases become FAIL_DOUBLE_SPEED
↓
SUCCESS_CANDIDATE is only possible when game speed stays normal
```

Do not begin ROM analysis until this is working.

---

## Current Top Priority

The current priority is:

1. Confirm folder structure.
2. Confirm config files.
3. Implement or fix `scripts/score_result.py`.
4. Implement or stub `scripts/run_attempt.py`.
5. Implement semi-automatic PCSX-Redux trace flow.
6. Create sample `metrics.json` files.
7. Confirm double-speed is rejected.
8. Confirm success-candidate sample is accepted.
9. Only then begin actual R4 trace analysis.

---

## Final Rule

The project is successful only when the score system can distinguish these two cases:

```text
Bad:
CPU 200%, unique frames 2x, game speed 2x

Good:
CPU 200%, unique frames 2x, game speed 1x
```

If the system cannot distinguish these, do not proceed to patch research.
