-- Recovered helper subset; keys are captured constructor-call numbers.
-- Supply the original live mutable capture views. Full initialization and
-- main-program source remain unrecovered.
local factories = {}

factories[2] = function(captures)
    return function(_, value)
        captures[1] += 1
        captures[2][captures[1]] = value % 256
    end
end

factories[3] = function(captures)
    return function(value, count)
        for _ = 1, count do
            local byte = value % 256
            value = (value - byte) / 256
            captures[1] += 1
            captures[2][captures[1]] = byte
        end
    end
end

factories[7] = function(captures)
    return function()
        captures[1](461986686, 4)
        captures[2] = 140456862
        captures[3]()
    end
end

factories[12] = function(captures)
    return function() end
end

factories[15] = function(captures)
    return function()
        captures[1] = (526781 * captures[1] + 72760469) % 268435456
        captures[2] = (captures[2] + 139767378) % 268435456
    end
end

factories[16] = function(captures)
    return function()
        captures[1] = captures[1] - captures[1] % 2 + 1
        captures[2] = (167331 * captures[2] + 152979105) % 268435456
        captures[2] = (941747 * captures[2] + 254649481) % 268435456
    end
end

factories[22] = function(captures)
    return function() end
end

factories[24] = function(captures)
    return function()
        captures[1] = true
    end
end

factories[25] = function(captures)
    return function()
        -- Preserve the original single result, including a nil first result.
        local result = captures[1](captures[2])
        return result
    end
end

factories[26] = function(captures)
    return function()
        captures[1].Parent = captures[2]
    end
end

factories[28] = function(captures)
    return function(value)
        captures[1] = value
        captures[2] += 1
    end
end

local additions = (function()
-- Readable additions. Constructor numbers and capture order match round 15.
local additions = {}

additions[8] = function(captures)
    return function(first, second)
        if not captures[2][not first] and first == nil then
            return not captures[2][not second] and second == nil
        end
        captures[1][first] = true
        local value = captures[1][second]
        captures[1][first] = nil
        return value
    end
end

additions[11] = function(captures)
    return function(iterator, context, destination)
        for key in iterator do
            destination[captures[1](key, context, 405482156)] = nil
        end
        for _ in destination do
            captures[2](461986686, 4)
            captures[3] = 140456862
            captures[4]()
        end
    end
end

additions[19] = function(captures)
    return function()
        coroutine.yield(captures[1])
        coroutine.yield(captures[2])
        captures[3](461986686, 4)
        captures[4] = 140456862
        captures[5]()
    end
end

additions[20] = function(captures)
    return function()
        captures[1] = coroutine.running()
        captures[2](0)
        captures[3] = true
        captures[4](461986686, 4)
        captures[5] = 140456862
        captures[6]()
    end
end

additions[21] = function(captures)
    return function()
        coroutine.yield()
        captures[1](461986686, 4)
        captures[2] = 140456862
        captures[3]()
    end
end

additions[34] = function(captures)
    return function(value, first, third, fourth)
        if not captures[2][not value] then
            return nil
        end
        local result = captures[1](first, value, third, fourth)
        return result
    end
end

additions[41] = function()
    return function()
        if getgenv then
            local environment = getgenv()
            if type(environment) == 'table' then
                local guard = rawget(environment, '__maru_exec_guard_bfnmpc_v1')
                if type(guard) == 'table' and rawget(guard, 'phase') == 'auth'
                    and rawget(guard, 'owner') == coroutine.running() then
                    rawset(environment, '__maru_exec_guard_bfnmpc_v1', nil)
                end
            end
        end
    end
end

return additions

end)()
for number, factory in additions do factories[number] = factory end

factories[10] = function()
-- Reconstructed constructor 10: FNV-1a over string bytes, followed by a fixed XOR.
-- Split multiplication keeps every intermediate integer exactly representable.
return function(text)
    local hash = 2166136261
    for index = 1, #text do
        hash = bit32.bxor(hash, string.byte(text, index))
        local low = hash % 65536
        local high = (hash - low) / 65536
        hash = (low * 403 + ((high * 403 + low * 256) % 65536) * 65536) % 4294967296
    end
    return bit32.bxor(hash, 360552541)
end

end

factories[39] = function()
return function(message)
    game:GetService("Players").LocalPlayer:Kick(message)
end

end

factories[40] = function()
return function(message)
    local promptGui = game:GetService("CoreGui"):FindFirstChild("RobloxPromptGui")
    if not promptGui then return end

    local overlay = promptGui:FindFirstChild("promptOverlay")
    if not overlay then return end

    local prompt = overlay:FindFirstChild("ErrorPrompt")
    if not prompt then return end

    local titleFrame = prompt:FindFirstChild("TitleFrame")
    if titleFrame then
        local title = titleFrame:FindFirstChild("ErrorTitle")
        if title then title.Text = "Whitelist Alert" end
    end

    local messageArea = prompt:FindFirstChild("MessageArea")
    if not messageArea then return end

    local errorFrame = messageArea:FindFirstChild("ErrorFrame")
    if not errorFrame then return end

    local errorMessage = errorFrame:FindFirstChild("ErrorMessage")
    if errorMessage then errorMessage.Text = message end
end

end

return factories
