-- Enter-select mode: Space commits the typed Latin letters plus a space.
-- Pure logic only: no io, os, require or network.
local kAccepted, kNoop = 1, 2

return function(key, env)
  local ctx = env.engine.context
  -- plain Space or Space with Caps Lock only: no other modifier, never a release
  local repr = key:repr()
  if (repr ~= "space" and repr ~= "Lock+space") or not ctx:is_composing() then
    return kNoop
  end
  env.engine:commit_text(ctx.input .. " ")
  ctx:clear()
  return kAccepted
end
