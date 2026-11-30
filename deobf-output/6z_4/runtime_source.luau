task.spawn(function(...)
end)
task.spawn(function(...)
end)
task.delay(969, function(...)
end)
local ScreenGui = Instance.new("ScreenGui")
local Frame = Instance.new("Frame")
Frame.Position = UDim2.new(0, 0, 0, 0)
Frame.Size = UDim2.new(0, 100, 0, 267)
Frame.Parent = ScreenGui
local Path2D = Instance.new("Path2D")
Path2D.Parent = Frame
Path2D:SetControlPoints({ Path2DControlPoint.new(UDim2.new(0.5, -9, 0.25, -10), UDim2.new(0, -3, 0, 7), UDim2.new(0, 0, 0, 0)), Path2DControlPoint.new(UDim2.new(0.25, -4, 0.375, -6), UDim2.new(0, -5, 0, 5), UDim2.new(-0.125, -7, -0.125, 4)), Path2DControlPoint.new(UDim2.new(0.5, -1, 0.375, -1), UDim2.new(0, -4, 0, -2), UDim2.new(0, 4, -0.125, -5)), Path2DControlPoint.new(UDim2.new(0.25, -8, 0, -4), UDim2.new(0, 0, 0, -1), UDim2.new(0, 0, 0, 0)), Path2DControlPoint.new(UDim2.new(0.5, -4, 0, -6), UDim2.new(0, 0, 0.0625, -1), UDim2.new(0, 0, 0, 0)) })
Path2D:GetLength()
Path2D:GetPositionOnCurve(0.60000002384185791)
Path2D:GetPositionOnCurve(0.13333334028720856)
Path2D:GetPositionOnCurve(0.875)
Path2D:GetTangentOnCurve(0.72727274894714355)
Path2D:GetTangentOnCurve(0.26666668057441711)
Path2D:GetPositionOnCurveArcLength(0.15384615957736969)
Path2D:GetPositionOnCurveArcLength(0.57142859697341919)
Path2D:GetPositionOnCurveArcLength(0.83333331346511841)
Path2D:GetTangentOnCurveArcLength(0.066666670143604279)
Path2D:GetTangentOnCurveArcLength(0.73333334922790527)
Path2D:GetTangentOnCurveArcLength(0.38461539149284363)
ScreenGui:Destroy()
local ScreenGui2 = Instance.new("ScreenGui")
local Frame2 = Instance.new("Frame")
Frame2.Position = UDim2.new(0, 148, 0, -295)
Frame2.Size = UDim2.new(0, 828, 0, 690)
Frame2.Parent = ScreenGui2
local Frame3 = Instance.new("Frame")
Frame3.Position = UDim2.new(1.5, 52, 1.875, -84)
Frame3.Size = UDim2.new(0, 79, 0.125, 53)
Frame3.AnchorPoint = Vector2.new(0.875, 1)
Frame3.LayoutOrder = 9
Frame3.Rotation = -236
Frame3.Parent = Frame2
local UIScale = Instance.new("UIScale")
UIScale.Scale = 1.5625
UIScale.Parent = Frame3
local UIPadding = Instance.new("UIPadding")
UIPadding.PaddingTop = UDim.new(1, 12)
UIPadding.PaddingBottom = UDim.new(0, 3)
UIPadding.PaddingLeft = UDim.new(1, 16)
UIPadding.PaddingRight = UDim.new(0.875, 4)
UIPadding.Parent = Frame3
local TextButton = Instance.new("TextButton")
TextButton.Position = UDim2.new(1.25, 52, 1.4375, -75)
TextButton.Size = UDim2.new(0.5, 77, 0, 148)
TextButton.LayoutOrder = 3
TextButton.Rotation = 712
TextButton.Parent = Frame3
local UISizeConstraint = Instance.new("UISizeConstraint")
UISizeConstraint.MinSize = Vector2.new(13, 29)
UISizeConstraint.MaxSize = Vector2.new(249, 714)
UISizeConstraint.Parent = TextButton
local UIScale2 = Instance.new("UIScale")
UIScale2.Scale = 0.5625
UIScale2.Parent = TextButton
local UIPadding2 = Instance.new("UIPadding")
UIPadding2.PaddingTop = UDim.new(0.875, 9)
UIPadding2.PaddingBottom = UDim.new(0, 9)
UIPadding2.PaddingLeft = UDim.new(1, 12)
UIPadding2.PaddingRight = UDim.new(0.25, 14)
UIPadding2.Parent = TextButton
local TextLabel = Instance.new("TextLabel")
TextLabel.Position = UDim2.new(0.875, -138, 0, 101)
TextLabel.Size = UDim2.new(0.125, 144, 1, 131)
TextLabel.AnchorPoint = Vector2.new(0.15625, 0.625)
TextLabel.LayoutOrder = 9
TextLabel.Rotation = -463
TextLabel.Parent = TextButton
local UIPadding3 = Instance.new("UIPadding")
UIPadding3.PaddingTop = UDim.new(0, 6)
UIPadding3.PaddingBottom = UDim.new(0.046875, 7)
UIPadding3.PaddingLeft = UDim.new(0.625, 19)
UIPadding3.PaddingRight = UDim.new(0.5, 2)
UIPadding3.Parent = TextLabel
local UISizeConstraint2 = Instance.new("UISizeConstraint")
UISizeConstraint2.MinSize = Vector2.new(39, 4)
UISizeConstraint2.MaxSize = Vector2.new(2235, 476)
UISizeConstraint2.Parent = TextLabel
local UIScale3 = Instance.new("UIScale")
UIScale3.Scale = 1.3125
UIScale3.Parent = TextLabel
local TextLabel2 = Instance.new("TextLabel")
TextLabel2.Position = UDim2.new(0.75, -123, -1, 43)
TextLabel2.Size = UDim2.new(0, 91, 0.53125, 100)
TextLabel2.AnchorPoint = Vector2.new(0, 0.5625)
TextLabel2.LayoutOrder = 6
TextLabel2.Parent = Frame2
local UISizeConstraint3 = Instance.new("UISizeConstraint")
UISizeConstraint3.MinSize = Vector2.new(8, 40)
UISizeConstraint3.MaxSize = Vector2.new(520, 5001)
UISizeConstraint3.Parent = TextLabel2
local UIPadding4 = Instance.new("UIPadding")
UIPadding4.PaddingTop = UDim.new(0.8125, 16)
UIPadding4.PaddingBottom = UDim.new(0, 15)
UIPadding4.PaddingRight = UDim.new(0.25, 14)
UIPadding4.Parent = TextLabel2
local UIScale4 = Instance.new("UIScale")
UIScale4.Scale = 1.75
UIScale4.Parent = TextLabel2
local TextButton2 = Instance.new("TextButton")
TextButton2.Position = UDim2.new(2, 16, 0.5, 12)
TextButton2.Size = UDim2.new(0.375, 76, 0, 83)
TextButton2.AnchorPoint = Vector2.new(0.75, 0.375)
TextButton2.LayoutOrder = 9
TextButton2.Rotation = -318
TextButton2.Parent = TextLabel
local TextButton3 = Instance.new("TextButton")
TextButton3.Position = UDim2.new(1.09375, -43, -2, -22)
TextButton3.Size = UDim2.new(1, 13, 0.125, 17)
TextButton3.AnchorPoint = Vector2.new(0.125, 0.25)
TextButton3.LayoutOrder = 1
TextButton3.Rotation = -517
TextButton3.Parent = TextLabel2
local UISizeConstraint4 = Instance.new("UISizeConstraint")
UISizeConstraint4.MinSize = Vector2.new(19, 45)
UISizeConstraint4.MaxSize = Vector2.new(2215, 4378)
UISizeConstraint4.Parent = TextButton3
local UIScale5 = Instance.new("UIScale")
UIScale5.Scale = 2
UIScale5.Parent = TextButton3
local UIPadding5 = Instance.new("UIPadding")
UIPadding5.PaddingTop = UDim.new(0.78125, 18)
UIPadding5.PaddingBottom = UDim.new(1, 16)
UIPadding5.PaddingLeft = UDim.new(1, 17)
UIPadding5.PaddingRight = UDim.new(0.75, 8)
UIPadding5.Parent = TextButton3
local TextButton4 = Instance.new("TextButton")
TextButton4.Position = UDim2.new(0, 2, -1.75, 105)
TextButton4.Size = UDim2.new(0.25, 119, 0.40625, 14)
TextButton4.LayoutOrder = 7
TextButton4.Rotation = -141
TextButton4.Parent = TextLabel2
local UISizeConstraint5 = Instance.new("UISizeConstraint")
UISizeConstraint5.MinSize = Vector2.new(7, 8)
UISizeConstraint5.MaxSize = Vector2.new(2239, 2307)
UISizeConstraint5.Parent = TextButton4
local UIScale6 = Instance.new("UIScale")
UIScale6.Parent = TextButton4
local TextButton5 = Instance.new("TextButton")
TextButton5.Position = UDim2.new(-0.09375, 43, -1, -14)
TextButton5.Size = UDim2.new(0.125, 45, 0.125, 33)
TextButton5.AnchorPoint = Vector2.new(0.375, 1)
TextButton5.LayoutOrder = 9
TextButton5.Rotation = -455
TextButton5.Parent = TextLabel
local UIScale7 = Instance.new("UIScale")
UIScale7.Scale = 2
UIScale7.Parent = TextButton5
local UISizeConstraint6 = Instance.new("UISizeConstraint")
UISizeConstraint6.MinSize = Vector2.new(42, 41)
UISizeConstraint6.MaxSize = Vector2.new(3438, 1745)
UISizeConstraint6.Parent = TextButton5
local UIPadding6 = Instance.new("UIPadding")
UIPadding6.PaddingTop = UDim.new(0.3125, 19)
UIPadding6.PaddingBottom = UDim.new(1, 2)
UIPadding6.PaddingLeft = UDim.new(0.75, 6)
UIPadding6.PaddingRight = UDim.new(0.34375, 11)
UIPadding6.Parent = TextButton5
