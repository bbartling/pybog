within PyBogExamples;
model HeatCoolInterlockCheck
  "Drive HeatCoolInterlock through cooling, deadband, and heating"
  HeatCoolInterlock seq;
  Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable TZon(
    table=[0,72; 1,77; 2,75; 3,73; 4,67; 5,69; 6,71; 7,71],
    smoothness=Buildings.Controls.OBC.CDL.Types.Smoothness.ConstantSegments,
    extrapolation=Buildings.Controls.OBC.CDL.Types.Extrapolation.HoldLastPoint)
    "Space temperature (degF)";
equation
  connect(TZon.y[1], seq.TZon);
end HeatCoolInterlockCheck;
