within PyBogExamples;
model EconomizerEnableCheck
  "Drive EconomizerEnable through fan-off, enable, deadband, and disable"
  EconomizerEnable seq;
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant TRet(k=75)
    "Return air temperature (degF)";
  Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable TOa(
    table=[0,74; 1,72; 2,73.5; 3,74.5; 4,72; 5,72],
    smoothness=Buildings.Controls.OBC.CDL.Types.Smoothness.ConstantSegments,
    extrapolation=Buildings.Controls.OBC.CDL.Types.Extrapolation.HoldLastPoint)
    "Outdoor air temperature (degF)";
  Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable uFan(
    table=[0,0; 1,1; 4,0; 5,0],
    period=5)
    "Supply fan status";
equation
  connect(uFan.y[1], seq.uFan);
  connect(TOa.y[1], seq.TOa);
  connect(TRet.y, seq.TRet);
end EconomizerEnableCheck;
