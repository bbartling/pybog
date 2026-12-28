within PyBogExamples;
model VavCoolingDamperCheck
  "Drive VavCoolingDamper below the setpoint, at mid cooling, and above full cooling"
  VavCoolingDamper seq;
  Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable TZon(
    table=[0,72; 1,74; 2,75; 3,76; 4,78; 5,78],
    smoothness=Buildings.Controls.OBC.CDL.Types.Smoothness.ConstantSegments,
    extrapolation=Buildings.Controls.OBC.CDL.Types.Extrapolation.HoldLastPoint)
    "Space temperature (degF)";
equation
  connect(TZon.y[1], seq.TZon);
end VavCoolingDamperCheck;
