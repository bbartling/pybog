within PyBogExamples;
model ZoneCoolingThermostatCheck
  "Drive ZoneCoolingThermostat through start, deadband, and stop"
  ZoneCoolingThermostat seq;
  Buildings.Controls.OBC.CDL.Reals.Sources.TimeTable TZon(
    table=[0,75; 1,79; 2,77; 3,75; 4,75],
    smoothness=Buildings.Controls.OBC.CDL.Types.Smoothness.ConstantSegments,
    extrapolation=Buildings.Controls.OBC.CDL.Types.Extrapolation.HoldLastPoint)
    "Space temperature (degF)";
equation
  connect(TZon.y[1], seq.TZon);
end ZoneCoolingThermostatCheck;
