-- Enter-select mode: Space commits what is already chosen plus the typed Latin
-- letters not yet chosen, then a space.
-- Pure logic only: no io, os, require or network.
local kAccepted, kNoop = 1, 2

return function(key, env)
  local ctx = env.engine.context
  -- plain Space or Space with Caps Lock only: no other modifier, never a release
  local repr = key:repr()
  if (repr ~= "space" and repr ~= "Lock+space") or not ctx:is_composing() then
    return kNoop
  end
  -- drop the open (unchosen) segments so they commit as raw letters, keeping any
  -- candidate the user already confirmed (e.g. ສະບາຍ chosen from sabaidi)
  ctx:clear_non_confirmed_composition()
  ctx:commit()
  env.engine:commit_text(" ")
  return kAccepted
end
