-- Partial source candidates with explicit closure bindings.
-- Supply shared mutable capture views; the main program remains missing.
local factories = {}
factories[2] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(arg1, r13)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r2 = 0
    while r2 <= 0 do
    	captures[1] += 1
    	captures[2][captures[1]] = r13 % 256
    	r2 = 1
    end
end

end

factories[3] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(arg1, arg2)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local state = 1
    local r25, r26, r8, r6, r3, r4_1, r7, r9, r5_1
    while true do
    	if state == 1 then
    		r25 = arg1
    		r26 = arg2
    		state = 2
    	elseif state == 2 then
    		r8 = 0
    		r6 = { 0, 1, nil, r6, r26 + 0 }
    		state = 3
    	elseif state == 3 then
    		if r8 <= 1 then
    			state = 8
    		else
    			state = 4
    		end
    	elseif state == 4 then
    		if r8 <= 2 then
    			state = 7
    		else
    			state = 5
    		end
    	elseif state == 5 then
    		if r8 <= 3 then
    			state = 6
    		else
    			state = 2
    		end
    	elseif state == 6 then
    		return
    	elseif state == 7 then
    		r6 = r6[4]
    		r8 = 3
    		state = 3
    	elseif state == 8 then
    		if r8 <= 0 then
    			state = 10
    		else
    			state = 9
    		end
    	elseif state == 9 then
    		local r3_1 = r25 % 256
    		r25 = (r25 - r3_1) / 256
    		captures[1] += 1
    		captures[2][captures[1]] = r3_1
    		r8 = 0
    		state = 3
    	elseif state == 10 then
    		local r4 = r6[2]
    		local r5 = r6[5]
    		r3 = r6[1] + r4
    		r4_1 = r4 <= 0
    		r7 = not r4_1
    		r9 = r3 >= r5
    		r5_1 = r3 <= r5
    		if r4_1 then
    			state = 12
    		else
    			state = 11
    		end
    	elseif state == 11 then
    		r9 = r4_1
    		if r7 then
    			state = 15
    		else
    			state = 13
    		end
    	elseif state == 12 then
    		if r7 then
    			state = 14
    		else
    			state = 13
    		end
    	elseif state == 13 then
    		r5_1 = r7
    		state = 14
    	elseif state == 14 then
    		if r9 then
    			state = 17
    		else
    			state = 15
    		end
    	elseif state == 15 then
    		r6[1] = r3
    		if r5_1 then
    			state = 18
    		else
    			state = 16
    		end
    	elseif state == 16 then
    		r8 = 2
    		state = 3
    	elseif state == 17 then
    		r6[1] = r3
    		state = 18
    	elseif state == 18 then
    		r8 = 1
    		r26 = r3
    		state = 3
    	end
    end
end

end

factories[7] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    captures[1](461986686, 4)
    captures[2] = 140456862
    captures[3]()
end

end

factories[8] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(r14, r15)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r2 = 9
    local r4
    while true do
    	if r2 <= 4 then
    		if r2 <= 1 then
    			if r2 <= 0 then
    				captures[1][r14] = true
    				local r5 = captures[1][r15]
    				captures[1][r14] = nil
    				r2 = 7
    				r14 = r5
    			else
    				local r5_1 = not captures[2][not r15]
    				if r5_1 then
    					r2 = 4
    				else
    					r2 = 3
    					r14 = r5_1
    				end
    			end
    		elseif r2 <= 2 then
    			r2 = r4 and 1 or 0
    		elseif r2 <= 3 then
    			r2 = r14 and 8 or 6
    		else
    			r14 = r15 == nil
    			r2 = 3
    		end
    		continue
    	end
    	if r2 <= 6 then
    		if r2 <= 5 then
    			r4 = r14 == nil
    			r2 = 2
    			continue
    		end
    		return false
    	end
    	if r2 <= 7 then
    		return r14
    	end
    	if r2 <= 8 then
    		break
    	end
    	local r8 = not captures[2][not r14]
    	if r8 then
    		r2 = 5
    	else
    		r2 = 2
    		r4 = r8
    	end
    end
    return true
end

end

factories[9] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(r13)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r3, exitTo11
    while true do
    	local r7, r4_1
    	if not captures[1][not r13] then
    		r7 = 7
    	else
    		r7 = 4
    		local exitTo = nil
    		while r7 <= 3 do
    			if r7 <= 1 then
    				if r7 <= 0 then
    					exitTo = 1
    					break
    				else
    					pcall(setmetatable, r13, nil)
    					r7 = 6
    				end
    			else
    				local exitTo2 = nil
    				while r7 <= 2 do
    					r4_1 = getmetatable(r13)
    					if not captures[5](nil, r4_1) then
    						r7 = 3
    					else
    						exitTo2 = 1
    						break
    					end
    				end
    				if exitTo2 == 1 then
    					r7 = 1
    				else
    					captures[2](461986686, 4)
    					captures[3] = 140456862
    					captures[4]()
    					r7 = 1
    				end
    			end
    		end
    		if exitTo == 1 then
    			continue
    		end
    	end
    	local exitTo5 = nil
    	local exitTo10 = nil
    	local r4, exitTo3, exitTo4
    	while true do
    		if r7 <= 5 then
    			if r7 <= 4 then
    				r4 = type(r13)
    				if not captures[5]("table", r4) then
    					r7 = 5
    				else
    					exitTo10 = 3
    					break
    				end
    			else
    				exitTo10 = 2
    				break
    			end
    		else
    			if not (r7 <= 6) then
    				captures[2](461986686, 4)
    				captures[3] = 140456862
    				captures[4]()
    				r7 = 4
    				exitTo3 = nil
    				while r7 <= 3 do
    					if r7 <= 1 then
    						if r7 <= 0 then
    							exitTo3 = 1
    							break
    						else
    							pcall(setmetatable, r13, nil)
    							r7 = 6
    						end
    					else
    						exitTo4 = nil
    						while r7 <= 2 do
    							r4_1 = getmetatable(r13)
    							if not captures[5](nil, r4_1) then
    								r7 = 3
    							else
    								exitTo4 = 1
    								break
    							end
    						end
    						if exitTo4 == 1 then
    							r7 = 1
    						else
    							captures[2](461986686, 4)
    							captures[3] = 140456862
    							captures[4]()
    							r7 = 1
    						end
    					end
    				end
    				if exitTo3 == 1 then
    					exitTo10 = 1
    					break
    				else
    					continue
    				end
    			end
    			break
    		end
    	end
    	if exitTo10 == 1 then
    		exitTo5 = 2
    	else
    		local r2, r2_1, exitTo12, exitTo14, exitTo13
    		if exitTo10 == 2 then
    			captures[2](461986686, 4)
    			captures[3] = 140456862
    			r2 = captures[4]
    			captures[4]()
    			r2_1 = type(r2) ~= "table"
    			r3 = 2
    			if r2_1 then
    				exitTo5 = 1
    			else
    				r7 = 4
    				exitTo12 = nil
    				while true do
    					exitTo3 = nil
    					while r7 <= 3 do
    						if r7 <= 1 then
    							if r7 <= 0 then
    								exitTo3 = 1
    								break
    							else
    								pcall(setmetatable, r13, nil)
    								r7 = 6
    							end
    						else
    							exitTo4 = nil
    							while r7 <= 2 do
    								r4_1 = getmetatable(r13)
    								if not captures[5](nil, r4_1) then
    									r7 = 3
    								else
    									exitTo4 = 1
    									break
    								end
    							end
    							if exitTo4 == 1 then
    								r7 = 1
    							else
    								captures[2](461986686, 4)
    								captures[3] = 140456862
    								captures[4]()
    								r7 = 1
    							end
    						end
    					end
    					if exitTo3 == 1 then
    						exitTo12 = 1
    						break
    					else
    						exitTo11 = nil
    						while true do
    							if r7 <= 5 then
    								if r7 <= 4 then
    									r4 = type(r13)
    									if not captures[5]("table", r4) then
    										r7 = 5
    									else
    										exitTo11 = 3
    										break
    									end
    								else
    									exitTo11 = 2
    									break
    								end
    							else
    								if not (r7 <= 6) then
    									captures[2](461986686, 4)
    									captures[3] = 140456862
    									captures[4]()
    									r7 = 4
    									exitTo3 = nil
    									while r7 <= 3 do
    										if r7 <= 1 then
    											if r7 <= 0 then
    												exitTo3 = 1
    												break
    											else
    												pcall(setmetatable, r13, nil)
    												r7 = 6
    											end
    										else
    											exitTo4 = nil
    											while r7 <= 2 do
    												r4_1 = getmetatable(r13)
    												if not captures[5](nil, r4_1) then
    													r7 = 3
    												else
    													exitTo4 = 1
    													break
    												end
    											end
    											if exitTo4 == 1 then
    												r7 = 1
    											else
    												captures[2](461986686, 4)
    												captures[3] = 140456862
    												captures[4]()
    												r7 = 1
    											end
    										end
    									end
    									if exitTo3 == 1 then
    										exitTo11 = 1
    										break
    									else
    										continue
    									end
    								end
    								break
    							end
    						end
    						if exitTo11 == 1 then
    							exitTo12 = 2
    							break
    						elseif exitTo11 == 2 then
    							captures[2](461986686, 4)
    							captures[3] = 140456862
    							r2 = captures[4]
    							captures[4]()
    							r2_1 = type(r2) ~= "table"
    							r3 = 2
    							if r2_1 then
    								exitTo12 = 3
    								break
    							else
    								r7 = 4
    								continue
    							end
    						end
    					end
    					break
    				end
    				if exitTo12 == 1 then
    					exitTo5 = 2
    				elseif exitTo12 == 2 then
    					exitTo5 = 2
    				elseif exitTo12 == 3 then
    					exitTo5 = 1
    				elseif exitTo11 == 3 then
    					r7 = 2
    					exitTo14 = nil
    					while true do
    						exitTo3 = nil
    						while r7 <= 3 do
    							if r7 <= 1 then
    								if r7 <= 0 then
    									exitTo3 = 1
    									break
    								else
    									pcall(setmetatable, r13, nil)
    									r7 = 6
    								end
    							else
    								exitTo4 = nil
    								while r7 <= 2 do
    									r4_1 = getmetatable(r13)
    									if not captures[5](nil, r4_1) then
    										r7 = 3
    									else
    										exitTo4 = 1
    										break
    									end
    								end
    								if exitTo4 == 1 then
    									r7 = 1
    								else
    									captures[2](461986686, 4)
    									captures[3] = 140456862
    									captures[4]()
    									r7 = 1
    								end
    							end
    						end
    						if exitTo3 == 1 then
    							exitTo14 = 1
    							break
    						else
    							exitTo13 = nil
    							while true do
    								if r7 <= 5 then
    									if r7 <= 4 then
    										r4 = type(r13)
    										if not captures[5]("table", r4) then
    											r7 = 5
    										else
    											exitTo13 = 3
    											break
    										end
    									else
    										exitTo13 = 2
    										break
    									end
    								else
    									if not (r7 <= 6) then
    										captures[2](461986686, 4)
    										captures[3] = 140456862
    										captures[4]()
    										r7 = 4
    										exitTo3 = nil
    										while r7 <= 3 do
    											if r7 <= 1 then
    												if r7 <= 0 then
    													exitTo3 = 1
    													break
    												else
    													pcall(setmetatable, r13, nil)
    													r7 = 6
    												end
    											else
    												exitTo4 = nil
    												while r7 <= 2 do
    													r4_1 = getmetatable(r13)
    													if not captures[5](nil, r4_1) then
    														r7 = 3
    													else
    														exitTo4 = 1
    														break
    													end
    												end
    												if exitTo4 == 1 then
    													r7 = 1
    												else
    													captures[2](461986686, 4)
    													captures[3] = 140456862
    													captures[4]()
    													r7 = 1
    												end
    											end
    										end
    										if exitTo3 == 1 then
    											exitTo13 = 1
    											break
    										else
    											continue
    										end
    									end
    									break
    								end
    							end
    							if exitTo13 == 1 then
    								exitTo14 = 2
    								break
    							elseif exitTo13 == 2 then
    								exitTo14 = 3
    								break
    							elseif exitTo13 == 3 then
    								r7 = 2
    								continue
    							end
    						end
    						break
    					end
    					if exitTo14 == 1 then
    						exitTo5 = 2
    					elseif exitTo14 == 2 then
    						exitTo5 = 2
    					elseif exitTo14 == 3 then
    						captures[2](461986686, 4)
    						captures[3] = 140456862
    						r2 = captures[4]
    						captures[4]()
    						r2_1 = type(r2) ~= "table"
    						r3 = 2
    						if r2_1 then
    							exitTo5 = 1
    						else
    							r7 = 4
    							while true do
    								exitTo12 = nil
    								while true do
    									exitTo3 = nil
    									while r7 <= 3 do
    										if r7 <= 1 then
    											if r7 <= 0 then
    												exitTo3 = 1
    												break
    											else
    												pcall(setmetatable, r13, nil)
    												r7 = 6
    											end
    										else
    											exitTo4 = nil
    											while r7 <= 2 do
    												r4_1 = getmetatable(r13)
    												if not captures[5](nil, r4_1) then
    													r7 = 3
    												else
    													exitTo4 = 1
    													break
    												end
    											end
    											if exitTo4 == 1 then
    												r7 = 1
    											else
    												captures[2](461986686, 4)
    												captures[3] = 140456862
    												captures[4]()
    												r7 = 1
    											end
    										end
    									end
    									if exitTo3 == 1 then
    										exitTo12 = 1
    										break
    									else
    										exitTo11 = nil
    										while true do
    											if r7 <= 5 then
    												if r7 <= 4 then
    													r4 = type(r13)
    													if not captures[5]("table", r4) then
    														r7 = 5
    													else
    														exitTo11 = 3
    														break
    													end
    												else
    													exitTo11 = 2
    													break
    												end
    											else
    												if not (r7 <= 6) then
    													captures[2](461986686, 4)
    													captures[3] = 140456862
    													captures[4]()
    													r7 = 4
    													exitTo3 = nil
    													while r7 <= 3 do
    														if r7 <= 1 then
    															if r7 <= 0 then
    																exitTo3 = 1
    																break
    															else
    																pcall(setmetatable, r13, nil)
    																r7 = 6
    															end
    														else
    															exitTo4 = nil
    															while r7 <= 2 do
    																r4_1 = getmetatable(r13)
    																if not captures[5](nil, r4_1) then
    																	r7 = 3
    																else
    																	exitTo4 = 1
    																	break
    																end
    															end
    															if exitTo4 == 1 then
    																r7 = 1
    															else
    																captures[2](461986686, 4)
    																captures[3] = 140456862
    																captures[4]()
    																r7 = 1
    															end
    														end
    													end
    													if exitTo3 == 1 then
    														exitTo11 = 1
    														break
    													else
    														continue
    													end
    												end
    												break
    											end
    										end
    										if exitTo11 == 1 then
    											exitTo12 = 2
    											break
    										elseif exitTo11 == 2 then
    											captures[2](461986686, 4)
    											captures[3] = 140456862
    											r2 = captures[4]
    											captures[4]()
    											r2_1 = type(r2) ~= "table"
    											r3 = 2
    											if r2_1 then
    												exitTo12 = 3
    												break
    											else
    												r7 = 4
    												continue
    											end
    										end
    									end
    									break
    								end
    								if exitTo12 == 1 then
    									exitTo5 = 2
    									break
    								elseif exitTo12 == 2 then
    									exitTo5 = 2
    									break
    								elseif exitTo12 == 3 then
    									exitTo5 = 1
    									break
    								elseif exitTo11 == 3 then
    									r7 = 2
    									exitTo14 = nil
    									while true do
    										exitTo3 = nil
    										while r7 <= 3 do
    											if r7 <= 1 then
    												if r7 <= 0 then
    													exitTo3 = 1
    													break
    												else
    													pcall(setmetatable, r13, nil)
    													r7 = 6
    												end
    											else
    												exitTo4 = nil
    												while r7 <= 2 do
    													r4_1 = getmetatable(r13)
    													if not captures[5](nil, r4_1) then
    														r7 = 3
    													else
    														exitTo4 = 1
    														break
    													end
    												end
    												if exitTo4 == 1 then
    													r7 = 1
    												else
    													captures[2](461986686, 4)
    													captures[3] = 140456862
    													captures[4]()
    													r7 = 1
    												end
    											end
    										end
    										if exitTo3 == 1 then
    											exitTo14 = 1
    											break
    										else
    											exitTo13 = nil
    											while true do
    												if r7 <= 5 then
    													if r7 <= 4 then
    														r4 = type(r13)
    														if not captures[5]("table", r4) then
    															r7 = 5
    														else
    															exitTo13 = 3
    															break
    														end
    													else
    														exitTo13 = 2
    														break
    													end
    												else
    													if not (r7 <= 6) then
    														captures[2](461986686, 4)
    														captures[3] = 140456862
    														captures[4]()
    														r7 = 4
    														exitTo3 = nil
    														while r7 <= 3 do
    															if r7 <= 1 then
    																if r7 <= 0 then
    																	exitTo3 = 1
    																	break
    																else
    																	pcall(setmetatable, r13, nil)
    																	r7 = 6
    																end
    															else
    																exitTo4 = nil
    																while r7 <= 2 do
    																	r4_1 = getmetatable(r13)
    																	if not captures[5](nil, r4_1) then
    																		r7 = 3
    																	else
    																		exitTo4 = 1
    																		break
    																	end
    																end
    																if exitTo4 == 1 then
    																	r7 = 1
    																else
    																	captures[2](461986686, 4)
    																	captures[3] = 140456862
    																	captures[4]()
    																	r7 = 1
    																end
    															end
    														end
    														if exitTo3 == 1 then
    															exitTo13 = 1
    															break
    														else
    															continue
    														end
    													end
    													break
    												end
    											end
    											if exitTo13 == 1 then
    												exitTo14 = 2
    												break
    											elseif exitTo13 == 2 then
    												exitTo14 = 3
    												break
    											elseif exitTo13 == 3 then
    												r7 = 2
    												continue
    											end
    										end
    										break
    									end
    									if exitTo14 == 1 then
    										exitTo5 = 2
    										break
    									elseif exitTo14 == 2 then
    										exitTo5 = 2
    										break
    									elseif exitTo14 == 3 then
    										captures[2](461986686, 4)
    										captures[3] = 140456862
    										r2 = captures[4]
    										captures[4]()
    										r2_1 = type(r2) ~= "table"
    										r3 = 2
    										if r2_1 then
    											exitTo5 = 1
    											break
    										else
    											r7 = 4
    											continue
    										end
    									end
    								end
    								break
    							end
    						end
    					end
    				end
    			end
    		elseif exitTo10 == 3 then
    			r7 = 2
    			exitTo14 = nil
    			while true do
    				exitTo3 = nil
    				while r7 <= 3 do
    					if r7 <= 1 then
    						if r7 <= 0 then
    							exitTo3 = 1
    							break
    						else
    							pcall(setmetatable, r13, nil)
    							r7 = 6
    						end
    					else
    						exitTo4 = nil
    						while r7 <= 2 do
    							r4_1 = getmetatable(r13)
    							if not captures[5](nil, r4_1) then
    								r7 = 3
    							else
    								exitTo4 = 1
    								break
    							end
    						end
    						if exitTo4 == 1 then
    							r7 = 1
    						else
    							captures[2](461986686, 4)
    							captures[3] = 140456862
    							captures[4]()
    							r7 = 1
    						end
    					end
    				end
    				if exitTo3 == 1 then
    					exitTo14 = 1
    					break
    				else
    					exitTo13 = nil
    					while true do
    						if r7 <= 5 then
    							if r7 <= 4 then
    								r4 = type(r13)
    								if not captures[5]("table", r4) then
    									r7 = 5
    								else
    									exitTo13 = 3
    									break
    								end
    							else
    								exitTo13 = 2
    								break
    							end
    						else
    							if not (r7 <= 6) then
    								captures[2](461986686, 4)
    								captures[3] = 140456862
    								captures[4]()
    								r7 = 4
    								exitTo3 = nil
    								while r7 <= 3 do
    									if r7 <= 1 then
    										if r7 <= 0 then
    											exitTo3 = 1
    											break
    										else
    											pcall(setmetatable, r13, nil)
    											r7 = 6
    										end
    									else
    										exitTo4 = nil
    										while r7 <= 2 do
    											r4_1 = getmetatable(r13)
    											if not captures[5](nil, r4_1) then
    												r7 = 3
    											else
    												exitTo4 = 1
    												break
    											end
    										end
    										if exitTo4 == 1 then
    											r7 = 1
    										else
    											captures[2](461986686, 4)
    											captures[3] = 140456862
    											captures[4]()
    											r7 = 1
    										end
    									end
    								end
    								if exitTo3 == 1 then
    									exitTo13 = 1
    									break
    								else
    									continue
    								end
    							end
    							break
    						end
    					end
    					if exitTo13 == 1 then
    						exitTo14 = 2
    						break
    					elseif exitTo13 == 2 then
    						exitTo14 = 3
    						break
    					elseif exitTo13 == 3 then
    						r7 = 2
    						continue
    					end
    				end
    				break
    			end
    			if exitTo14 == 1 then
    				exitTo5 = 2
    			elseif exitTo14 == 2 then
    				exitTo5 = 2
    			elseif exitTo14 == 3 then
    				captures[2](461986686, 4)
    				captures[3] = 140456862
    				r2 = captures[4]
    				captures[4]()
    				r2_1 = type(r2) ~= "table"
    				r3 = 2
    				if r2_1 then
    					exitTo5 = 1
    				else
    					r7 = 4
    					while true do
    						exitTo12 = nil
    						while true do
    							exitTo3 = nil
    							local exitTo15 = nil
    							while r7 <= 3 do
    								if r7 <= 1 then
    									if r7 <= 0 then
    										exitTo15 = 1
    										break
    									else
    										pcall(setmetatable, r13, nil)
    										r7 = 6
    									end
    								else
    									exitTo4 = nil
    									while r7 <= 2 do
    										r4_1 = getmetatable(r13)
    										if not captures[5](nil, r4_1) then
    											r7 = 3
    										else
    											exitTo4 = 1
    											break
    										end
    									end
    									if exitTo4 == 1 then
    										r7 = 1
    									else
    										captures[2](461986686, 4)
    										captures[3] = 140456862
    										captures[4]()
    										r7 = 1
    									end
    								end
    							end
    							if exitTo15 == 1 then
    								exitTo3 = 1
    								if exitTo3 == 1 then
    									exitTo12 = 1
    									break
    								else
    									exitTo11 = nil
    									while true do
    										if r7 <= 5 then
    											if r7 <= 4 then
    												r4 = type(r13)
    												if not captures[5]("table", r4) then
    													r7 = 5
    												else
    													exitTo11 = 3
    													break
    												end
    											else
    												exitTo11 = 2
    												break
    											end
    										else
    											if not (r7 <= 6) then
    												captures[2](461986686, 4)
    												captures[3] = 140456862
    												captures[4]()
    												r7 = 4
    												exitTo3 = nil
    												while r7 <= 3 do
    													if r7 <= 1 then
    														if r7 <= 0 then
    															exitTo3 = 1
    															break
    														else
    															pcall(setmetatable, r13, nil)
    															r7 = 6
    														end
    													else
    														exitTo4 = nil
    														while r7 <= 2 do
    															r4_1 = getmetatable(r13)
    															if not captures[5](nil, r4_1) then
    																r7 = 3
    															else
    																exitTo4 = 1
    																break
    															end
    														end
    														if exitTo4 == 1 then
    															r7 = 1
    														else
    															captures[2](461986686, 4)
    															captures[3] = 140456862
    															captures[4]()
    															r7 = 1
    														end
    													end
    												end
    												if exitTo3 == 1 then
    													exitTo11 = 1
    													break
    												else
    													continue
    												end
    											end
    											break
    										end
    									end
    									if exitTo11 == 1 then
    										exitTo12 = 2
    										break
    									elseif exitTo11 == 2 then
    										captures[2](461986686, 4)
    										captures[3] = 140456862
    										r2 = captures[4]
    										captures[4]()
    										r2_1 = type(r2) ~= "table"
    										r3 = 2
    										if r2_1 then
    											exitTo12 = 3
    											break
    										else
    											r7 = 4
    											continue
    										end
    									end
    								end
    							elseif exitTo3 == 1 then
    								exitTo12 = 1
    								break
    							else
    								exitTo11 = nil
    								while true do
    									if r7 <= 5 then
    										if r7 <= 4 then
    											r4 = type(r13)
    											if not captures[5]("table", r4) then
    												r7 = 5
    											else
    												exitTo11 = 3
    												break
    											end
    										else
    											exitTo11 = 2
    											break
    										end
    									else
    										if not (r7 <= 6) then
    											captures[2](461986686, 4)
    											captures[3] = 140456862
    											captures[4]()
    											r7 = 4
    											exitTo3 = nil
    											while r7 <= 3 do
    												if r7 <= 1 then
    													if r7 <= 0 then
    														exitTo3 = 1
    														break
    													else
    														pcall(setmetatable, r13, nil)
    														r7 = 6
    													end
    												else
    													exitTo4 = nil
    													while r7 <= 2 do
    														r4_1 = getmetatable(r13)
    														if not captures[5](nil, r4_1) then
    															r7 = 3
    														else
    															exitTo4 = 1
    															break
    														end
    													end
    													if exitTo4 == 1 then
    														r7 = 1
    													else
    														captures[2](461986686, 4)
    														captures[3] = 140456862
    														captures[4]()
    														r7 = 1
    													end
    												end
    											end
    											if exitTo3 == 1 then
    												exitTo11 = 1
    												break
    											else
    												continue
    											end
    										end
    										break
    									end
    								end
    								if exitTo11 == 1 then
    									exitTo12 = 2
    									break
    								elseif exitTo11 == 2 then
    									captures[2](461986686, 4)
    									captures[3] = 140456862
    									r2 = captures[4]
    									captures[4]()
    									r2_1 = type(r2) ~= "table"
    									r3 = 2
    									if r2_1 then
    										exitTo12 = 3
    										break
    									else
    										r7 = 4
    										continue
    									end
    								end
    							end
    							break
    						end
    						if exitTo12 == 1 then
    							exitTo5 = 2
    							break
    						elseif exitTo12 == 2 then
    							exitTo5 = 2
    							break
    						elseif exitTo12 == 3 then
    							exitTo5 = 1
    							break
    						elseif exitTo11 == 3 then
    							r7 = 2
    							exitTo14 = nil
    							while true do
    								exitTo3 = nil
    								while r7 <= 3 do
    									if r7 <= 1 then
    										if r7 <= 0 then
    											exitTo3 = 1
    											break
    										else
    											pcall(setmetatable, r13, nil)
    											r7 = 6
    										end
    									else
    										exitTo4 = nil
    										while r7 <= 2 do
    											r4_1 = getmetatable(r13)
    											if not captures[5](nil, r4_1) then
    												r7 = 3
    											else
    												exitTo4 = 1
    												break
    											end
    										end
    										if exitTo4 == 1 then
    											r7 = 1
    										else
    											captures[2](461986686, 4)
    											captures[3] = 140456862
    											captures[4]()
    											r7 = 1
    										end
    									end
    								end
    								if exitTo3 == 1 then
    									exitTo14 = 1
    									break
    								else
    									exitTo13 = nil
    									while true do
    										if r7 <= 5 then
    											if r7 <= 4 then
    												r4 = type(r13)
    												if not captures[5]("table", r4) then
    													r7 = 5
    												else
    													exitTo13 = 3
    													break
    												end
    											else
    												exitTo13 = 2
    												break
    											end
    										else
    											if not (r7 <= 6) then
    												captures[2](461986686, 4)
    												captures[3] = 140456862
    												captures[4]()
    												r7 = 4
    												exitTo3 = nil
    												while r7 <= 3 do
    													if r7 <= 1 then
    														if r7 <= 0 then
    															exitTo3 = 1
    															break
    														else
    															pcall(setmetatable, r13, nil)
    															r7 = 6
    														end
    													else
    														exitTo4 = nil
    														while r7 <= 2 do
    															r4_1 = getmetatable(r13)
    															if not captures[5](nil, r4_1) then
    																r7 = 3
    															else
    																exitTo4 = 1
    																break
    															end
    														end
    														if exitTo4 == 1 then
    															r7 = 1
    														else
    															captures[2](461986686, 4)
    															captures[3] = 140456862
    															captures[4]()
    															r7 = 1
    														end
    													end
    												end
    												if exitTo3 == 1 then
    													exitTo13 = 1
    													break
    												else
    													continue
    												end
    											end
    											break
    										end
    									end
    									if exitTo13 == 1 then
    										exitTo14 = 2
    										break
    									elseif exitTo13 == 2 then
    										exitTo14 = 3
    										break
    									elseif exitTo13 == 3 then
    										r7 = 2
    										continue
    									end
    								end
    								break
    							end
    							if exitTo14 == 1 then
    								exitTo5 = 2
    								break
    							elseif exitTo14 == 2 then
    								exitTo5 = 2
    								break
    							elseif exitTo14 == 3 then
    								captures[2](461986686, 4)
    								captures[3] = 140456862
    								r2 = captures[4]
    								captures[4]()
    								r2_1 = type(r2) ~= "table"
    								r3 = 2
    								if r2_1 then
    									exitTo5 = 1
    									break
    								else
    									r7 = 4
    									continue
    								end
    							end
    						end
    						break
    					end
    				end
    			end
    		end
    	end
    	if exitTo5 == 1 then
    		while true do
    			local r7_1 = r3
    			local exitTo9 = nil
    			while true do
    				r7_1 = r7_1 or 4
    				local exitTo8 = nil
    				while true do
    					if r7_1 <= 3 then
    						if r7_1 <= 1 then
    							if r7_1 <= 0 then
    								if not captures[1][not r13] then
    									r7_1 = 7
    								else
    									r7_1 = 4
    									continue
    								end
    							else
    								pcall(setmetatable, r13, nil)
    								r7_1 = 6
    								continue
    							end
    						else
    							local exitTo6 = nil
    							while r7_1 <= 2 do
    								local r4_2 = getmetatable(r13)
    								if not captures[5](nil, r4_2) then
    									r7_1 = 3
    								else
    									exitTo6 = 1
    									break
    								end
    							end
    							if exitTo6 == 1 then
    								r7_1 = 1
    							else
    								captures[2](461986686, 4)
    								captures[3] = 140456862
    								captures[4]()
    								r7_1 = 1
    							end
    							continue
    						end
    					end
    					local exitTo7 = nil
    					while r7_1 <= 5 do
    						if r7_1 <= 4 then
    							local r4_3 = type(r13)
    							if not captures[5]("table", r4_3) then
    								r7_1 = 5
    							else
    								exitTo7 = 2
    								break
    							end
    						else
    							exitTo7 = 1
    							break
    						end
    					end
    					if exitTo7 == 1 then
    						exitTo8 = 1
    						break
    					elseif exitTo7 == 2 then
    						r7_1 = 2
    						continue
    					elseif not (r7_1 <= 6) then
    						captures[2](461986686, 4)
    						captures[3] = 140456862
    						captures[4]()
    						r7_1 = 4
    						continue
    					end
    					break
    				end
    				if exitTo8 == 1 then
    					captures[2](461986686, 4)
    					captures[3] = 140456862
    					local r2_2 = captures[4]
    					captures[4]()
    					local r2_3 = type(r2_2) ~= "table"
    					if r2_3 then
    						exitTo9 = 1
    						break
    					else
    						r7_1 = r2_3
    						continue
    					end
    				end
    				break
    			end
    			if exitTo9 == 1 then
    				continue
    			end
    			break
    		end
    		return
    	elseif exitTo5 == 2 then
    		continue
    	end
    	break
    end
end

end

factories[10] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(r18)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r10 = 4
    local r2, r6, r11
    while true do
    	if r10 <= 5 then
    		if r10 <= 4 then
    			r2 = table.pack(string.byte(r18, 1, -1))
    			r10 = 5
    			r18 = 2166136261
    			r6 = { 0, r6, 1, r2.n + 0, nil }
    		else
    			local r7 = r6[3]
    			local r8 = r6[4]
    			local r5 = r6[1] + r7
    			local r7_1 = r7 <= 0
    			local r9 = not r7_1
    			local r13 = r5 >= r8
    			local r8_1 = r5 <= r8
    			local r7_2
    			if r7_1 then
    				if r9 then
    					r9 = r8_1
    					r7_2 = r13 or r9
    				else
    					r7_2 = r13 or r9
    				end
    			else
    				r13 = r7_1
    				if r9 then
    					r9 = r8_1
    					r7_2 = r13 or r9
    				else
    					r7_2 = r9
    				end
    			end
    			r6[1] = r5
    			if r7_2 then
    				r10 = 2
    				r11 = r5
    			else
    				r10 = 7
    			end
    		end
    	elseif r10 <= 6 then
    		r18 = r18 * 16777619 % 4294967296
    		r10 = 5
    	else
    		r6 = r6[2]
    		r10 = 1
    	end
    	local exitTo = nil
    	while true do
    		if r10 <= 3 then
    			if r10 <= 1 then
    				if r10 <= 0 then
    					local r7_3 = r18 % 65536
    					r18 = (((r18 - r7_3) / 65536 * 403 + r7_3 * 256) * 65536 + r7_3 * 403) % 4294967296
    					r10 = 5
    				else
    					r10 = 3
    					r18 = bit32.bxor(r18, 360552541)
    				end
    				continue
    			elseif r10 <= 2 then
    				local r22 = bit32.bxor(r18, r2[r11])
    				if r22 < 134217728 then
    					r10 = 6
    					r18 = r22
    				else
    					r10 = 0
    					r18 = r22
    				end
    				continue
    			end
    			break
    		else
    			exitTo = 1
    			break
    		end
    	end
    	if exitTo == 1 then
    		continue
    	end
    	break
    end
    return r18
end

end

factories[11] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(r27, r28, r29)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r4 = 1
    while not (r4 <= 0) do
    	local r36 = __sample_make_iterator(false, r27, nil, nil)
    	while true do
    		local t11_12_1 = table.pack(r36())
    		if t11_12_1[1] then
    			r29[captures[1](t11_12_1[2], r28, 405482156)] = nil
    		else
    			break
    		end
    	end
    	local r36_1 = __sample_make_iterator(false, r29, nil, nil)
    	while true do
    		local t20_39_1 = table.pack(r36_1())
    		if t20_39_1[1] then
    			captures[2](461986686, 4)
    			captures[3] = 140456862
    			captures[4]()
    		else
    			break
    		end
    	end
    	r4 = 0
    end
end

end

factories[12] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
end

end

factories[15] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r2 = 1
    while not (r2 <= 0) do
    	captures[1] = (526781 * captures[1] + 72760469) % 268435456
    	captures[2] = (1 * captures[2] + 139767378) % 268435456
    	r2 = 0
    end
end

end

factories[16] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r2 = 1
    while not (r2 <= 0) do
    	captures[1] = captures[1] - captures[1] % 2 + 1
    	captures[2] = (167331 * captures[2] + 152979105) % 268435456
    	captures[2] = (941747 * captures[2] + 254649481) % 268435456
    	r2 = 0
    end
end

end

factories[17] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    captures[1] += 1
    if captures[1] ~= 2499 then
    	while true do
    		local r2 = captures[1] == 2498 and 0 or 2
    		while true do
    			if r2 <= 2 then
    				if r2 <= 0 then
    					captures[5]()
    					r2 = 2
    					continue
    				end
    				if r2 <= 1 then
    					captures[2]()
    					captures[3] = (1 * captures[3] + 78564904) % 268435456
    					captures[4] = (706293 * captures[4] + 139657677) % 268435456
    					return
    				end
    				captures[3] = (1 * captures[3] + 36701512) % 268435456
    				captures[4] = (889225 * captures[4] + 183836391) % 268435456
    				captures[6]()
    				r2 = 5
    			else
    				if r2 <= 3 then
    					captures[1] += 1
    					if captures[1] == 2499 then
    						captures[2]()
    						captures[3] = (1 * captures[3] + 78564904) % 268435456
    						captures[4] = (706293 * captures[4] + 139657677) % 268435456
    						return
    					end
    					r2 = 4
    					continue
    				end
    				break
    			end
    		end
    		if r2 <= 4 then
    			continue
    		end
    		break
    	end
    	return
    end
    captures[2]()
    captures[3] = (1 * captures[3] + 78564904) % 268435456
    captures[4] = (706293 * captures[4] + 139657677) % 268435456
end

end

factories[19] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    coroutine.yield(captures[1])
    coroutine.yield(captures[2])
    captures[3](461986686, 4)
    captures[4] = 140456862
    captures[5]()
end

end

factories[20] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r2 = 0
    while r2 <= 0 do
    	captures[1] = coroutine.running()
    	captures[2](0)
    	captures[3] = true
    	captures[4](461986686, 4)
    	captures[5] = 140456862
    	captures[6]()
    	r2 = 1
    end
end

end

factories[21] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    coroutine.yield()
    captures[1](461986686, 4)
    captures[2] = 140456862
    captures[3]()
end

end

factories[22] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
end

end

factories[24] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r2 = 1
    while not (r2 <= 0) do
    	captures[1] = true
    	r2 = 0
    end
end

end

factories[25] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r2 = 1
    local r4
    while not (r2 <= 0) do
    	r4 = captures[1](captures[2])
    	r2 = 0
    end
    return r4
end

end

factories[26] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r2 = 1
    while not (r2 <= 0) do
    	captures[1].Parent = captures[2]
    	r2 = 0
    end
end

end

factories[28] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(arg1)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    captures[1] = arg1
    captures[2] += 1
end

end

factories[30] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(arg1)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local state = 1
    local r33, r1, r3, r31
    while true do
    	if state == 1 then
    		r33 = arg1
    		r1 = 6
    		state = 2
    	elseif state == 2 then
    		if r1 <= 5 then
    			state = 8
    		else
    			state = 3
    		end
    	elseif state == 3 then
    		if r1 <= 6 then
    			state = 5
    		else
    			state = 4
    		end
    	elseif state == 4 then
    		return
    	elseif state == 5 then
    		if not captures[6](captures[1](1, "f"), captures[2]) then
    			state = 7
    		else
    			state = 6
    		end
    	elseif state == 6 then
    		r1 = 5
    		state = 13
    	elseif state == 7 then
    		state = 17
    	elseif state == 8 then
    		if r1 <= 4 then
    			state = 12
    		else
    			state = 9
    		end
    	elseif state == 9 then
    		local r31_1 = string.gsub
    		if not captures[6](captures[1](2, "f"), r31_1) then
    			state = 11
    		else
    			state = 10
    		end
    	elseif state == 10 then
    		r1 = 1
    		state = 13
    	elseif state == 11 then
    		state = 26
    	elseif state == 12 then
    		captures[7](461986686, 4)
    		captures[8] = 140456862
    		captures[9]()
    		r1 = 3
    		state = 13
    	elseif state == 13 then
    		if r1 <= 3 then
    			state = 14
    		else
    			state = 2
    		end
    	elseif state == 14 then
    		if r1 <= 1 then
    			state = 22
    		else
    			state = 15
    		end
    	elseif state == 15 then
    		if r1 <= 2 then
    			state = 17
    		else
    			state = 16
    		end
    	elseif state == 16 then
    		captures[4] = r33
    		captures[5] += 1
    		r1 = 7
    		state = 13
    	elseif state == 17 then
    		captures[7](461986686, 4)
    		captures[8] = 140456862
    		captures[9]()
    		r3 = captures[10]
    		if r3 % 4294967296 ~= r3 % 4294967296 then
    			state = 19
    		else
    			state = 18
    		end
    	elseif state == 18 then
    		r31 = r3 % 4294967296 - r3 % 4294967296 % 1
    		state = 20
    	elseif state == 19 then
    		r31 = 0
    		state = 20
    	elseif state == 20 then
    		local r3_1 = bit32.bxor(r31, 0) == 181475024
    		r1 = 5
    		if r3_1 then
    			state = 2
    		else
    			state = 21
    		end
    	elseif state == 21 then
    		r1 = 1
    		state = 13
    	elseif state == 22 then
    		if r1 <= 0 then
    			state = 26
    		else
    			state = 23
    		end
    	elseif state == 23 then
    		if not captures[6](captures[1](3, "f"), captures[3]) then
    			state = 25
    		else
    			state = 24
    		end
    	elseif state == 24 then
    		r1 = 3
    		state = 13
    	elseif state == 25 then
    		r1 = 4
    		state = 2
    	elseif state == 26 then
    		captures[7](461986686, 4)
    		captures[8] = 140456862
    		captures[9]()
    		r1 = 1
    		state = 13
    	end
    end
end

end

factories[31] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    (nil).rawset = nil
    ;(nil)(table.unpack(nil, 1, (nil).n))
    error("devirt: table.move register/list expansion exceeds 4096 elements (at 178:976)")
end

end

factories[32] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    bit32.bxor(nil, nil)
    bit32.bxor(nil, nil)
    ;(nil)[53] = nil
    ;(nil)[54] = nil
    ;(nil)[55] = nil
    ;(nil)[56] = nil
    ;(nil)[57] = nil
    ;(nil)[58] = nil
    ;(nil)[59] = nil
    ;(nil)[60] = nil
    ;(nil)[61] = nil
    ;(nil)[62] = nil
    ;(nil)[63] = nil
    ;(nil)[64] = nil
    ;(nil)[65] = nil
    ;(nil)[66] = nil
    ;(nil)[67] = nil
    ;(nil)[68] = nil
    ;(nil)[69] = nil
    ;(nil)[70] = nil
    ;(nil)[71] = nil
    ;(nil)[72] = nil
    ;(nil)[73] = nil
    ;(nil)[74] = nil
    ;(nil)[75] = nil
    ;(nil)[76] = nil
    ;(nil)[77] = nil
    ;(nil)[78] = nil
    ;(nil)[79] = nil
    ;(nil)[80] = nil
    ;(nil)[67] = nil
    return 4294967164, 255
end

end

factories[34] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(r28, r29, r30, r31)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r7 = 1
    while r7 <= 1 do
    	if r7 <= 0 then
    		r7 = 2
    		r28 = captures[1](r29, r28, r30, r31)
    	elseif not captures[2][not r28] then
    		r7 = 3
    		break
    	else
    		r7 = 0
    	end
    end
    if r7 <= 2 then
    	return r28
    end
    return nil
end

end

factories[35] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    (nil)[73] = nil
    ;(nil)[74] = nil
    ;(nil)[75] = nil
    ;(nil)[76] = nil
    ;(nil)[77] = nil
    ;(nil)[78] = nil
    ;(nil)[79] = nil
    ;(nil)[80] = nil
    ;(nil)[81] = nil
    ;(nil)[82] = nil
    ;(nil)[83] = nil
    ;(nil)[84] = nil
    ;(nil)[85] = nil
    ;(nil)[86] = nil
    ;(nil)[87] = nil
    ;(nil)[88] = nil
    ;(nil)[89] = nil
    ;(nil)[90] = nil
    ;(nil)[91] = nil
    ;(nil)[92] = nil
    ;(nil)[93] = nil
    ;(nil)[94] = nil
    ;(nil)[95] = nil
    ;(nil)[96] = nil
    ;(nil)[97] = nil
    ;(nil)[98] = nil
    ;(nil)[99] = nil
    ;(nil)[100] = nil
    ;(nil)[101] = nil
    ;(nil)[102] = nil
    ;(nil)[103] = nil
    ;(nil)[104] = nil
    ;(nil)[105] = nil
    ;(nil)[106] = nil
    ;(nil)[107] = nil
    ;(nil)[108] = nil
    ;(nil)[109] = nil
    ;(nil)[110] = nil
    ;(nil)[111] = nil
    ;(nil)[112] = nil
    ;(nil)[113] = nil
    ;(nil)[114] = nil
    ;(nil)[115] = nil
    ;(nil)[116] = nil
    ;(nil)[117] = nil
    ;(nil)[118] = nil
    ;(nil)[119] = nil
    ;(nil)[120] = nil
    ;(nil)[121] = nil
    ;(nil)[122] = nil
    ;(nil)[123] = nil
    ;(nil)[124] = nil
    ;(nil)[125] = nil
    ;(nil)[126] = nil
    ;(nil)[127] = nil
    ;(nil)[128] = nil
    ;(nil)[129] = nil
    ;(nil)[130] = nil
    ;(nil)[131] = nil
    ;(nil)[132] = nil
    ;(nil)[133] = nil
    ;(nil)[134] = nil
    ;(nil)[135] = nil
    ;(nil)[136] = nil
    ;(nil)[137] = nil
    ;(nil)[138] = nil
    ;(nil)[139] = nil
    ;(nil)[140] = nil
    ;(nil)[141] = nil
    ;(nil)[142] = nil
    ;(nil)[true] = nil
    __sample_make_iterator(false, nil, nil, nil)
    error("devirt: buffer.readu8 out of bounds (at 178:14)")
end

end

factories[36] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    error("devirt: analysis time budget exhausted before this instruction (at 202:1623)")
end

end

factories[37] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    error("devirt: analysis time budget exhausted before this instruction (at 202:20266)")
end

end

factories[39] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(r32)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r1 = 0
    while r1 <= 0 do
    	game:GetService("Players").LocalPlayer:Kick(r32)
    	r1 = 1
    end
end

end

factories[40] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(r17)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r10 = 12
    local r2, r4
    while true do
    	if not (r10 <= 7) then
    		if r10 <= 11 then
    			if r10 <= 9 then
    				if r10 <= 8 then
    					r10 = r2 and 15 or 10
    				else
    					r4.Text = r17
    					r10 = 5
    				end
    			elseif r10 <= 10 then
    				r10 = r2 and 4 or 2
    			else
    				r4 = r4:FindFirstChild("ErrorTitle")
    				r10 = 7
    			end
    		elseif r10 <= 13 then
    			if r10 <= 12 then
    				r2 = game:GetService("CoreGui"):FindFirstChild("RobloxPromptGui")
    				r10 = r2 and 13 or 8
    			else
    				r2 = r2:FindFirstChild("promptOverlay")
    				r10 = 8
    			end
    		elseif r10 <= 14 then
    			r4 = r4:FindFirstChild("ErrorMessage")
    			r10 = 0
    		elseif r10 <= 15 then
    			r2 = r2:FindFirstChild("ErrorPrompt")
    			r10 = 10
    		else
    			r4.Text = "Whitelist Alert"
    			r10 = 1
    		end
    		continue
    	end
    	if r10 <= 3 then
    		if r10 <= 1 then
    			if r10 <= 0 then
    				if r4 then
    					r10 = 9
    					if r10 <= 11 then
    						if r10 <= 9 then
    							if r10 <= 8 then
    								r10 = r2 and 15 or 10
    							else
    								r4.Text = r17
    								r10 = 5
    							end
    						elseif r10 <= 10 then
    							r10 = r2 and 4 or 2
    						else
    							r4 = r4:FindFirstChild("ErrorTitle")
    							r10 = 7
    						end
    					elseif r10 <= 13 then
    						if r10 <= 12 then
    							r2 = game:GetService("CoreGui"):FindFirstChild("RobloxPromptGui")
    							r10 = r2 and 13 or 8
    						else
    							r2 = r2:FindFirstChild("promptOverlay")
    							r10 = 8
    						end
    					elseif r10 <= 14 then
    						r4 = r4:FindFirstChild("ErrorMessage")
    						r10 = 0
    					elseif r10 <= 15 then
    						r2 = r2:FindFirstChild("ErrorPrompt")
    						r10 = 10
    					else
    						r4.Text = "Whitelist Alert"
    						r10 = 1
    					end
    					continue
    				else
    					while true do
    						local r10_1 = r4
    						local exitTo2 = nil
    						while true do
    							r10_1 = r10_1 or 5
    							local exitTo = nil
    							while true do
    								if not (r10_1 <= 7) then
    									if r10_1 <= 11 then
    										if r10_1 <= 9 then
    											if r10_1 <= 8 then
    												r10_1 = r2 and 15 or 10
    											else
    												r4.Text = r17
    												r10_1 = 5
    											end
    										elseif r10_1 <= 10 then
    											r10_1 = r2 and 4 or 2
    										else
    											r4 = r4:FindFirstChild("ErrorTitle")
    											r10_1 = 7
    										end
    									elseif r10_1 <= 13 then
    										if r10_1 <= 12 then
    											r2 = game:GetService("CoreGui"):FindFirstChild("RobloxPromptGui")
    											r10_1 = r2 and 13 or 8
    										else
    											r2 = r2:FindFirstChild("promptOverlay")
    											r10_1 = 8
    										end
    									elseif r10_1 <= 14 then
    										r4 = r4:FindFirstChild("ErrorMessage")
    										r10_1 = 0
    									elseif r10_1 <= 15 then
    										r2 = r2:FindFirstChild("ErrorPrompt")
    										r10_1 = 10
    									else
    										r4.Text = "Whitelist Alert"
    										r10_1 = 1
    									end
    									continue
    								end
    								if r10_1 <= 3 then
    									if r10_1 <= 1 then
    										if r10_1 <= 0 then
    											exitTo = 1
    											break
    										else
    											r4 = r2:FindFirstChild("MessageArea")
    											r10_1 = r4 and 6
    											r2 = "MessageArea"
    											r10_1 = r10_1 or 3
    											continue
    										end
    									elseif not (r10_1 <= 2) then
    										r10_1 = r4 and 14 or 0
    										continue
    									end
    								elseif r10_1 <= 5 then
    									if r10_1 <= 4 then
    										r4 = r2:FindFirstChild("TitleFrame")
    										r10_1 = r4 and 11 or 7
    										continue
    									else
    										local r6 = not not r2
    										r10_1 = 2
    										if r6 then
    											if not (r10_1 <= 2) then
    												r10_1 = r4 and 14 or 0
    												continue
    											end
    										else
    											r10_1 = 14
    											continue
    										end
    									end
    								else
    									if r10_1 <= 6 then
    										r4 = r4:FindFirstChild("ErrorFrame")
    										r10_1 = 3
    									else
    										r10_1 = r4 and 16 or 1
    									end
    									continue
    								end
    								break
    							end
    							if exitTo == 1 then
    								if r4 then
    									r10_1 = 9
    									continue
    								else
    									exitTo2 = 1
    									break
    								end
    							end
    							break
    						end
    						if exitTo2 == 1 then
    							continue
    						end
    						break
    					end
    					return
    				end
    			else
    				r4 = r2:FindFirstChild("MessageArea")
    				r10 = r4 and 6
    				r2 = "MessageArea"
    				r10 = r10 or 3
    				continue
    			end
    		elseif not (r10 <= 2) then
    			r10 = r4 and 14 or 0
    			continue
    		end
    	elseif r10 <= 5 then
    		if r10 <= 4 then
    			r4 = r2:FindFirstChild("TitleFrame")
    			r10 = r4 and 11 or 7
    			continue
    		else
    			local r6_1 = not not r2
    			r10 = 2
    			if r6_1 then
    				if not (r10 <= 2) then
    					r10 = r4 and 14 or 0
    					continue
    				end
    			else
    				r10 = 14
    				continue
    			end
    		end
    	else
    		if r10 <= 6 then
    			r4 = r4:FindFirstChild("ErrorFrame")
    			r10 = 3
    		else
    			r10 = r4 and 16 or 1
    		end
    		continue
    	end
    	break
    end
end

end

factories[41] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function()
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r12 = 4
    local r14, r8, r10
    while true do
    	if r12 <= 4 then
    		if r12 <= 3 then
    			r12 = type(r14) ~= "buffer" and 12 or 1
    		else
    			local r3 = getgenv
    			if r3 then
    				r12 = 7
    			else
    				r12 = 6
    				r8 = r3
    			end
    		end
    	elseif r12 <= 5 then
    		r10 = rawget(r8, "__maru_exec_guard_bfnmpc_v1")
    		r12 = 0
    	else
    		local r2_1 = type(r8) == "table"
    		if r2_1 then
    			r12 = 5
    		else
    			r12 = 0
    			r10 = r2_1
    		end
    	end
    	local exitTo = nil
    	while true do
    		if r12 <= 6 then
    			if r12 <= 2 then
    				if r12 <= 0 then
    					r12 = r10 and 11 or 1
    				elseif r12 <= 1 then
    					r12 = 11
    					r10 = nil
    				else
    					rawset(r8, "__maru_exec_guard_bfnmpc_v1", nil)
    					r12 = 3
    				end
    			else
    				exitTo = 1
    				break
    			end
    		else
    			if r12 <= 9 then
    				if r12 <= 7 then
    					r8 = getgenv()
    					r12 = 6
    				elseif r12 <= 8 then
    					r14 = rawget(r10, "owner") == coroutine.running()
    					r12 = 9
    				else
    					r12 = r14 and 2 or 3
    				end
    				continue
    			elseif r12 <= 11 then
    				if r12 <= 10 then
    					r14 = rawget(r10, "phase") == "auth"
    					r12 = 13
    				else
    					local r2_2 = type(r10) == "table"
    					if r2_2 then
    						r12 = 10
    					else
    						r12 = 13
    						r14 = r2_2
    					end
    				end
    				continue
    			elseif not (r12 <= 12) then
    				r12 = r14 and 8 or 9
    				continue
    			end
    			break
    		end
    	end
    	if exitTo == 1 then
    		continue
    	end
    	break
    end
end

end

factories[43] = function(captures, closures, vmTables, plainClosures)
-- Partial reconstructed helper; VM context/upvalues may remain.
-- Full program recovery and runtime equivalence are not established.
return function(r32)
        local function __sample_make_iterator(packed, iterator, invariant, control)
            return coroutine.wrap(function()
                if packed then
                    for a, b, c, d, e, f, g, h, i, j in iterator, invariant, control do
                        coroutine.yield(true, {a, b, c, d, e, f, g, h, i, j})
                    end
                else
                    for key, value in iterator, invariant, control do
                        coroutine.yield(true, key, value)
                    end
                end
            end)
        end
    local r7
    if r32 % 4294967296 ~= r32 % 4294967296 then
    	r7 = 0
    else
    	r7 = r32 % 4294967296 - r32 % 4294967296 % 1
    end
    bit32.bxor(r7, 0)
    error("devirt: buffer.readu8 out of bounds (at 178:1274)")
end

end

return factories
