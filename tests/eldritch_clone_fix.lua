-- Run with Lua 5.1 / LuaJIT: luajit tests/eldritch_clone_fix.lua
local callbackPath = (arg and arg[1]) or 'ArtisansKitpack/eeex/M_EKCF.lua'
local env = {
    EEex_Resource_KitIDSToSymbol = function(kit)
        return ({[0x402A] = 'C0EK', [0x402B] = 'C0EK_SORC',
                 [0x4000] = 'TRUECLASS'})[kit]
    end,
    EEex_Utility_IterateCPtrList = function(list, fn)
        for _, effect in ipairs(list) do fn(effect) end
    end,
}
setmetatable(env, {__index = _G})
local chunk
if setfenv then
    chunk = assert(loadfile(callbackPath)); setfenv(chunk, env)
else
    chunk = assert(loadfile(callbackPath, 't', env))
end
chunk()
local function res(text) return {get = function() return text end} end
local function fixture(o)
    local kit = o.kit or 0x402B
    local restriction = {
        m_effectId = o.op or 177, m_durationType = o.timing or 2,
        m_effectAmount = o.amount or 0, m_dWFlags = o.flags or 2,
        m_sourceType = o.sourceType or 2, m_done = o.done or 0,
        m_res = res(o.restriction or 'C0ARCAS2'),
    }
    local other = {m_effectId = 145, m_durationType = 2, m_effectAmount = 0,
        m_dWFlags = 0, m_sourceType = 2, m_done = 0, m_res = res('OTHER')}
    local actor = {m_id = 1,
        m_baseStats = {m_mageSpecUpperWord = math.floor(kit / 65536),
                       m_mageSpecialization = kit % 65536},
        m_timedEffectList = {}, m_equipedEffectList = {restriction, other}}
    if o.image ~= false then
        actor.m_timedEffectList[#actor.m_timedEffectList + 1] = {
            m_effectId = 237, m_dWFlags = o.imageType or 2, m_done = 0}
    end
    if o.protected ~= false then
        actor.m_timedEffectList[#actor.m_timedEffectList + 1] = {
            m_effectId = 318, m_durationType = o.protectionTiming or 9,
            m_effectAmount = o.condition or 0, m_dWFlags = o.protectionFlags or 0,
            m_done = o.protectionDone or 0,
            m_res = res(o.protection or 'C0ARCAS2')}
    end
    if o.noBase then actor.m_baseStats = nil end
    return actor, restriction, other
end
local cases = {
    {'Project Image', {}, 1},
    {'Simulacrum', {imageType = 3}, 1},
    {'Fighter/Mage kit', {kit = 0x402A}, 1},
    {'ordinary caster', {kit = 0x4000}, 0},
    {'unknown kit', {kit = 0x4FFF}, 0},
    {'full kit word', {kit = 0x1402B}, 0},
    {'original actor', {image = false}, 0},
    {'Mislead', {imageType = 1}, 0},
    {'missing exemption', {protected = false}, 0},
    {'different exemption', {protection = 'C0ARCAS1'}, 0},
    {'matching light armour', {protection = 'C0ARCAS1', restriction = 'C0ARCAS1'}, 1},
    {'other resource', {restriction = 'OTHER'}, 0},
    {'direct casting disable', {op = 145}, 0},
    {'spell source', {sourceType = 1}, 0},
    {'non-equipped timing', {timing = 9}, 0},
    {'conditional restriction', {amount = 1}, 0},
    {'other restriction type', {flags = 9}, 0},
    {'already expired restriction', {done = 1}, 1},
    {'temporary exemption', {protectionTiming = 0}, 0},
    {'conditional exemption', {condition = 1}, 0},
    {'other exemption type', {protectionFlags = 1}, 0},
    {'expired exemption', {protectionDone = 1}, 0},
    {'case insensitive restriction', {restriction = 'c0arcas2'}, 1},
    {'case insensitive exemption', {protection = 'c0arcas2'}, 1},
    {'missing base stats', {noBase = true}, 0},
}
for _, case in ipairs(cases) do
    local actor, effect, other = fixture(case[2])
    local timedCount = #actor.m_timedEffectList
    env.EKCLNFIX({}, actor)
    assert(effect.m_done == case[3], case[1])
    env.EKCLNFIX({}, actor)
    assert(effect.m_done == case[3], case[1] .. ' second invocation')
    assert(other.m_done == 0, case[1] .. ' unrelated casting disable')
    assert(#actor.m_timedEffectList == timedCount and #actor.m_equipedEffectList == 2,
           case[1] .. ' effect lists changed')
    for _, timed in ipairs(actor.m_timedEffectList) do
        assert(timed.m_done == (timed.m_effectId == 318 and (case[2].protectionDone or 0) or 0),
               case[1] .. ' timed effect changed')
    end
end
env.EKCLNFIX({}, nil)
print('PASS: ' .. #cases .. ' Lua guard cases, repeated calls and nil sprite')
