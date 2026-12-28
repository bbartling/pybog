within PyBogExamples;
model SupplyAirResetCheck
  "Drive SupplyAirReset below, inside, and above the outdoor range"
  SupplyAirReset seq;
  Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable TOa(
    table=[0,-10; 1,0; 2,30; 3,60; 4,80; 5,80],
    smoothness=Buildings.Controls.OBC.CDL.Types.Smoothness.ConstantSegments,
    extrapolation=Buildings.Controls.OBC.CDL.Types.Extrapolation.HoldLastPoint)
    "Outdoor air temperature (degF)";
equation
  connect(TOa.y[1], seq.TOa);
end SupplyAirResetCheck;
