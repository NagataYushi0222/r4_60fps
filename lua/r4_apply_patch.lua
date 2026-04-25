-- Loads the active reversible memory patch, if one exists.
-- This file must never edit ROM or BIOS files on disk.

local M = {}

local function join_path(left, right)
  if not left or left == "" or left == "." then
    return right
  end
  if left:sub(-1) == "/" then
    return left .. right
  end
  return left .. "/" .. right
end

local active_patch_path = join_path(
  _G.R4_LAB_ROOT or ".",
  "patches/active/r4_current_patch.lua"
)

function M.apply()
  local handle = io.open(active_patch_path, "r")
  if not handle then
    print("r4_apply_patch.lua: no active patch file found: " .. active_patch_path)
    return false
  end
  handle:close()

  local ok, patch_or_error = pcall(dofile, active_patch_path)
  if not ok then
    print("r4_apply_patch.lua: failed to load active patch: " .. tostring(patch_or_error))
    return false
  end

  local patch = patch_or_error or _G.R4_CURRENT_PATCH
  if type(patch) == "table" and type(patch.apply) == "function" then
    local context = {
      mem = PCSX and PCSX.getMemPtr and PCSX.getMemPtr() or nil,
      pc = PCSX,
    }
    local applied, result = pcall(patch.apply, context)
    if not applied then
      print("r4_apply_patch.lua: active patch failed: " .. tostring(result))
      return false
    end
    print("r4_apply_patch.lua: active patch applied")
    return true
  end

  print("r4_apply_patch.lua: active patch has no apply() function")
  return false
end

_G.R4_APPLY_PATCH = M
return M
