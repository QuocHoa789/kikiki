task.spawn(function(...)
end)
task.spawn(function(...)
end)
task.delay(691, function(...)
end)
local ScreenGui = Instance.new("ScreenGui")
local Frame = Instance.new("Frame")
Frame.Position = UDim2.new(0, 0, 0, 0)
Frame.Size = UDim2.new(0, 257, 0, 213)
Frame.Parent = ScreenGui
local Path2D = Instance.new("Path2D")
Path2D.Parent = Frame
Path2D:SetControlPoints({ Path2DControlPoint.new(UDim2.new(0.5, 6, 0.25, 7), UDim2.new(0, 0, 0, 0), UDim2.new(0, 5, 0, -5)), Path2DControlPoint.new(UDim2.new(0, -7, 0.3125, 7), UDim2.new(0, 0, 0, 0), UDim2.new(0, 3, 0.0625, 3)), Path2DControlPoint.new(UDim2.new(0.5, -1, 0.3125, -7), UDim2.new(0, -1, 0.0625, 2), UDim2.new(0, 0, 0, 0)) })
Path2D:GetLength()
Path2D:GetPositionOnCurve(0.23076923191547394)
Path2D:GetPositionOnCurve(0.15384615957736969)
Path2D:GetTangentOnCurve(0.625)
Path2D:GetTangentOnCurve(0.92307692766189575)
Path2D:GetPositionOnCurveArcLength(0.3125)
Path2D:GetPositionOnCurveArcLength(0.1875)
Path2D:GetTangentOnCurveArcLength(0.60000002384185791)
Path2D:GetTangentOnCurveArcLength(0.8125)
Path2D:GetTangentOnCurveArcLength(0.91666668653488159)
ScreenGui:Destroy()
local ScreenGui2 = Instance.new("ScreenGui")
local Frame2 = Instance.new("Frame")
Frame2.Position = UDim2.new(0, 196, 0, -55)
Frame2.Size = UDim2.new(0, 637, 0, 1053)
Frame2.Parent = ScreenGui2
local TextLabel = Instance.new("TextLabel")
TextLabel.Position = UDim2.new(-0.5625, -17, 1.03125, 77)
TextLabel.Size = UDim2.new(0.3125, 104, 0.625, 68)
TextLabel.LayoutOrder = 1
TextLabel.Rotation = -393
TextLabel.Parent = Frame2
local TextButton = Instance.new("TextButton")
TextButton.Position = UDim2.new(1, 145, 0, -119)
TextButton.Size = UDim2.new(1, 13, 0, 43)
TextButton.AnchorPoint = Vector2.new(1, 0.34375)
TextButton.LayoutOrder = 1
TextButton.Rotation = -423
TextButton.Parent = Frame2
local Frame3 = Instance.new("Frame")
Frame3.Position = UDim2.new(-0.25, 125, -1.25, -73)
Frame3.Size = UDim2.new(0.3125, 120, 0.75, 3)
Frame3.AnchorPoint = Vector2.new(0.9375, 0.75)
Frame3.LayoutOrder = 4
Frame3.Rotation = 492
Frame3.Parent = TextLabel
local UIScale = Instance.new("UIScale")
UIScale.Scale = 2
UIScale.Parent = Frame3
local UISizeConstraint = Instance.new("UISizeConstraint")
UISizeConstraint.MinSize = Vector2.new(32, 36)
UISizeConstraint.MaxSize = Vector2.new(43, 423)
UISizeConstraint.Parent = Frame3
local UIPadding = Instance.new("UIPadding")
UIPadding.PaddingTop = UDim.new(1, 3)
UIPadding.PaddingBottom = UDim.new(0.375, 5)
UIPadding.PaddingLeft = UDim.new(0, 19)
UIPadding.PaddingRight = UDim.new(1, 1)
UIPadding.Parent = Frame3
local Frame4 = Instance.new("Frame")
Frame4.Position = UDim2.new(-0.46875, -86, 1.8125, -99)
Frame4.Size = UDim2.new(0, 36, 0.4375, 134)
Frame4.LayoutOrder = 7
Frame4.Rotation = -370
Frame4.Parent = Frame2
local UIPadding2 = Instance.new("UIPadding")
UIPadding2.PaddingTop = UDim.new(1, 10)
UIPadding2.PaddingBottom = UDim.new(0, 8)
UIPadding2.PaddingLeft = UDim.new(0, 10)
UIPadding2.PaddingRight = UDim.new(0, 10)
UIPadding2.Parent = Frame4
local UISizeConstraint2 = Instance.new("UISizeConstraint")
UISizeConstraint2.MinSize = Vector2.new(0, 46)
UISizeConstraint2.MaxSize = Vector2.new(1394, 4268)
UISizeConstraint2.Parent = Frame4
local TextButton2 = Instance.new("TextButton")
TextButton2.Position = UDim2.new(1.90625, -112, 0.25, 41)
TextButton2.Size = UDim2.new(0.34375, 107, 0.5, 83)
TextButton2.AnchorPoint = Vector2.new(1, 0)
TextButton2.LayoutOrder = 6
TextButton2.Parent = Frame4
local UISizeConstraint3 = Instance.new("UISizeConstraint")
UISizeConstraint3.MinSize = Vector2.new(23, 0)
UISizeConstraint3.MaxSize = Vector2.new(706, 4657)
UISizeConstraint3.Parent = TextButton2
local UIScale2 = Instance.new("UIScale")
UIScale2.Scale = 0.875
UIScale2.Parent = TextButton2
local UIPadding3 = Instance.new("UIPadding")
UIPadding3.PaddingTop = UDim.new(0, 5)
UIPadding3.PaddingBottom = UDim.new(0.5, 16)
UIPadding3.PaddingLeft = UDim.new(1, 3)
UIPadding3.PaddingRight = UDim.new(0, 8)
UIPadding3.Parent = TextButton2
