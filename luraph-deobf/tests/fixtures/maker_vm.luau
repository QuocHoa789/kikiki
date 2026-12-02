local function make(proto, upvalues)
    local ops, X, Y = proto[1], proto[2], proto[3]
    local fn = function(...)
        local pc = 1
        while true do
            local op = ops[pc];
            if op == 0 then
                print(upvalues[0][1] + X[pc] + Y[pc])
            else
                return upvalues[0][1], ...
            end
            pc += 1
        end
    end
    return fn
end

local proto = {{0, 1}, {2, 0}, {3, 0}}
local first = make(proto, {[0] = {7}})
local second = make(proto, {[0] = {11}})
local never = make({{1}, {0}, {0}}, {[0] = {99}})
local a, b, c = first(false, nil)
local d = second()
assert(a == 7 and b == false and c == nil and d == 11)
