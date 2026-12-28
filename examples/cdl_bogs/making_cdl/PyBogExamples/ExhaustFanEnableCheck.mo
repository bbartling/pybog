within PyBogExamples;
model ExhaustFanEnableCheck
  "Drive ExhaustFanEnable through start, deadband, stop, and unoccupied cases"
  ExhaustFanEnable seq;
  Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable TZon(
    table=[0,75; 1,79; 2,77; 3,75; 4,79; 6,79; 8,79],
    smoothness=Buildings.Controls.OBC.CDL.Types.Smoothness.ConstantSegments,
    extrapolation=Buildings.Controls.OBC.CDL.Types.Extrapolation.HoldLastPoint)
    "Space temperature (degF)";
  Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable uOcc(
    table=[0,1; 4,0; 5,1; 6,0; 8,0], period=8) "Occupancy";
equation
  connect(TZon.y[1], seq.TZon);
  connect(uOcc.y[1], seq.uOcc);
end ExhaustFanEnableCheck;
