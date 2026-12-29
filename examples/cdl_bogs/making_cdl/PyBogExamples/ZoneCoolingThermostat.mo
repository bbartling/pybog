within PyBogExamples;
block ZoneCoolingThermostat
  "Cooling command with a deadband"
  parameter Real TOn=78
    "Start cooling above this space temperature (degF)";
  parameter Real TOff=76
    "Stop cooling below this space temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TZon
    "Space temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yCool
    "Cooling command";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uLow=TOff,
    final uHigh=TOn)
    "On above TOn, off below TOff";
equation
  connect(TZon, hys.u);
  connect(hys.y, yCool);
end ZoneCoolingThermostat;
