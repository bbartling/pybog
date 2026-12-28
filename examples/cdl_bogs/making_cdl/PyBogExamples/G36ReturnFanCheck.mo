within PyBogExamples;
model G36ReturnFanCheck
  "Drive the official single-zone VAV return-fan sequence"
  Buildings.Controls.OBC.ASHRAE.G36.AHUs.SingleZone.VAV.SetPoints.ReturnFan seq(
    final speDif=-0.1);
  Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable uSupFan_actual(
    table=[0,0.6; 1,0.6; 2,0.2; 3,0.2; 4,0.2],
    smoothness=Buildings.Controls.OBC.CDL.Types.Smoothness.ConstantSegments,
    extrapolation=Buildings.Controls.OBC.CDL.Types.Extrapolation.HoldLastPoint)
    "Actual supply fan speed";
  Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable u1SupFan(
    table=[0,0; 1,1; 3,0; 4,0],
    period=4)
    "Supply fan command";
equation
  connect(uSupFan_actual.y[1], seq.uSupFan_actual);
  connect(u1SupFan.y[1], seq.u1SupFan);
end G36ReturnFanCheck;
