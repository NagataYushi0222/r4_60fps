-- Semi-automatic PCSX-Redux trace scaffold for R4.
-- Run from the PCSX-Redux Lua Console with:
--   dofile("lua/r4_trace.lua")
-- or:
--   dofile("/Volumes/Hanye_1TB/r4-60fps-lab/lua/r4_trace.lua")

local function script_path()
  local source = debug.getinfo(1, "S").source or ""
  if source:sub(1, 1) == "@" then
    return source:sub(2)
  end
  return "lua/r4_trace.lua"
end

local function dirname(path)
  return path:match("^(.*)[/\\][^/\\]+$") or "."
end

local function join_path(left, right)
  if left == "" or left == "." then
    return right
  end
  if left:sub(-1) == "/" then
    return left .. right
  end
  return left .. "/" .. right
end

local trace_path = script_path()
local lua_dir = dirname(trace_path)
local project_root = dirname(lua_dir)

_G.R4_LAB_ROOT = project_root
_G.R4_LUA_DIR = lua_dir

local trace = {
  schema_version = 1,
  profile = "current_cpu200_patch",
  sample_type = "pcsx_redux_semi_auto",
  cpu_clock_percent = 200,
  emulation_speed_percent = 100,
  fast_forward = false,
  target_vblanks = 600,
  vblank_count = 0,
  expected_psx_seconds = 0,
  gpu_render_updates_status = "not_configured",
  unique_frames = nil,
  crashed = false,
  input_worked = true,
  measurement_status = "address_watches_not_configured",
  notes = "No R4 game-time or car-position addresses are configured yet.",
  project_root = project_root,
  lua_dir = lua_dir,
}

local output_path = join_path(project_root, "traces/current/metrics.json")
local listeners = {}
_G.R4_TRACE = _G.R4_TRACE or {}
_G.R4_TRACE.listeners = listeners
_G.R4_TRACE.metrics = trace
_G.R4_TRACE.project_root = project_root
_G.R4_TRACE.lua_dir = lua_dir

local function encode_json(value)
  local value_type = type(value)
  if value_type == "nil" then
    return "null"
  elseif value_type == "number" then
    return tostring(value)
  elseif value_type == "boolean" then
    return value and "true" or "false"
  elseif value_type == "string" then
    local escaped = value:gsub("\\", "\\\\"):gsub('"', '\\"'):gsub("\n", "\\n")
    return '"' .. escaped .. '"'
  elseif value_type == "table" then
    local is_array = true
    local count = 0
    for key, _ in pairs(value) do
      count = count + 1
      if type(key) ~= "number" then
        is_array = false
      end
    end
    local parts = {}
    if is_array then
      for index = 1, count do
        table.insert(parts, encode_json(value[index]))
      end
      return "[" .. table.concat(parts, ",") .. "]"
    end
    for key, item in pairs(value) do
      if item ~= nil then
        table.insert(parts, encode_json(tostring(key)) .. ":" .. encode_json(item))
      end
    end
    return "{" .. table.concat(parts, ",") .. "}"
  end
  return encode_json(tostring(value))
end

local function write_metrics()
  local handle, err = io.open(output_path, "w")
  if not handle then
    print("r4_trace.lua: failed to open " .. output_path .. ": " .. tostring(err))
    return
  end
  handle:write(encode_json(trace))
  handle:write("\n")
  handle:close()
  print("r4_trace.lua: wrote " .. output_path)
end

local function load_module(path)
  local ok, module_or_error = pcall(dofile, path)
  if not ok then
    print("r4_trace.lua: optional module failed: " .. path .. ": " .. tostring(module_or_error))
    return nil
  end
  return module_or_error
end

local apply_patch = load_module(join_path(lua_dir, "r4_apply_patch.lua"))
local input_replay = load_module(join_path(lua_dir, "r4_input_replay.lua"))
local exit_after = load_module(join_path(lua_dir, "r4_exit_after.lua"))

if apply_patch and apply_patch.apply then
  apply_patch.apply()
end
if input_replay and input_replay.start then
  input_replay.start()
end

local script_loaded_at = os.clock()
local first_vblank_at = nil
local finished = false
trace.script_loaded_at_os_clock = script_loaded_at

local function finish()
  if finished then
    return
  end
  finished = true
  trace.finished_at_os_clock = os.clock()
  trace.expected_psx_seconds = trace.vblank_count / 60
  if first_vblank_at then
    trace.duration_real_seconds = trace.finished_at_os_clock - first_vblank_at
  else
    trace.duration_real_seconds = 0
  end
  if input_replay and input_replay.stop then
    input_replay.stop()
  end
  write_metrics()
  if exit_after and exit_after.finish then
    exit_after.finish(0)
  elseif PCSX and PCSX.pauseEmulator then
    PCSX.pauseEmulator()
  end
end

local function on_vsync()
  if finished then
    return
  end
  if not first_vblank_at then
    first_vblank_at = os.clock()
    trace.first_vblank_at_os_clock = first_vblank_at
  end
  trace.vblank_count = trace.vblank_count + 1
  trace.expected_psx_seconds = trace.vblank_count / 60
  if input_replay and input_replay.on_vsync then
    input_replay.on_vsync(trace.vblank_count)
  end
  if exit_after and exit_after.should_exit and exit_after.should_exit(trace.vblank_count) then
    finish()
  elseif trace.vblank_count >= trace.target_vblanks then
    finish()
  end
end

if PCSX and PCSX.Events and PCSX.Events.createEventListener then
  listeners.vsync = PCSX.Events.createEventListener("GPU::Vsync", on_vsync)
  print("r4_trace.lua: listening for GPU::Vsync")
  if PCSX.resumeEmulator then
    PCSX.resumeEmulator()
  end
else
  trace.crashed = false
  trace.input_worked = false
  trace.measurement_status = "not_running_inside_pcsx_redux"
  write_metrics()
end

return _G.R4_TRACE
