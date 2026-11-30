task.spawn(function(...)
end)
task.spawn(function(...)
end)
task.delay(918, function(...)
end)
local ScreenGui = Instance.new("ScreenGui")
local Frame = Instance.new("Frame")
Frame.Position = UDim2.new(0, 0, 0, 0)
Frame.Size = UDim2.new(0, 112, 0, 202)
Frame.Parent = ScreenGui
local Path2D = Instance.new("Path2D")
Path2D.Parent = Frame
Path2D:SetControlPoints({ Path2DControlPoint.new(UDim2.new(0.125, 9, 0.25, 5), UDim2.new(0, 0, 0, 0), UDim2.new(0, 4, 0, -4)), Path2DControlPoint.new(UDim2.new(0.5, -8, 0, -3), UDim2.new(0, 0, 0, 0), UDim2.new(0, 0, 0, 0)), Path2DControlPoint.new(UDim2.new(0.5, 7, 0.25, 9), UDim2.new(0, -8, 0, -3), UDim2.new(0, 0, 0, 6)), Path2DControlPoint.new(UDim2.new(0.4375, 4, 0.25, 2), UDim2.new(0, 4, -0.125, 5), UDim2.new(0.0625, 2, 0, -3)), Path2DControlPoint.new(UDim2.new(0, 3, 0.25, -2), UDim2.new(0, 0, 0, 0), UDim2.new(0, -6, 0.125, 1)) })
Path2D:GetLength()
Path2D:GetPositionOnCurve(0.81818181276321411)
Path2D:GetPositionOnCurve(0.75)
Path2D:GetTangentOnCurve(0.89999997615814209)
Path2D:GetTangentOnCurve(0.1428571492433548)
Path2D:GetPositionOnCurveArcLength(0.1666666716337204)
Path2D:GetPositionOnCurveArcLength(0.92857140302658081)
Path2D:GetTangentOnCurveArcLength(0.3333333432674408)
Path2D:GetTangentOnCurveArcLength(0.5)
Path2D:GetTangentOnCurveArcLength(0.3333333432674408)
ScreenGui:Destroy()
local ScreenGui2 = Instance.new("ScreenGui")
local Frame2 = Instance.new("Frame")
Frame2.Position = UDim2.new(0, -812, 0, 264)
Frame2.Size = UDim2.new(0, 543, 0, 1850)
Frame2.Parent = ScreenGui2
local TextLabel = Instance.new("TextLabel")
TextLabel.Position = UDim2.new(-0.171875, 28, -1.25, 40)
TextLabel.Size = UDim2.new(0.5, 78, 1, 30)
TextLabel.AnchorPoint = Vector2.new(0.4375, 0.5)
TextLabel.LayoutOrder = 4
TextLabel.Rotation = -637
TextLabel.Parent = Frame2
local Frame3 = Instance.new("Frame")
Frame3.Position = UDim2.new(-1.75, -99, 2, 49)
Frame3.Size = UDim2.new(0.75, 51, 1, 42)
Frame3.AnchorPoint = Vector2.new(0.5, 0)
Frame3.LayoutOrder = 7
Frame3.Rotation = -581
Frame3.Parent = TextLabel
local UIScale = Instance.new("UIScale")
UIScale.Scale = 0.5
UIScale.Parent = Frame3
local UIPadding = Instance.new("UIPadding")
UIPadding.PaddingTop = UDim.new(0.765625, 19)
UIPadding.PaddingBottom = UDim.new(0.6875, 8)
UIPadding.PaddingLeft = UDim.new(0.5, 15)
UIPadding.PaddingRight = UDim.new(1, 15)
UIPadding.Parent = Frame3
local TextLabel2 = Instance.new("TextLabel")
TextLabel2.Position = UDim2.new(0, 124, 0, -135)
TextLabel2.Size = UDim2.new(0.359375, 43, 0.5, 22)
TextLabel2.AnchorPoint = Vector2.new(0.5, 1)
TextLabel2.LayoutOrder = 1
TextLabel2.Rotation = -274
TextLabel2.Parent = Frame3
local TextButton = Instance.new("TextButton")
TextButton.Position = UDim2.new(2, 56, -0.34375, -76)
TextButton.Size = UDim2.new(0.875, 1, 0, 28)
TextButton.Rotation = -584
TextButton.Parent = TextLabel
local UIScale2 = Instance.new("UIScale")
UIScale2.Scale = 1.21875
UIScale2.Parent = TextButton
local UIPadding2 = Instance.new("UIPadding")
UIPadding2.PaddingTop = UDim.new(0.125, 15)
UIPadding2.PaddingBottom = UDim.new(0.6875, 18)
UIPadding2.PaddingLeft = UDim.new(1, 0)
UIPadding2.PaddingRight = UDim.new(0.171875, 7)
UIPadding2.Parent = TextButton
local UISizeConstraint = Instance.new("UISizeConstraint")
UISizeConstraint.MinSize = Vector2.new(38, 47)
UISizeConstraint.MaxSize = Vector2.new(2004, 1628)
UISizeConstraint.Parent = TextButton
local TextLabel3 = Instance.new("TextLabel")
TextLabel3.Position = UDim2.new(0.25, 64, -2, 114)
TextLabel3.Size = UDim2.new(0.25, 108, 0.875, 109)
TextLabel3.LayoutOrder = 1
TextLabel3.Parent = TextLabel2
local TextLabel4 = Instance.new("TextLabel")
TextLabel4.Position = UDim2.new(1.5, -102, -1.625, 66)
TextLabel4.Size = UDim2.new(0, 47, 0.6875, 106)
TextLabel4.AnchorPoint = Vector2.new(0, 0.375)
TextLabel4.LayoutOrder = 2
TextLabel4.Rotation = 25
TextLabel4.Parent = TextLabel3
local UIPadding3 = Instance.new("UIPadding")
UIPadding3.PaddingTop = UDim.new(0.625, 15)
UIPadding3.PaddingBottom = UDim.new(0.9375, 8)
UIPadding3.PaddingLeft = UDim.new(0.25, 4)
UIPadding3.PaddingRight = UDim.new(0.25, 8)
UIPadding3.Parent = TextLabel4
local UISizeConstraint2 = Instance.new("UISizeConstraint")
UISizeConstraint2.MinSize = Vector2.new(6, 43)
UISizeConstraint2.MaxSize = Vector2.new(216, 354)
UISizeConstraint2.Parent = TextLabel4
local UIScale3 = Instance.new("UIScale")
UIScale3.Scale = 1.0625
UIScale3.Parent = TextLabel4
