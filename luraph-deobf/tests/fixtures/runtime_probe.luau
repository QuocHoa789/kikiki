local t = {1, 2}
local function f(x)
    while x < 2 do
        x += 1
    end
    return x
end
for _, value in t do
    f(value)
end
repeat
    t[1] += 1
until t[1] > 2
return f(0)
