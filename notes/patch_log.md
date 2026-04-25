# Patch Log

## Setup-001

Attempt number: setup-001
Date/time: 2026-04-25T20:09:36+09:00
Patch file: patches/active/r4_current_patch.lua
Target address: none
Original value: none
Patched value: none
Hypothesis: Build the semi-automatic PCSX-Redux scoring loop before any real R4 patch research.
Expected effect: Dummy CPU 200% double-speed metrics must become FAIL_DOUBLE_SPEED, while dummy render-2x/game-1x metrics must become SUCCESS_CANDIDATE.
Test profile: current_cpu200_patch dummy metrics and dummy_success_cpu200_render60_game1x metrics
Result: PASS_FOR_LOOP_SETUP
Score summary: current dummy result FAIL_DOUBLE_SPEED; success dummy result SUCCESS_CANDIDATE.
Failure reason: Current dummy intentionally represents game-time and car-distance 2x failure.
Next action: Run PCSX-Redux manually, load the game and race_start state, then execute dofile("lua/r4_trace.lua") to replace dummy metrics with real trace metrics.

## Setup-002

Attempt number: setup-002
Date/time: 2026-04-25
Patch file: none
Target address: none
Original value: none
Patched value: none
Hypothesis: PCSX-Redux may run with a working directory different from the repository root, so helper Lua files must be loaded relative to r4_trace.lua itself.
Expected effect: `dofile("/Volumes/Hanye_1TB/r4-60fps-lab/lua/r4_trace.lua")` loads `r4_apply_patch.lua`, `r4_input_replay.lua`, and `r4_exit_after.lua` from the same `lua/` directory.
Test profile: semi_auto_trace_loop
Result: PATH_FIX_APPLIED
Score summary: not applicable
Failure reason: Previous relative helper paths depended on PCSX-Redux's working directory.
Next action: Retry the absolute `dofile(...)` command in PCSX-Redux Lua Console.

## Setup-003

Attempt number: setup-003
Date/time: 2026-04-25T21:13:43+09:00
Patch file: none
Target address: none
Original value: none
Patched value: none
Hypothesis: A VSync-only trace must not be scored as success or double-speed failure until game-time and car-position watches exist.
Expected effect: Metrics with `measurement_status: address_watches_not_configured` produce `NEEDS_ADDRESS_WATCHES`.
Test profile: current_cpu200_patch semi-auto VSync trace
Result: NEEDS_ADDRESS_WATCHES
Score summary: VSync trace succeeded, but game-time, car-distance, and unique-frame metrics are not configured.
Failure reason: Not a patch failure; the measurement loop needs address watches before speed scoring.
Next action: Identify candidate RAM watches for `game_timer`, `car_x`, `car_y`, `car_z`, and `car_speed`.
