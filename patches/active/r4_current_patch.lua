-- Active patch placeholder.
-- This is intentionally a no-op: no ROM/BIOs edits and no memory writes.

local patch = {
  name = "no_active_patch",
  description = "No-op placeholder until the scoring loop is validated.",
}

function patch.apply(_context)
  return {
    applied = false,
    reason = "No active patch is configured.",
  }
end

return patch
