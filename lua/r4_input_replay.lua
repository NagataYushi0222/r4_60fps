-- Fixed-input replay scaffold for PCSX-Redux.

local M = {
  enabled = true,
  schedule = {
    { start_vblank = 1, end_vblank = 600, buttons = { "CROSS" } },
  },
}

local function button_mask(buttons)
  if not (PCSX and PCSX.CONSTS and PCSX.CONSTS.PAD and PCSX.CONSTS.PAD.BUTTON) then
    return nil
  end
  local bit = require("bit")
  local mask = 0
  for _, name in ipairs(buttons) do
    local value = PCSX.CONSTS.PAD.BUTTON[name]
    if value then
      mask = bit.bor(mask, value)
    end
  end
  return mask
end

local function pad1()
  if not (PCSX and PCSX.SIO0 and PCSX.SIO0.slots) then
    return nil
  end
  local slot = PCSX.SIO0.slots[1]
  if not (slot and slot.pads) then
    return nil
  end
  return slot.pads[1]
end

function M.buttons_for_vblank(vblank)
  for _, step in ipairs(M.schedule) do
    if vblank >= step.start_vblank and vblank <= step.end_vblank then
      return step.buttons
    end
  end
  return {}
end

function M.apply_buttons(buttons)
  local pad = pad1()
  if not (pad and pad.setOverride) then
    return false
  end
  local mask = button_mask(buttons)
  if not mask then
    return false
  end
  pad.setOverride(mask)
  return true
end

function M.on_vsync(vblank)
  if not M.enabled then
    return
  end
  M.apply_buttons(M.buttons_for_vblank(vblank))
end

function M.start()
  M.enabled = true
  print("r4_input_replay.lua: fixed input enabled")
end

function M.stop()
  M.enabled = false
  M.apply_buttons({})
  print("r4_input_replay.lua: fixed input stopped")
end

_G.R4_INPUT_REPLAY = M
return M
