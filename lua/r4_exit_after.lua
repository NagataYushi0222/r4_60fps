-- Stops the semi-automatic trace after a fixed number of VBlanks.

local M = {
  target_vblanks = 600,
  quit_when_done = false,
}

function M.should_exit(vblank_count)
  return vblank_count >= M.target_vblanks
end

function M.finish(code)
  print("r4_exit_after.lua: trace complete")
  if PCSX and M.quit_when_done and PCSX.quit then
    PCSX.quit(code or 0)
  elseif PCSX and PCSX.pauseEmulator then
    PCSX.pauseEmulator()
  end
end

_G.R4_EXIT_AFTER = M
return M
