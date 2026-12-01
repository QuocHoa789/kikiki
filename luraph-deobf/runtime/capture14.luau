-- Local adapter for the unmodified upstream envlog runtime's plugin interface.
local host = ...
local E, CHAIN, R, CFG = host.E, host.CHAIN, host.R, host.CFG
if E.__SPIN then E.__SPIN.step = CFG.spin_step or 65536 end
E.__LPH_SEEN = {}
E.__LPH_T = { n = 0, N = CFG.trace_limit or 20000 }
local count = 0
if E.__SPIN then
    local original, began = E.__SPIN.f, R.clock()
    local warmup = CFG.warmup_budget or math.min(3, (CFG.time_budget or 20) / 2)
    E.__SPIN.f = function()
        -- Deserializing a 14.9 buffer can legitimately make no API calls.
        if count == 0 and R.clock() - began < warmup then
            E.__SPIN.n = 0
            return
        end
        original()
    end
end
E.__LPH_CAPTURE = function(opcodes, scope)
    count += 1
    E.__LPH_SEEN[opcodes] = count
    scope.__seq = count
    E.__PID[scope] = count
    E.__PA[scope] = scope
end
CHAIN.endHooks = CHAIN.endHooks or {}
table.insert(CHAIN.endHooks, function()
    local trace, parts = E.__LPH_T, {}
    for i = 1, math.min(trace.n, trace.N) do
        local row = trace[i]
        if type(row[1]) == "number" and type(row[2]) == "number" and type(row[3]) == "number" then
            parts[#parts + 1] = string.format("[%d,%d,%d]", row[1], row[2], row[3])
        end
    end
    return string.format('\0LPH_TRACE {"total":%d,"captured":%d,"protos":%d,"entries":[%s]}',
        trace.n, #parts, count, table.concat(parts, ","))
end)
