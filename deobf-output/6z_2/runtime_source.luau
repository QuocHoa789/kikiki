task.spawn(function(...)
end)
task.spawn(function(...)
end)
task.delay(723, function(...)
end)
local ScreenGui = Instance.new("ScreenGui")
local Frame = Instance.new("Frame")
Frame.Position = UDim2.new(0, 0, 0, 0)
Frame.Size = UDim2.new(0, 198, 0, 246)
Frame.Parent = ScreenGui
local Path2D = Instance.new("Path2D")
Path2D.Parent = Frame
Path2D:SetControlPoints({ Path2DControlPoint.new(UDim2.new(0, 2, 0.25, -8), UDim2.new(0, 1, -0.125, -5), UDim2.new(0, 4, -0.125, 3)), Path2DControlPoint.new(UDim2.new(0.5, -3, 0, 9), UDim2.new(-0.125, -2, 0, -8), UDim2.new(0, 0, -0.125, -6)), Path2DControlPoint.new(UDim2.new(0.25, 3, 0.5, 0), UDim2.new(0, 5, 0, -8), UDim2.new(0.0625, 0, -0.0625, 3)), Path2DControlPoint.new(UDim2.new(0.1875, 7, 0, -10), UDim2.new(0, -4, -0.0625, 7), UDim2.new(0, -3, 0, -6)) })
Path2D:GetLength()
Path2D:GetPositionOnCurve(0.40000000596046448)
Path2D:GetPositionOnCurve(0.53846156597137451)
Path2D:GetPositionOnCurve(0.8571428656578064)
Path2D:GetTangentOnCurve(0.60000002384185791)
Path2D:GetTangentOnCurve(0.75)
Path2D:GetPositionOnCurveArcLength(0.625)
Path2D:GetPositionOnCurveArcLength(0.77777779102325439)
Path2D:GetPositionOnCurveArcLength(0.83333331346511841)
Path2D:GetTangentOnCurveArcLength(0.25)
Path2D:GetTangentOnCurveArcLength(0.15384615957736969)
ScreenGui:Destroy()
local ScreenGui2 = Instance.new("ScreenGui")
local Frame2 = Instance.new("Frame")
Frame2.Position = UDim2.new(0, 510, 0, 509)
Frame2.Size = UDim2.new(0, 699, 0, 1147)
Frame2.Parent = ScreenGui2
local TextLabel = Instance.new("TextLabel")
TextLabel.Position = UDim2.new(0.625, -105, -0.9375, -101)
TextLabel.Size = UDim2.new(0.5, 139, 0.8125, 92)
TextLabel.LayoutOrder = 2
TextLabel.Rotation = 525
TextLabel.Parent = Frame2
local UIScale = Instance.new("UIScale")
UIScale.Scale = 1.4375
UIScale.Parent = TextLabel
local Frame3 = Instance.new("Frame")
Frame3.Position = UDim2.new(2, 56, -1.84375, 111)
Frame3.Size = UDim2.new(0, 54, 0.90625, 93)
Frame3.AnchorPoint = Vector2.new(0.8125, 0.0625)
Frame3.LayoutOrder = 3
Frame3.Rotation = 403
Frame3.Parent = Frame2
local UIScale2 = Instance.new("UIScale")
UIScale2.Scale = 1.625
UIScale2.Parent = Frame3
local UIPadding = Instance.new("UIPadding")
UIPadding.PaddingTop = UDim.new(1, 7)
UIPadding.PaddingBottom = UDim.new(0.75, 15)
UIPadding.PaddingLeft = UDim.new(1, 3)
UIPadding.PaddingRight = UDim.new(0.5, 19)
UIPadding.Parent = Frame3
local TextLabel2 = Instance.new("TextLabel")
TextLabel2.Position = UDim2.new(0.8125, -84, 1, -134)
TextLabel2.Size = UDim2.new(0.6875, 81, 1, 121)
TextLabel2.LayoutOrder = 4
TextLabel2.Parent = Frame3
local UIPadding2 = Instance.new("UIPadding")
UIPadding2.PaddingTop = UDim.new(0.703125, 6)
UIPadding2.PaddingBottom = UDim.new(0.875, 2)
UIPadding2.PaddingLeft = UDim.new(0.0625, 2)
UIPadding2.PaddingRight = UDim.new(0.21875, 12)
UIPadding2.Parent = TextLabel2
local UIScale3 = Instance.new("UIScale")
UIScale3.Scale = 0.5
UIScale3.Parent = TextLabel2
local UISizeConstraint = Instance.new("UISizeConstraint")
UISizeConstraint.MinSize = Vector2.new(29, 19)
UISizeConstraint.MaxSize = Vector2.new(2621, 2099)
UISizeConstraint.Parent = TextLabel2
local TextLabel3 = Instance.new("TextLabel")
TextLabel3.Position = UDim2.new(1, -5, 0, 15)
TextLabel3.Size = UDim2.new(0.4375, 114, 1, 71)
TextLabel3.LayoutOrder = 4
TextLabel3.Rotation = 582
TextLabel3.Parent = TextLabel2
local UIPadding3 = Instance.new("UIPadding")
UIPadding3.PaddingTop = UDim.new(1, 1)
UIPadding3.PaddingBottom = UDim.new(0.84375, 7)
UIPadding3.PaddingLeft = UDim.new(1, 10)
UIPadding3.PaddingRight = UDim.new(0.9375, 11)
UIPadding3.Parent = TextLabel3
local Frame4 = Instance.new("Frame")
Frame4.Position = UDim2.new(0, -112, -1.734375, -105)
Frame4.Size = UDim2.new(0.5, 53, 0.75, 46)
Frame4.LayoutOrder = 7
Frame4.Parent = TextLabel2
local Frame5 = Instance.new("Frame")
Frame5.Position = UDim2.new(-1.59375, 30, -0.5, 119)
Frame5.Size = UDim2.new(0.953125, 61, 0.5, 34)
Frame5.LayoutOrder = 2
Frame5.Rotation = -716
Frame5.Parent = TextLabel3
local UIPadding4 = Instance.new("UIPadding")
UIPadding4.PaddingTop = UDim.new(0.625, 7)
UIPadding4.PaddingBottom = UDim.new(0.25, 12)
UIPadding4.PaddingLeft = UDim.new(0.75, 2)
UIPadding4.PaddingRight = UDim.new(0, 11)
UIPadding4.Parent = Frame5
local UISizeConstraint2 = Instance.new("UISizeConstraint")
UISizeConstraint2.MinSize = Vector2.new(11, 44)
UISizeConstraint2.MaxSize = Vector2.new(3457, 3222)
UISizeConstraint2.Parent = Frame5
