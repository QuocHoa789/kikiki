-- Local adapter for the unmodified upstream envlog runtime's plugin interface.
local host = ...
local E, CHAIN, R, CFG = host.E, host.CHAIN, host.R, host.CFG
if E.__SPIN then E.__SPIN.step = CFG.spin_step or 65536 end
E.__LPH_SEEN = R.setmetatable({}, {__mode = 'k'})
E.__LPH_T = { n = 0, N = CFG.trace_limit or 20000 }
local count = 0
local protoLimit, closureLimit = CFG.prototype_limit or 128, CFG.closure_limit or 512
local protoDropped, closureTotal, closureCaptured = 0, 0, 0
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
    if R.rawget(E.__LPH_SEEN, opcodes) then return end
    if count >= protoLimit then
        protoDropped += 1
        E.__LPH_SEEN[opcodes] = 0
        return
    end
    count += 1
    E.__LPH_SEEN[opcodes] = count
    scope.__seq = count
    scope.__kind = 'dispatch'
    E.__PID[scope] = count
    E.__PA[scope] = scope
end
E.__LPH_MAKER = function(fn, proto, scope, opcodes, upvalues, upvaluesKnown)
    if not CFG.capture_makers then return end
    if R.type(fn) ~= 'function' or R.type(proto) ~= 'table' or R.type(opcodes) ~= 'table' then
        R.error('invalid VM closure capture', 0)
    end
    closureTotal += 1
    if not R.rawget(E.__PID, proto) then
        if count >= protoLimit then
            protoDropped += 1
            E.__LPH_SEEN[opcodes] = 0
            return
        end
        count += 1
        E.__PID[proto] = count
    end
    local id = E.__PID[proto]
    scope.__seq = id
    scope.__kind = 'maker'
    E.__PF[fn] = proto
    E.__LPH_SEEN[opcodes] = id
    -- __PA's own __newindex snapshots the original arrays before execution.
    local captured = R.rawget(E.__PA, proto)
    local record
    if closureCaptured < closureLimit then
        closureCaptured += 1
        record = {fn, upvalues, upvaluesKnown}
    end
    if not captured then
        scope.__closures = record and {record} or {}
        E.__PK[proto] = fn
        E.__PA[proto] = scope
        return
    end
    -- Repeated closures share a proto but may close over different cells. Keep
    -- every function and the actual upvalue object, including key-zero cells.
    if record then R.insert(captured.__closures, record) end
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
    return string.format('\0LPH_TRACE {"total":%d,"captured":%d,"protos":%d,"entries":[%s],'
        .. '"closure_total":%d,"closure_captured":%d,"closure_limit":%d,'
        .. '"proto_dropped":%d,"prototype_limit":%d,"capture_truncated":%s}',
        trace.n, #parts, count, table.concat(parts, ","), closureTotal, closureCaptured, closureLimit,
        protoDropped, protoLimit, tostring(protoDropped > 0 or closureTotal > closureCaptured))
end)
