local ops = {0, 1, 2}
local X, Y = {1, 2, 3}, {4, 5, 6}
local K = setmetatable({[1] = "hello"}, {
    __index = function(_, index) return "decoded-" .. index end,
})
local pc = 1
while true do
    local op = ops[pc];
    if op == 0 then
        print(K[pc])
    elseif op == 1 then
        local value = X[pc] + Y[pc]
    else
        break
    end
    pc += 1
end
