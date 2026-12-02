local function run(...)
    local args = table.pack(...)
    local stack, shared = {}, 0
    local ops = {0, 1, 2, 3, 4}
    local operand = {3, 2, 5, 0, 0}
    local pc = 1
    while true do
        local op = ops[pc];
        if op == 0 then
            stack[1], stack[2], stack[3] = args[1], args[2], args[3]
        elseif op == 1 then
            local shared = 999
            stack[4] = function() return shared end
        elseif op == 2 then
            for i = 1, operand[pc] do
                if i == 2 then continue end
                if i > 4 then break end
                shared += i
            end
        elseif op == 3 then
            stack[5] = stack[4]()
            ops[pc + 1] = 10
        elseif op == 10 then
            return nil, stack[1], stack[2], stack[3], stack[5], shared
        else
            error('unexpected opcode')
        end
        pc += 1;
    end
end
local results = table.pack(run(nil, false, 'last'))
assert(results.n == 6 and results[1] == nil and results[2] == nil)
assert(results[3] == false and results[4] == 'last')
assert(results[5] == 999 and results[6] == 8)
print('NATIVE_VM_OK')
