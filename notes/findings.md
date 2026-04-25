# Findings

## 2026-04-25: PCSX-Redux Semi-Auto VSync Trace

- `dofile("/Volumes/Hanye_1TB/r4-60fps-lab/lua/r4_trace.lua")` produced `traces/current/metrics.json`.
- `GPU::Vsync` counting works; observed output included about 600 VBlanks.
- Speed scoring is not possible yet because address watches for game-time and player-car position are not configured.
- `duration_real_seconds` from this first run is not trusted because it may include pause/configuration time after Lua load.
- `gpu_render_updates` is not a real unique-frame metric yet; actual render/update detection still needs a separate watch or trace source.
- Next target: prepare and then identify candidate watches for `game_timer`, `car_x`, `car_y`, `car_z`, and `car_speed`.
