within PyBogExamples;
block HeatCoolInterlock
  "Cooling and heating commands that cannot be on together"
  parameter Real TCoolOn=76
    "Start cooling above this space temperature (degF)";
  parameter Real TCoolOff=74
    "Stop cooling below this space temperature (degF)";
  parameter Real THeatOn=68
    "Start heating below this space temperature (degF)";
  parameter Real THeatOff=70
    "Stop heating above this space temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TZon
    "Space temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yCool
    "Cooling command";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yHeat
    "Heating command";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis cool(
    final uLow=TCoolOff,
    final uHigh=TCoolOn)
    "Cooling deadband";
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter negate(final k=-1)
    "Heating uses the cooling hysteresis on the negated temperature";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis heat(
    final uLow=-THeatOff,
    final uHigh=-THeatOn)
    "Heating deadband";
  Buildings.Controls.OBC.CDL.Logical.Not notCool
    "Heating is blocked while cooling is on";
  Buildings.Controls.OBC.CDL.Logical.And heatOnly
    "Heating command";
equation
  connect(TZon, cool.u);
  connect(cool.y, yCool);
  connect(TZon, negate.u);
  connect(negate.y, heat.u);
  connect(cool.y, notCool.u);
  connect(heat.y, heatOnly.u1);
  connect(notCool.y, heatOnly.u2);
  connect(heatOnly.y, yHeat);
end HeatCoolInterlock;
