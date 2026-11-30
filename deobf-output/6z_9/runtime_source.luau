task.spawn(function(...)
end)
task.spawn(function(...)
end)
task.delay(164, function(...)
end)
local ScreenGui = Instance.new("ScreenGui")
local Frame = Instance.new("Frame")
Frame.Position = UDim2.new(0, 0, 0, 0)
Frame.Size = UDim2.new(0, 244, 0, 210)
Frame.Parent = ScreenGui
local Path2D = Instance.new("Path2D")
Path2D.Parent = Frame
Path2D:SetControlPoints({ Path2DControlPoint.new(UDim2.new(0.5, 9, 0.125, 2), UDim2.new(0, 0, 0, 0), UDim2.new(0, -8, 0.125, 2)), Path2DControlPoint.new(UDim2.new(0, -1, 0.3125, -9), UDim2.new(0, 0, 0, 0), UDim2.new(0, 2, -0.125, 0)), Path2DControlPoint.new(UDim2.new(0.1875, 6, 0.3125, -1), UDim2.new(0.125, -8, -0.125, -6), UDim2.new(-0.125, -2, 0, -8)) })
Path2D:GetLength()
Path2D:GetPositionOnCurve(0.375)
Path2D:GetPositionOnCurve(0.63636362552642822)
Path2D:GetTangentOnCurve(0.53846156597137451)
Path2D:GetTangentOnCurve(0.77777779102325439)
Path2D:GetPositionOnCurveArcLength(0.40000000596046448)
Path2D:GetPositionOnCurveArcLength(0.20000000298023224)
Path2D:GetPositionOnCurveArcLength(0.2222222238779068)
Path2D:GetTangentOnCurveArcLength(0.27272728085517883)
Path2D:GetTangentOnCurveArcLength(0.25)
Path2D:GetTangentOnCurveArcLength(0.58333331346511841)
ScreenGui:Destroy()
local ScreenGui2 = Instance.new("ScreenGui")
local Frame2 = Instance.new("Frame")
Frame2.Position = UDim2.new(0, 708, 0, 527)
Frame2.Size = UDim2.new(0, 1143, 0, 878)
Frame2.Parent = ScreenGui2
local TextButton = Instance.new("TextButton")
TextButton.Position = UDim2.new(0.5, 123, -1, -63)
TextButton.Size = UDim2.new(0, 96, 0.5, 103)
TextButton.AnchorPoint = Vector2.new(0.5, 0.453125)
TextButton.LayoutOrder = 9
TextButton.Rotation = 506
TextButton.Parent = Frame2
local UIPadding = Instance.new("UIPadding")
UIPadding.PaddingTop = UDim.new(0.28125, 2)
UIPadding.PaddingBottom = UDim.new(1, 15)
UIPadding.PaddingLeft = UDim.new(0.328125, 12)
UIPadding.PaddingRight = UDim.new(0.90625, 8)
UIPadding.Parent = TextButton
local UIScale = Instance.new("UIScale")
UIScale.Scale = 0.5625
UIScale.Parent = TextButton
local TextLabel = Instance.new("TextLabel")
TextLabel.Position = UDim2.new(1.3125, -14, 0.25, 0)
TextLabel.Size = UDim2.new(0.5, 7, 1, 123)
TextLabel.AnchorPoint = Vector2.new(1, 0.5)
TextLabel.LayoutOrder = 5
TextLabel.Rotation = 664
TextLabel.Parent = TextButton
local TextLabel2 = Instance.new("TextLabel")
TextLabel2.Position = UDim2.new(-0.5, -32, -0.6875, 96)
TextLabel2.Size = UDim2.new(0.5, 140, 1, 33)
TextLabel2.LayoutOrder = 6
TextLabel2.Rotation = -40
TextLabel2.Parent = TextLabel
local UIScale2 = Instance.new("UIScale")
UIScale2.Scale = 1.25
UIScale2.Parent = TextLabel2
local UIPadding2 = Instance.new("UIPadding")
UIPadding2.PaddingTop = UDim.new(0, 12)
UIPadding2.PaddingBottom = UDim.new(0.796875, 14)
UIPadding2.PaddingLeft = UDim.new(0, 17)
UIPadding2.PaddingRight = UDim.new(1, 13)
UIPadding2.Parent = TextLabel2
local TextButton2 = Instance.new("TextButton")
TextButton2.Position = UDim2.new(-1, 148, 0.5, -66)
TextButton2.Size = UDim2.new(0.65625, 26, 0.625, 147)
TextButton2.AnchorPoint = Vector2.new(0.9375, 0.21875)
TextButton2.LayoutOrder = 3
TextButton2.Rotation = -717
TextButton2.Parent = TextLabel
local TextButton3 = Instance.new("TextButton")
TextButton3.Position = UDim2.new(-1.9375, 131, 1.75, -108)
TextButton3.Size = UDim2.new(0, 69, 0, 97)
TextButton3.LayoutOrder = 3
TextButton3.Rotation = -368
TextButton3.Parent = TextButton2
local TextLabel3 = Instance.new("TextLabel")
TextLabel3.Position = UDim2.new(0.421875, -102, 1.25, 69)
TextLabel3.Size = UDim2.new(0.625, 61, 0.25, 93)
TextLabel3.AnchorPoint = Vector2.new(1, 0.25)
TextLabel3.LayoutOrder = 8
TextLabel3.Rotation = -337
TextLabel3.Parent = TextButton2
local UIPadding3 = Instance.new("UIPadding")
UIPadding3.PaddingTop = UDim.new(0.5, 13)
UIPadding3.PaddingBottom = UDim.new(0, 5)
UIPadding3.PaddingLeft = UDim.new(0.25, 1)
UIPadding3.PaddingRight = UDim.new(0.6875, 11)
UIPadding3.Parent = TextLabel3
local TextButton4 = Instance.new("TextButton")
TextButton4.Position = UDim2.new(-1, 130, -1, 105)
TextButton4.Size = UDim2.new(0.4375, 91, 0, 32)
TextButton4.Rotation = 680
TextButton4.Parent = TextLabel3
local UISizeConstraint = Instance.new("UISizeConstraint")
UISizeConstraint.MinSize = Vector2.new(15, 18)
UISizeConstraint.MaxSize = Vector2.new(1805, 164)
UISizeConstraint.Parent = TextButton4
local UIScale3 = Instance.new("UIScale")
UIScale3.Scale = 1.53125
UIScale3.Parent = TextButton4
local TextButton5 = Instance.new("TextButton")
TextButton5.Position = UDim2.new(0.1875, -22, 0.703125, 117)
TextButton5.Size = UDim2.new(1, 43, 0, 50)
TextButton5.AnchorPoint = Vector2.new(0.75, 0.34375)
TextButton5.LayoutOrder = 3
TextButton5.Rotation = -267
TextButton5.Parent = TextButton3
local Frame3 = Instance.new("Frame")
Frame3.Position = UDim2.new(0.375, 114, -1, -105)
Frame3.Size = UDim2.new(0, 9, 0.515625, 66)
Frame3.AnchorPoint = Vector2.new(0.25, 0.625)
Frame3.LayoutOrder = 3
Frame3.Rotation = 91
Frame3.Parent = TextLabel2
