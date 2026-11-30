#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the Roblox API data strings consumed by envlog.luau.

envlog.luau parses __ROBLOX.enums and __ROBLOX.classes:
  enums  : "EnumName:Item=v,Item=v;EnumName:..."
  classes: "Class<super|method,method|event,event|prop,prop;Class<..."

This generator emits the common services/classes and enums that obfuscated
Roblox scripts (Luraph-protected) actually touch, so GetService passes its
validation and the fake environment proxies have the right members.

Output: a Lua module returning { enums = "...", classes = "..." } printed to
stdout (redirect to runtime/roblox_api_data.luau).
"""

ENUMS = {
    "HumanoidStateType": "Climbing,Dead,FallingDown,Flying,Freefall,GettingUp,Jumping,Landed,Running,RunningNoPhysics,Seated,StrafingNoPhysics,Swimming,Physics,None",
    "HumanoidRigType": "R6,R15",
    "HumanoidMoveState": "None,PathfindingJump,PathfindingNoJump,ClickToMove,Controlled",
    "Common": "Blink,Chat,EyesMove,FacialIdle,Idle,Laugh,Point,Roar,Sad,Spawn,Scream,Sneeze,Sneeze2,Die,Heal,JoshNoise,Salute,Shout,Stare,Wave,Jump",
    "KeyCode": "A,B,C,D,E,F,G,H,I,J,K,L,M,N,O,P,Q,R,S,T,U,V,W,X,Y,Z,Zero,One,Two,Three,Four,Five,Six,Seven,Eight,Nine,Space,Return,Escape,Tab,LeftControl,LeftShift,RightShift,Up,Down,Left,Right,F1,F2,F3,F4,F5,Backspace,Enter,Insert,Home,End,PageUp,PageDown,Delete,CapsLock,MouseLeft,MouseRight,MouseMiddle,ButtonX,ButtonY,ButtonA,ButtonB,ButtonL1,ButtonR1,ButtonSelect,ButtonStart,Thumbstick1,Thumbstick2,Unknown",
    "UserInputType": "Keyboard,MouseButton1,MouseButton2,MouseButton3,MouseMovement,MouseWheel,Touch,Gamepad1,Gamepad2,Gamepad3,Gamepad4,TenFootInterface",
    "Notification": "Default,Skill,FreeItem,Item,Breakage,InsecureConnection,SkippedTeleport",
    "CoreGuiType": "PlayerList,Health,Backpack,EmotesMenu,Chat,All",
    "Alignment": "Left,Center,Right",
    "FillDirection": "Horizontal,Vertical",
    "FontSize": "Size8,Size9,Size10,Size11,Size12,Size14,Size18,Size24,Size36,Size48,Size64,Size96",
    "Font": "Legacy,Arial,ArialBold,SourceSans,SourceSansBold,SourceSansSemibold,SourceSansLight,SourceSansItalic,Bodoni,Garamond,Cartoon,Code,Highway,SciFi,Arcade,Fantasy,Antique,NotoSans,Gotham,GothamMedium,GothamBold,GothamBlack,AmaticSC,Bangers,Creepster,DenkOne,Fondamento,FredokaOne,GrenzeGotisch,IndieFlower,JosefinSans,Jura,Kalam,LuckiestGuy,Merriweather,Michroma,Nunito,Oswald,PatrickHand,PermanentMarker,Roboto,RobotoCondensed,RobotoMono,Rubik,Sarpanch,SpecialElite,TitilliumWeb,Ubuntu",
    "TextXAlignment": "Left,Center,Right",
    "TextYAlignment": "Top,Center,Bottom",
    "EasingStyle": "Linear,Sine,Back,Quad,Quart,Quint,Bounce,Elastic,Exponential,Circular,Cubic",
    "EasingDirection": "In,Out,InOut",
    "ActuatorType": "None,Motor,Servo",
    "Material": "Plastic,Wood,Slate,Concrete,CorrodedMetal,DiamondPlate,Foil,Grass,Ice,Marble,Granite,Brick,Pebble,Sand,Fabric,SmoothPlastic,Metal,WoodPlanks,Cobblestone,Air,Water,Rock,Glacier,Snow,Sandstone,Neon,ForceField",
    "AnimationPriority": "Idle,Movement,Action,Core",
    "OriginType": "Center,Bottom",
    "Axis": "X,Y,Z",
    "RigType": "R6,R15",
}

# per class: (super, methods, events, properties)
# properties may carry a value type: Name:Type (envlog uses it to build the
# right default value: float -> number, Vector3/CFrame/Color3 -> datatype
# model, bool -> boolean, string -> string)
CLASSES = {
    "Instance": ("", "GetChildren,GetDescendants,FindFirstChild,FindFirstChildOfClass,FindFirstChildWhichIsA,WaitForChild,IsA,GetFullName,Destroy,Clone,ClearAllChildren,GetPropertyChangedSignal,GetAttribute,SetAttribute,AddChild", "AncestryChanged,ChildAdded,ChildRemoved,Destroying,Changed", "Name:string,Parent:Instance,ClassName:string,Archivable:bool,DataCost:float"),
    "DataModel": ("Instance", "GetService,FindService,IsLoaded,Load,FindFirstChildOfClass,GetObjects,HttpGet,HttpPost", "Loaded", "Workspace:Workspace,Players:Players,Lighting:Lighting,HttpService:HttpService,TweenService:TweenService,RunService:RunService,UserInputService:UserInputService,StarterGui:StarterGui,CoreGui:CoreGui,ReplicatedStorage:ReplicatedStorage,ServerStorage:ServerStorage,StarterPlayer:StarterPlayer,PathfindingService:PathfindingService,Teams:Teams,Chat:Chat,SoundService:SoundService,TextService:TextService,GuiService:GuiService,CollectionService:CollectionService,TeleportService:TeleportService,MarketplaceService:MarketplaceService,BadgeService:BadgeService,DataStoreService:DataStoreService,MessagingService:MessagingService,LocalizationService:LocalizationService,GroupService:GroupService,InsertService:InsertService,ContentProvider:ContentProvider,LogService:LogService,ScriptContext:ScriptContext,PlaceId:int64,GameId:int64,JobId:string,CreatorId:int64,CreatorType:string,MessageId:string"),
    "Workspace": ("Model", "GetRealPhysicsFloats,BreakJoints,MakeJoints", "CurrentCamera,FilteringEnabled,StreamingEnabled,Terrain,DistributedGameTime", "Gravity:float,CurrentCamera:Camera,FilteringEnabled:bool,StreamingEnabled:bool,DistributedGameTime:float,Parent:Instance"),
    "Players": ("Instance", "GetPlayers,GetPlayerFromCharacter,GetUserIdFromNameAsync,GetNameFromUserIdAsync,CreateLocalPlayer", "PlayerAdded,PlayerRemoving", "LocalPlayer:Player,MaxPlayers:int,RespawnTime:float,BubbleChat:bool,CharacterAutoLoads:bool"),
    "Player": ("Instance", "Kick,LoadCharacter,GetJoinData,GetFriendsOnline,GetMouse", "CharacterAdded,CharacterRemoving,Chatted,MouseEnter,MouseLeave,Idle", "Character:Model,UserId:int64,DisplayName:string,Team:Team,TeamColor:BrickColor,Neutral:bool"),
    "Humanoid": ("Instance", "MoveTo,Move,Jump,GetState,ChangeState,SetStateEnabled,TakeDamage,PlayEmote,GetStateEnabled,AddAccessory", "Died,StateChanged,Running,Jumping,Seated,FreedFromMemory,MoveFinished,AnimationPlayed,Touched", "Health:float,MaxHealth:float,WalkSpeed:float,JumpPower:float,HipHeight:float,AutoRotate:bool,PlatformStand:bool,DisplayName:string,HealthDisplayDistance:float,MoveDirection:Vector3,SeatPart:Instance,Jump:bool"),
    "RunService": ("Instance", "IsStudio,IsServer,IsClient,IsRunMode,IsEdit,IsRemote,BindToRenderStep,UnbindFromRenderStep", "Heartbeat,Stepped,RenderStepped,PreRender,PostSimulation,PreSimulation", ""),
    "TweenService": ("Instance", "Create,GetValue", "", ""),
    "HttpService": ("Instance", "JSONEncode,JSONDecode,GetAsync,PostAsync,RequestAsync,GetSecret,GenerateGUID,UrlEncode", "", "HttpEnabled:bool,AutoRetry:bool,MaxRetries:int"),
    "UserInputService": ("Instance", "IsKeyDown,IsKeyPressed,IsGamepadButtonDown,GetGamepadState,GetMouseLocation,GetMouseButtonsPressed", "InputBegan,InputEnded,InputChanged,JumpRequest,TextBoxFocused", "TouchEnabled:bool,KeyboardEnabled:bool,MouseEnabled:bool,MouseBehavior:string,GamepadEnabled:bool,ModalEnabled:bool,VREnabled:bool"),
    "StarterGui": ("Instance", "SetCore,SetCoreGuiEnabled,GetCore,GetCoreGuiEnabled,ResetPlayerGuiOnSpawn,AddCoreScript", "", "ScreenInsets:string,ProcessNotifications:bool"),
    "CoreGui": ("Instance", "GetChildren,FindFirstChild,SetCore,SetCoreGuiEnabled", "", ""),
    "ReplicatedStorage": ("Instance", "GetChildren,FindFirstChild,WaitForChild", "", ""),
    "ServerStorage": ("Instance", "GetChildren,FindFirstChild,WaitForChild", "", ""),
    "StarterPlayer": ("Instance", "", "", "CharacterWalkSpeed:float,EnableMouseLockOption:bool,CameraMaxZoomDistance:float,CameraMinZoomDistance:float"),
    "Lighting": ("Instance", "GetMinutesAfterMidnight,SetMinutesAfterMidnight", "LightingChanged", "Brightness:float,Ambient:Color3,ColorShift_Top:Color3,OutdoorAmbient:Color3,ClockTime:float,GeographicLatitude:float,GlobalShadows:bool,TimeOfDay:string,FogEnd:float,FogStart:float,FogColor:Color3,ExposureCompensation:float"),
    "Tween": ("Instance", "Play,Cancel", "Completed", "Instance:Instance,TweenInfo:TweenInfo"),
    "TweenInfo": ("", "", "", "Time:float,EasingStyle:string,EasingDirection:string,RepeatCount:int,Reverses:bool,DelayTime:float"),
    "ScreenGui": ("Instance", "", "", "Name:string,Enabled:bool,ResetOnSpawn:bool,IgnoreGuiInset:bool,DisplayOrder:int,ZIndexBehavior:string,Parent:Instance"),
    "Frame": ("Instance", "", "", "Size:UDim2,Position:UDim2,BackgroundColor3:Color3,BackgroundTransparency:float,BorderSizePixel:int,BorderColor3:Color3,Visible:bool,Parent:Instance,AnchorPoint:Vector2,Rotation:float,ZIndex:int,AutomaticSize:string,ClipsDescendants:bool"),
    "TextLabel": ("Instance", "", "", "Text:string,Size:UDim2,Position:UDim2,TextColor3:Color3,TextSize:float,Font:Font,BackgroundTransparency:float,BackgroundColor3:Color3,Visible:bool,Parent:Instance,TextWrapped:bool,TextScaled:bool,RichText:bool,TextXAlignment:string,TextYAlignment:string,LineHeight:float,ZIndex:int,Rotation:float,AnchorPoint:Vector2,MaxVisibleGraphemes:int"),
    "TextButton": ("Instance", "", "Activated,MouseButton1Click,MouseButton1Down,MouseButton1Up,MouseEnter,MouseLeave", "Text:string,Size:UDim2,Position:UDim2,TextColor3:Color3,TextSize:float,Font:Font,BackgroundColor3:Color3,BackgroundTransparency:float,Visible:bool,Parent:Instance,AutoButtonColor:bool,TextWrapped:bool,TextScaled:bool,Modal:bool,Selected:bool,ZIndex:int"),
    "TextBox": ("Instance", "", "Focused,FocusLost,ReturnPressedFromEnter", "Text:string,PlaceholderText:string,PlaceholderColor3:Color3,ClearTextOnFocus:bool,MultiLine:bool,TextEditable:bool,Size:UDim2,Position:UDim2,TextColor3:Color3,Font:Font,BackgroundColor3:Color3,BackgroundTransparency:float,Visible:bool,Parent:Instance,TextWrapped:bool,TextScaled:bool"),
    "ImageLabel": ("Instance", "", "", "Image:string,ImageColor3:Color3,ImageTransparency:float,Size:UDim2,Position:UDim2,BackgroundTransparency:float,Visible:bool,Parent:Instance,ScaleType:string,ZIndex:int,Rotation:float,ResampleMode:string"),
    "ImageButton": ("Instance", "", "Activated,MouseButton1Click,MouseEnter,MouseLeave", "Image:string,Size:UDim2,Position:UDim2,BackgroundTransparency:float,Visible:bool,Parent:Instance,AutoButtonColor:bool,ZIndex:int"),
    "UIGradient": ("Instance", "", "", "Color:ColorSequence,Rotation:float,Offset:Vector2,Transparency:NumberSequence,Enabled:bool,Parent:Instance"),
    "UIListLayout": ("Instance", "", "", "FillDirection:string,Padding:UDim,SortOrder:string,HorizontalAlignment:string,VerticalAlignment:string,Parent:Instance"),
    "UICorner": ("Instance", "", "", "CornerRadius:UDim,Parent:Instance"),
    "UIStroke": ("Instance", "", "", "Color:Color3,Thickness:float,Transparency:float,ApplyStrokeMode:string,Enabled:bool,Parent:Instance,LineJoinMode:string"),
    "BillboardGui": ("Instance", "", "", "Size:UDim2,StudsOffset:Vector3,ExtentsOffset:Vector3,AlwaysOnTop:bool,Enabled:bool,Adornee:Instance,MaxDistance:float,LightInfluence:float,Parent:Instance"),
    "SurfaceGui": ("Instance", "", "", "CanvasSize:Vector2,Face:string,AlwaysOnTop:bool,Enabled:bool,LightInfluence:float,Parent:Instance"),
    "Part": ("Instance", "CanSetNetworkOwnership,GetMass,ApplyImpulse,ApplyAngularImpulse", "Touched,TouchEnded", "Size:Vector3,Position:Vector3,CFrame:CFrame,Color:Color3,BrickColor:BrickColor,Material:string,Transparency:float,Anchored:bool,CanCollide:bool,Locked:bool,Velocity:Vector3,AssemblyLinearVelocity:Vector3,Shape:string,Orientation:Vector3,Reflectance:float,Massless:bool,Parent:Instance"),
    "Model": ("Instance", "GetBoundingBox,GetExtentsSize,GetPrimaryPartCFrame,MoveTo,SetPrimaryPartCFrame,BreakJoints,MakeJoints", "", "PrimaryPart:Instance,WorldPivot:CFrame,Parent:Instance"),
    "MeshPart": ("Part", "", "", "MeshId:string,TextureID:string,DoubleSided:bool"),
    "SpecialMesh": ("Instance", "", "", "MeshType:string,Scale:Vector3,MeshId:string,TextureId:string,VertexColor:Vector3,Parent:Instance"),
    "Sound": ("Instance", "Play,Pause,Resume,Stop,PlayOnRemove", "Ended,Loaded,DidLoop,Paused,Played,Stopped", "SoundId:string,Volume:float,Pitched:bool,PlaybackSpeed:float,Looped:bool,Playing:bool,TimePosition:float,IsLoaded:bool,IsPlaying:bool,IsPaused:bool,RollOffMode:string,Parent:Instance,SoundGroup:Instance"),
    "SoundGroup": ("Instance", "", "", "Volume:float,Name:string,Parent:Instance"),
    "RemoteEvent": ("Instance", "FireServer,FireClient,FireAllClients", "OnClientEvent,OnServerEvent", "Parent:Instance"),
    "RemoteFunction": ("Instance", "InvokeServer,InvokeClient,InvokeAllClients", "OnClientInvoke,OnServerInvoke", "Parent:Instance"),
    "Script": ("Instance", "", "", "Source:string,Enabled:bool,Disabled:bool,Parent:Instance,RunContext:string"),
    "LocalScript": ("Instance", "", "", "Source:string,Enabled:bool,Disabled:bool,Parent:Instance"),
    "ModuleScript": ("Instance", "", "", "Source:string,Parent:Instance,Name:string"),
    "Accessory": ("Instance", "", "", "AccessoryType:string,AttachmentPoint:string,Parent:Instance"),
    "Backpack": ("Instance", "", "", "Parent:Instance"),
    "Tool": ("Instance", "Activate,Deactivate,Equip,Unequip", "Activated,Deactivated,Equipped,Unequipped", "Enabled:bool,Grip:CFrame,GripForward:Vector3,GripPos:Vector3,GripRight:Vector3,GripUp:Vector3,RequiresHandle:bool,CanBeDropped:bool,Parent:Instance,ToolTip:string"),
    "PathfindingService": ("Instance", "CreatePath,FindPathAsync", "", ""),
    "SoundService": ("Instance", "PlayLocalSound,SetListener", "", "AmbientReverb:string,DistanceFactor:float,DopplerScale:float,RolloffScale:float"),
    "TextService": ("Instance", "GetTextSize,FilterStringAsync", "", ""),
    "GuiService": ("Instance", "GetGuiInset,GetScreenResolution,IsTenFootInterface,SetEmotesEnabled", "MenuOpened,ErrorMessageChanged", "SelectedObject:Instance"),
    "CollectionService": ("Instance", "AddTag,RemoveTag,GetTags,HasTag,GetTagged,GetInstanceAddedSignal,GetInstanceRemovedSignal", "TagAdded,TagRemoved", ""),
    "TeleportService": ("Instance", "Teleport,TeleportAsync,GetLocalPlayerTeleportData,SetTeleportGui", "LocalPlayerArrivedFromTeleport,TeleportInitFailed", ""),
    "MarketplaceService": ("Instance", "PromptPurchase,PromptProductPurchase,GetProductInfo,UserOwnsGamePassAsync,PromptGamePassPurchase", "PromptPurchaseFinished,PromptGamePassPurchaseFinished,ProcessReceipt", ""),
    "BadgeService": ("Instance", "AwardBadge,UserHasBadgeAsync,GetBadgeInfoAsync", "BadgeAwarded", ""),
    "DataStoreService": ("Instance", "GetDataStore,GetGlobalDataStore,GetOrderedDataStore", "", ""),
    "MessagingService": ("Instance", "PublishAsync,SubscribeAsync", "", ""),
    "LocalizationService": ("Instance", "GetTranslatorForPlayer,GetTranslatorForPlayerAsync", "", "RobloxLocaleId:string,SystemLocaleId:string"),
    "GroupService": ("Instance", "GetGroupInfoAsync,GetGroupsAsync,GetAlliesAsync,GetEnemiesAsync", "", ""),
    "InsertService": ("Instance", "LoadAsset,LoadLocalAsset,Insert", "", ""),
    "ContentProvider": ("Instance", "Preload,PreloadAsync,GetAssetFetchStatus", "PreloadingFinished", "RequestQueueSize:int"),
    "LogService": ("Instance", "GetLogHistory", "MessageOut", ""),
    "ScriptContext": ("Instance", "SetTimeout,GetTimeout", "Error", ""),
    "Path": ("Instance", "ComputeAsync,GetWaypoints", "PathCompleted,PathFailed,Blocked,Unblocked", "WaypointSpacing:float,AgentRadius:float,AgentHeight:float,AgentCanJump:bool,AgentCanClimb:bool,Parent:Instance"),
    "Teams": ("Instance", "GetTeams", "", "Parent:Instance"),
    "Team": ("Instance", "GetPlayers,GetPlayersOnTeam", "PlayerAdded,PlayerRemoved", "TeamColor:BrickColor,AutoAssignable:bool,Name:string,Parent:Instance"),
    "ProximityPrompt": ("Instance", "", "Triggered,TriggerEnded,PromptButtonHoldBegan,PromptButtonHoldEnded", "ActionText:string,ObjectText:string,HoldDuration:float,MaxActivationDistance:float,RequiresLineOfSight:bool,Enabled:bool,Style:string,Parent:Instance"),
    "ClickDetector": ("Instance", "", "MouseClick,RightMouseClick,MouseHoverEnter,MouseHoverLeave", "MaxActivationDistance:float,CursorIcon:string,Parent:Instance"),
    "Camera": ("Instance", "GetPartsObscuringTarget,ScreenPointToRay,ViewportPointToRay,WorldToScreenPoint,WorldToViewportPoint,ScreenToViewportPoint,ViewportToScreenPoint", "", "CFrame:CFrame,FieldOfView:float,CameraType:string,CameraSubject:Instance,Focus:CFrame,MaxZoomDistance:float,MinZoomDistance:float,ViewportSize:Vector2,HeadLocked:bool"),
    "Attachment": ("Instance", "GetAxis,GetOrientation,GetPosition,SetAxis,SetOrientation,SetPosition,GetWorldPosition,GetWorldAxis,GetWorldOrientation", "", "Position:Vector3,Orientation:Vector3,Axis:Vector3,SecondaryAxis:Vector3,Visible:bool,WorldPosition:Vector3,WorldOrientation:Vector3,WorldAxis:Vector3,Parent:Instance"),
    "Path2DControlPoint": ("", "", "", "Position:Vector2"),
    "Random": ("", "NextInteger,NextNumber,NextUnitVector,Clone", "", ""),
    "Vector3": ("", "", "", "X:float,Y:float,Z:float,Magnitude:float,Unit:Vector3"),
    "Vector2": ("", "", "", "X:float,Y:float,Magnitude:float,Unit:Vector2"),
    "CFrame": ("", "GetComponents,ToWorldSpace,ToObjectSpace,PointToWorldSpace,PointToObjectSpace,VectorToWorldSpace,VectorToObjectSpace,Inverse,Lerp,ToEulerAnglesXYZ,ToAxisAngle,ToOrientation", "", "Position:Vector3,LookVector:Vector3,UpVector:Vector3,RightVector:Vector3,XVector:Vector3,YVector:Vector3,ZVector:Vector3,X:float,Y:float,Z:float,Rotation:CFrame"),
    "Color3": ("", "ToHSV,Lerp", "", "R:float,G:float,B:float"),
    "ColorSequence": ("", "", "", "Keypoints:table"),
    "NumberSequence": ("", "", "", "Keypoints:table"),
    "NumberRange": ("", "", "", "Min:float,Max:float"),
    "UDim2": ("", "", "", "X:UDim,Y:UDim,Width:UDim,Height:UDim,XOffset:float,YOffset:float"),
    "UDim": ("", "", "", "Scale:float,Offset:float"),
    "BrickColor": ("", "", "", "Name:string,Number:int,Color:Color3"),
    "Font": ("", "", "", "Name:string,Weight:string,Style:string,Family:string,Bold:bool"),
    "EnumItem": ("", "", "", "Name:string,Value:int,EnumType:string"),
}


def main():
    enums_s = ";".join(f"{n}:{items}" for n, items in ENUMS.items())
    classes_s = ";".join(
        f"{name}<{super}|{fns}|{evs}|{props}"
        for name, (super, fns, evs, props) in CLASSES.items()
    )

    def lua_str(s):
        for lvl in range(0, 6):
            eq = "=" * lvl
            if f"]{eq}]" not in s:
                return f"[{eq}[{s}]{eq}]"
        raise ValueError

    print("--!nocheck")
    print("-- generated by gen_roblox_data.py: Roblox API data for envlog.luau")
    print("-- (replaces the broken/truncated roblox_api.luau fragment)")
    print("return {")
    print(f"\tenums = {lua_str(enums_s)},")
    print(f"\tclasses = {lua_str(classes_s)},")
    print("}")


if __name__ == '__main__':
    main()
