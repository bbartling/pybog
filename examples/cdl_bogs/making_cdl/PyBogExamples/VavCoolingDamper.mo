within PyBogExamples;
block VavCoolingDamper
  "Cooling-only VAV damper command from zone temperature"
  parameter Real TSp=74
    "Cooling setpoint (degF)";
  parameter Real TFull=76
    "Zone temperature at full cooling damper command (degF)";
  parameter Real yMin=0.2
    "Minimum damper command";
  parameter Real yMax=1
    "Maximum damper command";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TZon
    "Space temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yDam
    "Damper command";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant x1(final k=TSp);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant f1(final k=yMin);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant x2(final k=TFull);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant f2(final k=yMax);
  Buildings.Controls.OBC.CDL.Reals.Line line
    "Linear damper command between the setpoint and full cooling";
  Buildings.Controls.OBC.CDL.Reals.Limiter lim(final uMin=yMin, final uMax=yMax)
    "Keep the damper command inside the configured limits";
equation
  connect(x1.y, line.x1);
  connect(f1.y, line.f1);
  connect(x2.y, line.x2);
  connect(f2.y, line.f2);
  connect(TZon, line.u);
  connect(line.y, lim.u);
  connect(lim.y, yDam);
end VavCoolingDamper;
