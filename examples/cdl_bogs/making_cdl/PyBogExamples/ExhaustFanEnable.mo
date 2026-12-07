within PyBogExamples;
block ExhaustFanEnable
  "Run the exhaust fan when the space is occupied and warm, with a deadband"
  parameter Real TStart=78
    "Start the fan above this space temperature (degF)";
  parameter Real TStop=76
    "Stop the fan below this space temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TZon
    "Space temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uOcc
    "True when the space is occupied";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yFan
    "Exhaust fan command";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uLow=TStop,
    final uHigh=TStart)
    "On above TStart, off below TStop";
  Buildings.Controls.OBC.CDL.Logical.And and2
    "Occupied and warm";
equation
  connect(TZon, hys.u);
  connect(hys.y, and2.u1);
  connect(uOcc, and2.u2);
  connect(and2.y, yFan);
end ExhaustFanEnable;