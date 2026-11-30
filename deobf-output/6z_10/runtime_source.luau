task.spawn(function(...)
end)
task.spawn(function(...)
end)
task.delay(51, function(...)
end)
local ScreenGui = Instance.new("ScreenGui")
local Frame = Instance.new("Frame")
Frame.Position = UDim2.new(0, 0, 0, 0)
Frame.Size = UDim2.new(0, 136, 0, 234)
Frame.Parent = ScreenGui
local Path2D = Instance.new("Path2D")
Path2D.Parent = Frame
Path2D:SetControlPoints({ Path2DControlPoint.new(UDim2.new(0, -9, 0.5, 5), UDim2.new(0, 0, 0, 0), UDim2.new(0, 0, 0, 0)), Path2DControlPoint.new(UDim2.new(0, -5, 0, 3), UDim2.new(-0.125, -4, -0.125, 2), UDim2.new(0, 0, 0, 0)), Path2DControlPoint.new(UDim2.new(0.5, -7, 0.4375, 0), UDim2.new(0, 0, 0, 0), UDim2.new(0, -5, -0.125, -5)), Path2DControlPoint.new(UDim2.new(0.125, 8, 0, -9), UDim2.new(-0.125, 3, 0, -7), UDim2.new(-0.125, 5, 0, -2)), Path2DControlPoint.new(UDim2.new(0.375, 9, 0, -6), UDim2.new(0, -6, 0, 0), UDim2.new(0, 1, 0, 5)) })
Path2D:GetLength()
Path2D:GetPositionOnCurve(0.20000000298023224)
Path2D:GetPositionOnCurve(0.91666668653488159)
Path2D:GetTangentOnCurve(0.75)
Path2D:GetTangentOnCurve(0.36363637447357178)
Path2D:GetTangentOnCurve(0.5)
Path2D:GetTangentOnCurve(0.45454546809196472)
Path2D:GetPositionOnCurveArcLength(0.66666668653488159)
Path2D:GetPositionOnCurveArcLength(0.83333331346511841)
Path2D:GetPositionOnCurveArcLength(0.076923079788684845)
Path2D:GetTangentOnCurveArcLength(0.20000000298023224)
Path2D:GetTangentOnCurveArcLength(0.58333331346511841)
ScreenGui:Destroy()
local ScreenGui2 = Instance.new("ScreenGui")
local Frame2 = Instance.new("Frame")
Frame2.Position = UDim2.new(0, 311, 0, -342)
Frame2.Size = UDim2.new(0, 933, 0, 670)
Frame2.Parent = ScreenGui2
local TextButton = Instance.new("TextButton")
TextButton.Position = UDim2.new(-1, 20, 1.5, -17)
TextButton.Size = UDim2.new(0.125, 41, 1, 143)
TextButton.AnchorPoint = Vector2.new(0.015625, 0.15625)
TextButton.LayoutOrder = 6
TextButton.Rotation = 467
TextButton.Parent = Frame2
local UIScale = Instance.new("UIScale")
UIScale.Scale = 1.875
UIScale.Parent = TextButton
local Frame3 = Instance.new("Frame")
Frame3.Position = UDim2.new(0.65625, -143, 0, -4)
Frame3.Size = UDim2.new(0.5, 142, 0.25, 60)
Frame3.LayoutOrder = 6
Frame3.Parent = Frame2
local UIPadding = Instance.new("UIPadding")
UIPadding.PaddingTop = UDim.new(0, 18)
UIPadding.PaddingBottom = UDim.new(0.4375, 13)
UIPadding.PaddingLeft = UDim.new(1, 18)
UIPadding.PaddingRight = UDim.new(0.4375, 13)
UIPadding.Parent = Frame3
local UISizeConstraint = Instance.new("UISizeConstraint")
UISizeConstraint.MinSize = Vector2.new(17, 20)
UISizeConstraint.MaxSize = Vector2.new(453, 1834)
UISizeConstraint.Parent = Frame3
local UIScale2 = Instance.new("UIScale")
UIScale2.Scale = 1.296875
UIScale2.Parent = Frame3
local TextLabel = Instance.new("TextLabel")
TextLabel.Position = UDim2.new(-1.875, -16, 0, 22)
TextLabel.Size = UDim2.new(0.375, 42, 0.25, 63)
TextLabel.AnchorPoint = Vector2.new(0.03125, 0.9375)
TextLabel.LayoutOrder = 5
TextLabel.Rotation = -68
TextLabel.Parent = TextButton
local Frame4 = Instance.new("Frame")
Frame4.Position = UDim2.new(-2, -150, -1.171875, -37)
Frame4.Size = UDim2.new(0.46875, 126, 0.5, 148)
Frame4.AnchorPoint = Vector2.new(0.84375, 0.5)
Frame4.LayoutOrder = 7
Frame4.Rotation = 713
Frame4.Parent = Frame2
local TextLabel2 = Instance.new("TextLabel")
TextLabel2.Position = UDim2.new(2, 18, 0, -26)
TextLabel2.Size = UDim2.new(0, 104, 0.75, 12)
TextLabel2.LayoutOrder = 6
TextLabel2.Rotation = -266
TextLabel2.Parent = Frame4
local UIScale3 = Instance.new("UIScale")
UIScale3.Parent = TextLabel2
local Frame5 = Instance.new("Frame")
Frame5.Position = UDim2.new(1, -38, -2, -18)
Frame5.Size = UDim2.new(0.5, 38, 0.3125, 102)
Frame5.AnchorPoint = Vector2.new(1, 0.25)
Frame5.Rotation = -189
Frame5.Parent = TextLabel
