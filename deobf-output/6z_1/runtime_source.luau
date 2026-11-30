getgenv().moonlighthub_egg_v1 = true
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")
local CoreGui = game:GetService("CoreGui")
CoreGui:FindFirstChild("MoonlightHub_Exclusive")
CoreGui.MoonlightHub_Exclusive:Destroy()
_G.AutoEgg = false
_G.ESP_Egg = false
local Map = workspace:FindFirstChild("Map")
local children = Map:GetChildren()
for k, v in pairs(children) do
end
print(" MOONLIGHT HUB LOADING: .")
local ScreenGui = Instance.new("ScreenGui", CoreGui)
ScreenGui.Name = "MoonlightHub_Exclusive"
local TextButton = Instance.new("TextButton", ScreenGui)
TextButton.Size = UDim2.new(0, 50, 0, 50)
TextButton.Position = UDim2.new(0, 15, 0.5, -25)
TextButton.BackgroundColor3 = Color3.new(0.06, 0.06, 0.06)
TextButton.Text = "ML"
TextButton.TextColor3 = Color3.new(0, 0.8, 0.2)
TextButton.Font = Enum.Font.GothamBlack
TextButton.TextSize = 25
TextButton.Visible = false
TextButton.Draggable = true
local UICorner = Instance.new("UICorner", TextButton)
UICorner.CornerRadius = UDim.new(1, 0)
local UIStroke = Instance.new("UIStroke", TextButton)
UIStroke.Color = Color3.new(0, 0.8, 0.2)
local Frame = Instance.new("Frame", ScreenGui)
Frame.Size = UDim2.new(0, 520, 0, 340)
Frame.Position = UDim2.new(0.5, -260, 0.5, -170)
Frame.BackgroundColor3 = Color3.new(0.06, 0.06, 0.06)
Frame.Visible = false
Frame.ClipsDescendants = true
local UICorner2 = Instance.new("UICorner", Frame)
UICorner2.CornerRadius = UDim.new(0, 12)
local UIStroke2 = Instance.new("UIStroke", Frame)
UIStroke2.Color = Color3.new(0, 0.8, 0.2)
local Frame2 = Instance.new("Frame", Frame)
Frame2.Size = UDim2.new(0, 150, 1, 0)
Frame2.BackgroundColor3 = Color3.new(0.07, 0.07, 0.07)
Instance.new("UICorner", Frame2)
local TextLabel = Instance.new("TextLabel", Frame2)
TextLabel.Size = UDim2.new(1, 0, 0, 60)
TextLabel.Text = "MOONLIGHT HUB"
TextLabel.TextColor3 = Color3.new(0, 0.8, 0.2)
TextLabel.Font = Enum.Font.GothamBlack
TextLabel.TextSize = 22
TextLabel.BackgroundTransparency = 1
local ScrollingFrame = Instance.new("ScrollingFrame", Frame)
ScrollingFrame.Size = UDim2.new(1, -170, 1, -20)
ScrollingFrame.Position = UDim2.new(0, 160, 0, 10)
ScrollingFrame.BackgroundTransparency = 1
ScrollingFrame.ScrollBarThickness = 2
ScrollingFrame.Visible = true
ScrollingFrame.BorderSizePixel = 0
local UIListLayout = Instance.new("UIListLayout", ScrollingFrame)
UIListLayout.Padding = UDim.new(0, 8)
local TextLabel2 = Instance.new("TextLabel", ScrollingFrame)
TextLabel2.Size = UDim2.new(1, -10, 0, 30)
TextLabel2.BackgroundTransparency = 1
TextLabel2.Text = "WAIT..: ."
TextLabel2.TextColor3 = Color3.fromRGB(0, 255, 150)
TextLabel2.Font = Enum.Font.GothamBold
TextLabel2.TextSize = 14
TextLabel2.TextXAlignment = Enum.TextXAlignment.Left
local TextLabel3 = Instance.new("TextLabel", ScrollingFrame)
TextLabel3.Size = UDim2.new(1, -10, 0, 25)
TextLabel3.BackgroundTransparency = 1
TextLabel3.Text = "Trạng thái: WAIT..."
TextLabel3.TextColor3 = Color3.fromRGB(200, 200, 200)
TextLabel3.Font = Enum.Font.GothamMedium
TextLabel3.TextSize = 13
TextLabel3.TextXAlignment = Enum.TextXAlignment.Left
local TextButton2 = Instance.new("TextButton", Frame2)
TextButton2.Size = UDim2.new(0.85, 0, 0, 40)
TextButton2.Position = UDim2.new(0.075, 0, 0, 70)
TextButton2.BackgroundColor3 = Color3.new(0, 0.8, 0.2)
TextButton2.Text = "  FARM EVENT"
TextButton2.TextColor3 = Color3.new(1, 1, 1)
TextButton2.Font = Enum.Font.GothamBold
TextButton2.TextSize = 13
TextButton2.TextXAlignment = Enum.TextXAlignment.Left
local UICorner3 = Instance.new("UICorner", TextButton2)
UICorner3.CornerRadius = UDim.new(0, 6)
local TextButton3 = Instance.new("TextButton", Frame2)
TextButton3.Size = UDim2.new(0.85, 0, 0, 40)
TextButton3.Position = UDim2.new(0.075, 0, 0, 118)
TextButton3.BackgroundColor3 = Color3.new(0.15, 0.15, 0.15)
TextButton3.Text = "  VIRTUAL EGG"
TextButton3.TextColor3 = Color3.new(1, 1, 1)
TextButton3.Font = Enum.Font.GothamBold
TextButton3.TextSize = 13
TextButton3.TextXAlignment = Enum.TextXAlignment.Left
local UICorner4 = Instance.new("UICorner", TextButton3)
UICorner4.CornerRadius = UDim.new(0, 6)
local Frame3 = Instance.new("Frame", ScrollingFrame)
Frame3.Size = UDim2.new(1, -10, 0, 45)
Frame3.BackgroundColor3 = Color3.new(0.08, 0.08, 0.08)
local UICorner5 = Instance.new("UICorner", Frame3)
UICorner5.CornerRadius = UDim.new(0, 8)
local TextLabel4 = Instance.new("TextLabel", Frame3)
TextLabel4.Size = UDim2.new(0.6, 0, 1, 0)
TextLabel4.Position = UDim2.new(0, 15, 0, 0)
TextLabel4.Text = "AUTO COLLET EGG"
TextLabel4.TextColor3 = Color3.new(1, 1, 1)
TextLabel4.Font = Enum.Font.GothamBold
TextLabel4.TextSize = 13
TextLabel4.TextXAlignment = Enum.TextXAlignment.Left
TextLabel4.BackgroundTransparency = 1
local TextButton4 = Instance.new("TextButton", Frame3)
TextButton4.Size = UDim2.new(0, 42, 0, 20)
TextButton4.Position = UDim2.new(1, -50, 0.5, -10)
TextButton4.BackgroundColor3 = Color3.new(0.15, 0.15, 0.15)
TextButton4.Text = ""
local UICorner6 = Instance.new("UICorner", TextButton4)
UICorner6.CornerRadius = UDim.new(1, 0)
local Frame4 = Instance.new("Frame", TextButton4)
Frame4.Size = UDim2.new(0, 14, 0, 14)
Frame4.Position = UDim2.new(0, 3, 0.5, -7)
Frame4.BackgroundColor3 = Color3.new(1, 1, 1)
local UICorner7 = Instance.new("UICorner", Frame4)
UICorner7.CornerRadius = UDim.new(1, 0)
TextButton4.MouseButton1Click:Connect(function()
	--@1 
	local tween5 = TweenService:Create(Frame4, TweenInfo.new(0.2), { Position = UDim2.new(1, -17, 0.5, -7) })
	--@1 
	tween5:Play()
	--@1 
	TextButton4.BackgroundColor3 = Color3.new(0, 0.8, 0.2)
	--@1 
	_G.AutoEgg = true
	--@9 
	local connection = RunService.Stepped:Connect(function(time, deltaTime)
		--@1 
		local descendants8 = game.Players.LocalPlayer.Character:GetDescendants()
		--@4 
		for k17, v17 in pairs(descendants8) do
			--@1 
			v17.CanCollide = false
		end
	end)
	--@1 
	local HumanoidRootPart = game.Players.LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
	--@1 
	HumanoidRootPart:FindFirstChild("MoonlightHub_AntiGrav")
	--@133 
	task.spawn(function(...)
		--@1 
		local v = workspace:FindFirstChild(" ")
		--@1 
		local children2 = v:GetChildren()
		--@2 
		for k2, v2 in pairs(children2) do
		end
		--@1 
		local descendants = workspace:GetDescendants()
		--@2 
		for k3, v3 in pairs(descendants) do
		end
		--@1 
		local HumanoidRootPart2 = game.Players.LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
		--@1 
		TextLabel3.Text = "Trạng thái: WAIT (1/1)"
		--@1 
		TextLabel3.TextColor3 = Color3.fromRGB(50, 150, 255)
		--@1 
		local tween6 = TweenService:Create(HumanoidRootPart2, TweenInfo.new(((HumanoidRootPart2.Position - (v.CFrame.Position + Vector3.new(0, 150, 0))).Magnitude / 250), Enum.EasingStyle.Linear), { CFrame = CFrame.new((v.CFrame.Position + Vector3.new(0, 150, 0))) })
		--@1 
		tween6:Play()
		--@1 
		local v2 = workspace:FindFirstChild(" ")
		--@1 
		local children3 = v2:GetChildren()
		--@2 
		for k4, v4 in pairs(children3) do
		end
		--@1 
		local descendants2 = workspace:GetDescendants()
		--@2 
		for k5, v5 in pairs(descendants2) do
		end
		--@1 
		local v3 = workspace:FindFirstChild(" ")
		--@1 
		local children4 = v3:GetChildren()
		--@2 
		for k6, v6 in pairs(children4) do
		end
		--@1 
		local descendants3 = workspace:GetDescendants()
		--@2 
		for k7, v7 in pairs(descendants3) do
		end
		--@1 
		local HumanoidRootPart3 = game.Players.LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
		--@1 
		TextLabel3.Text = "Trạng thái: WAIT (1/1)"
		--@1 
		TextLabel3.TextColor3 = Color3.fromRGB(50, 150, 255)
		--@1 
		local tween7 = TweenService:Create(HumanoidRootPart3, TweenInfo.new(((HumanoidRootPart3.Position - (v.CFrame.Position + Vector3.new(0, 150, 0))).Magnitude / 250), Enum.EasingStyle.Linear), { CFrame = CFrame.new((v.CFrame.Position + Vector3.new(0, 150, 0))) })
		--@1 
		tween7:Play()
		--@1 
		local v4 = workspace:FindFirstChild(" ")
		--@1 
		local children5 = v4:GetChildren()
		--@2 
		for k8, v8 in pairs(children5) do
		end
		--@1 
		local descendants4 = workspace:GetDescendants()
		--@2 
		for k9, v9 in pairs(descendants4) do
		end
		--@1 
		local v5 = workspace:FindFirstChild(" ")
		--@1 
		local children6 = v5:GetChildren()
		--@2 
		for k10, v10 in pairs(children6) do
		end
		--@1 
		local descendants5 = workspace:GetDescendants()
		--@2 
		for k11, v11 in pairs(descendants5) do
		end
		--@1 
		local HumanoidRootPart4 = game.Players.LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
		--@1 
		TextLabel3.Text = "Trạng thái: WAIT (1/1)"
		--@1 
		TextLabel3.TextColor3 = Color3.fromRGB(50, 150, 255)
		--@1 
		local tween8 = TweenService:Create(HumanoidRootPart4, TweenInfo.new(((HumanoidRootPart4.Position - (v.CFrame.Position + Vector3.new(0, 150, 0))).Magnitude / 250), Enum.EasingStyle.Linear), { CFrame = CFrame.new((v.CFrame.Position + Vector3.new(0, 150, 0))) })
		--@1 
		tween8:Play()
		--@1 
		local v6 = workspace:FindFirstChild(" ")
		--@1 
		local children7 = v6:GetChildren()
		--@2 
		for k12, v12 in pairs(children7) do
		end
		--@1 
		local descendants6 = workspace:GetDescendants()
		--@2 
		for k13, v13 in pairs(descendants6) do
		end
		--@1 
		_G.AutoEgg = false
		--@1 
		TextLabel3.Text = "Trạng thái: WAIT..."
		--@1 
		TextLabel3.TextColor3 = Color3.fromRGB(150, 0, 255)
		--@1 
		local response = game:HttpGet("https://games.roblox.com/v1/games/0/servers/Public?sortOrder=Asc&limit=100")
		--@1 
		local data = game.HttpService:JSONDecode(response)
		--@10 
		for k14, v14 in pairs(data.data) do
			--@1 
			-- condition: v14.playing < v14.maxPlayers  (assumed true)
			--@1 
			local TeleportService = game:GetService("TeleportService")
			--@1 
			TeleportService:TeleportToPlaceInstance(0, v14.id, game.Players.LocalPlayer)
			--@1 
			task.wait(4)
		end
		--@1 
		connection:Disconnect()
		--@1 
		local HumanoidRootPart5 = game.Players.LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
		--@1 
		local MoonlightHub_AntiGrav = HumanoidRootPart5:FindFirstChild("MoonlightHub_AntiGrav")
		--@1 
		MoonlightHub_AntiGrav:Destroy()
	end)
end)
local Frame5 = Instance.new("Frame", ScrollingFrame)
Frame5.Size = UDim2.new(1, -10, 0, 45)
Frame5.BackgroundColor3 = Color3.new(0.08, 0.08, 0.08)
local UICorner8 = Instance.new("UICorner", Frame5)
UICorner8.CornerRadius = UDim.new(0, 8)
local TextLabel5 = Instance.new("TextLabel", Frame5)
TextLabel5.Size = UDim2.new(0.6, 0, 1, 0)
TextLabel5.Position = UDim2.new(0, 15, 0, 0)
TextLabel5.Text = "ESP EGG"
TextLabel5.TextColor3 = Color3.new(1, 1, 1)
TextLabel5.Font = Enum.Font.GothamBold
TextLabel5.TextSize = 13
TextLabel5.TextXAlignment = Enum.TextXAlignment.Left
TextLabel5.BackgroundTransparency = 1
local TextButton5 = Instance.new("TextButton", Frame5)
TextButton5.Size = UDim2.new(0, 42, 0, 20)
TextButton5.Position = UDim2.new(1, -50, 0.5, -10)
TextButton5.BackgroundColor3 = Color3.new(0.15, 0.15, 0.15)
TextButton5.Text = ""
local UICorner9 = Instance.new("UICorner", TextButton5)
UICorner9.CornerRadius = UDim.new(1, 0)
local Frame6 = Instance.new("Frame", TextButton5)
Frame6.Size = UDim2.new(0, 14, 0, 14)
Frame6.Position = UDim2.new(0, 3, 0.5, -7)
Frame6.BackgroundColor3 = Color3.new(1, 1, 1)
local UICorner10 = Instance.new("UICorner", Frame6)
UICorner10.CornerRadius = UDim.new(1, 0)
TextButton5.MouseButton1Click:Connect(function()
	--@1 
	local tween9 = TweenService:Create(Frame6, TweenInfo.new(0.2), { Position = UDim2.new(1, -17, 0.5, -7) })
	--@1 
	tween9:Play()
	--@1 
	TextButton5.BackgroundColor3 = Color3.new(0, 0.8, 0.2)
	--@15 
	task.spawn(function(...)
		--@1 
		_G.ESP_Egg = true
		--@1 
		task.wait(1)
		--@1 
		local descendants7 = workspace:GetDescendants()
		--@2 
		for k15, v15 in pairs(descendants7) do
		end
		--@1 
		task.wait(1)
		--@1 
		-- [envlog] the statements above repeat forever (loop)
	end)
end)
local ScrollingFrame2 = Instance.new("ScrollingFrame", Frame)
ScrollingFrame2.Size = UDim2.new(1, -170, 1, -20)
ScrollingFrame2.Position = UDim2.new(0, 160, 0, 10)
ScrollingFrame2.BackgroundTransparency = 1
ScrollingFrame2.ScrollBarThickness = 2
ScrollingFrame2.Visible = false
ScrollingFrame2.BorderSizePixel = 0
local UIListLayout2 = Instance.new("UIListLayout", ScrollingFrame2)
UIListLayout2.Padding = UDim.new(0, 8)
local TextLabel6 = Instance.new("TextLabel", ScrollingFrame2)
TextLabel6.Size = UDim2.new(1, -10, 0, 30)
TextLabel6.BackgroundTransparency = 1
TextLabel6.Text = "Virtual Egg Farm"
TextLabel6.TextColor3 = Color3.fromRGB(0, 255, 150)
TextLabel6.Font = Enum.Font.GothamBold
TextLabel6.TextSize = 14
TextLabel6.TextXAlignment = Enum.TextXAlignment.Left
local TextLabel7 = Instance.new("TextLabel", ScrollingFrame2)
TextLabel7.Size = UDim2.new(1, -10, 0, 25)
TextLabel7.BackgroundTransparency = 1
TextLabel7.Text = "Trạng thái: WAIT..."
TextLabel7.TextColor3 = Color3.fromRGB(200, 200, 200)
TextLabel7.Font = Enum.Font.GothamMedium
TextLabel7.TextSize = 13
TextLabel7.TextXAlignment = Enum.TextXAlignment.Left
local TextLabel8 = Instance.new("TextLabel", ScrollingFrame2)
TextLabel8.Size = UDim2.new(1, -10, 0, 25)
TextLabel8.BackgroundTransparency = 1
TextLabel8.Text = "🍬 Candy Egg: 0 / 10000"
TextLabel8.TextColor3 = Color3.fromRGB(255, 200, 80)
TextLabel8.Font = Enum.Font.GothamMedium
TextLabel8.TextSize = 13
TextLabel8.TextXAlignment = Enum.TextXAlignment.Left
TextButton2.MouseButton1Click:Connect(function()
	--@1 
	ScrollingFrame.Visible = true
	--@1 
	ScrollingFrame2.Visible = false
	--@1 
	TextButton2.BackgroundColor3 = Color3.new(0, 0.8, 0.2)
	--@1 
	TextButton3.BackgroundColor3 = Color3.new(0.15, 0.15, 0.15)
end)
TextButton3.MouseButton1Click:Connect(function()
	--@1 
	ScrollingFrame.Visible = false
	--@1 
	ScrollingFrame2.Visible = true
	--@1 
	TextButton2.BackgroundColor3 = Color3.new(0.15, 0.15, 0.15)
	--@1 
	TextButton3.BackgroundColor3 = Color3.new(0, 0.8, 0.2)
end)
getgenv().AutoCollectVirtual = false
local Frame7 = Instance.new("Frame", ScrollingFrame2)
Frame7.Size = UDim2.new(1, -10, 0, 45)
Frame7.BackgroundColor3 = Color3.new(0.08, 0.08, 0.08)
local UICorner11 = Instance.new("UICorner", Frame7)
UICorner11.CornerRadius = UDim.new(0, 8)
local TextLabel9 = Instance.new("TextLabel", Frame7)
TextLabel9.Size = UDim2.new(0.6, 0, 1, 0)
TextLabel9.Position = UDim2.new(0, 15, 0, 0)
TextLabel9.Text = "AUTO VIRTUAL EGG"
TextLabel9.TextColor3 = Color3.new(1, 1, 1)
TextLabel9.Font = Enum.Font.GothamBold
TextLabel9.TextSize = 13
TextLabel9.TextXAlignment = Enum.TextXAlignment.Left
TextLabel9.BackgroundTransparency = 1
local TextButton6 = Instance.new("TextButton", Frame7)
TextButton6.Size = UDim2.new(0, 42, 0, 20)
TextButton6.Position = UDim2.new(1, -50, 0.5, -10)
TextButton6.BackgroundColor3 = Color3.new(0.15, 0.15, 0.15)
TextButton6.Text = ""
local UICorner12 = Instance.new("UICorner", TextButton6)
UICorner12.CornerRadius = UDim.new(1, 0)
local Frame8 = Instance.new("Frame", TextButton6)
Frame8.Size = UDim2.new(0, 14, 0, 14)
Frame8.Position = UDim2.new(0, 3, 0.5, -7)
Frame8.BackgroundColor3 = Color3.new(1, 1, 1)
local UICorner13 = Instance.new("UICorner", Frame8)
UICorner13.CornerRadius = UDim.new(1, 0)
TextButton6.MouseButton1Click:Connect(function()
	--@1 
	local tween10 = TweenService:Create(Frame8, TweenInfo.new(0.2), { Position = UDim2.new(1, -17, 0.5, -7) })
	--@1 
	tween10:Play()
	--@1 
	TextButton6.BackgroundColor3 = Color3.new(0, 0.8, 0.2)
	--@1 
	getgenv().AutoCollectVirtual = true
	--@1 
	TextLabel7.Text = "Trạng thái: STARTING..."
	--@1 
	TextLabel7.TextColor3 = Color3.fromRGB(100, 200, 255)
	--@1 
	local ReplicatedStorage = game:GetService("ReplicatedStorage")
	--@1 
	local Modules = ReplicatedStorage:WaitForChild("Modules")
	--@1 
	local Net = Modules:WaitForChild("Net")
	--@1 
	local REEasterServiceRE = Net:WaitForChild("RE/EasterServiceRE")
	--@1 
	local Remotes = ReplicatedStorage:WaitForChild("Remotes")
	--@1 
	local CommF_ = Remotes:WaitForChild("CommF_")
	--@12 
	task.spawn(function(...)
		--@1 
		CommF_:InvokeServer("getInventory")
		--@1 
		task.wait(5)
		--@1 
		CommF_:InvokeServer("getInventory")
		--@1 
		task.wait(5)
		--@1 
		-- [envlog] the statements above repeat forever (loop)
	end)
	--@20 
	task.spawn(function(...)
		--@1 
		TextLabel7.Text = "Trạng thái: COLLECTING..."
		--@1 
		TextLabel7.TextColor3 = Color3.fromRGB(255, 200, 0)
		--@1 
		REEasterServiceRE:FireServer("CollectVirtualEgg", { VirtualEggName = "Pirate Egg" })
		--@1 
		task.wait(0.6)
		--@1 
		TextLabel7.Text = "Trạng thái: COLLECTING..."
		--@1 
		TextLabel7.TextColor3 = Color3.fromRGB(255, 200, 0)
		--@1 
		REEasterServiceRE:FireServer("CollectVirtualEgg", { VirtualEggName = "Pirate Egg" })
		--@1 
		task.wait(0.6)
		--@1 
		-- [envlog] the statements above repeat forever (loop)
	end)
end)
task.spawn(function(...)
	--@1 
	local Frame9 = Instance.new("Frame", ScreenGui)
	--@1 
	Frame9.Size = UDim2.new(0, 320, 0, 150)
	--@1 
	Frame9.Position = UDim2.new(0.5, -160, 0.5, -75)
	--@1 
	Frame9.BackgroundColor3 = Color3.new(0.06, 0.06, 0.06)
	--@1 
	local UICorner14 = Instance.new("UICorner", Frame9)
	--@1 
	UICorner14.CornerRadius = UDim.new(0, 15)
	--@1 
	local TextLabel10 = Instance.new("TextLabel", Frame9)
	--@1 
	TextLabel10.Size = UDim2.new(1, 0, 1, -40)
	--@1 
	TextLabel10.Text = "MOONLIGHT HUB"
	--@1 
	TextLabel10.TextColor3 = Color3.new(0, 0.8, 0.2)
	--@1 
	TextLabel10.Font = Enum.Font.GothamBlack
	--@1 
	TextLabel10.TextSize = 45
	--@1 
	TextLabel10.BackgroundTransparency = 1
	--@1 
	TextLabel10.TextTransparency = 1
	--@1 
	local Frame10 = Instance.new("Frame", Frame9)
	--@1 
	Frame10.Size = UDim2.new(0.8, 0, 0, 4)
	--@1 
	Frame10.Position = UDim2.new(0.1, 0, 0.8, 0)
	--@1 
	Frame10.BackgroundColor3 = Color3.new(0.15, 0.15, 0.15)
	--@1 
	local Frame11 = Instance.new("Frame", Frame10)
	--@1 
	Frame11.Size = UDim2.new(0, 0, 1, 0)
	--@1 
	Frame11.BackgroundColor3 = Color3.new(0, 0.8, 0.2)
	--@1 
	local UICorner15 = Instance.new("UICorner", Frame11)
	--@1 
	UICorner15.CornerRadius = UDim.new(1, 0)
	--@1 
	local tween = TweenService:Create(TextLabel10, TweenInfo.new(0.8), { TextTransparency = 0 })
	--@1 
	tween:Play()
	--@1 
	local tween2 = TweenService:Create(Frame11, TweenInfo.new(1.2), { Size = UDim2.new(1, 0, 1, 0) })
	--@1 
	tween2:Play()
	--@1 
	task.wait(1.4)
	--@1 
	local tween3 = TweenService:Create(Frame9, TweenInfo.new(0.4, Enum.EasingStyle.Back), { Size = UDim2.new(0, 0, 0, 0) })
	--@1 
	tween3:Play()
	--@1 
	task.wait(0.4)
	--@1 
	Frame9:Destroy()
	--@1 
	TextButton.Visible = true
	--@1 
	Frame.Visible = true
	--@1 
	Frame.Size = UDim2.new(0, 0, 0, 0)
	--@1 
	local tween4 = TweenService:Create(Frame, TweenInfo.new(0.6, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Size = UDim2.new(0, 520, 0, 340) })
	--@1 
	tween4:Play()
end)
TextButton.MouseButton1Click:Connect(function()
	--@1 
	local tween11 = TweenService:Create(Frame, TweenInfo.new(0.4, Enum.EasingStyle.Back, Enum.EasingDirection.In), { Size = UDim2.new(0, 0, 0, 0) })
	--@1 
	tween11:Play()
	--@1 
	tween11.Completed:Wait()
	--@1 
	Frame.Visible = false
end)
