within PyBogExamples;
block SupplyAirReset
  "Reset the supply air temperature setpoint from outdoor air temperature"
  parameter Real TOaLow=0
    "Outdoor temperature at the warm supply setpoint (degF)";
  parameter Real TSupWarm=65
    "Supply setpoint at TOaLow (degF)";
  parameter Real TOaHigh=60
    "Outdoor temperature at the cool supply setpoint (degF)";
  parameter Real TSupCool=55
    "Supply setpoint at TOaHigh (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOa
    "Outdoor air temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupSp
    "Supply air temperature setpoint (degF)";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant x1(final k=TOaLow);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant f1(final k=TSupWarm);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant x2(final k=TOaHigh);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant f2(final k=TSupCool);
  Buildings.Controls.OBC.CDL.Reals.Line line
    "Linear reset, clamped outside the outdoor range";
equation
  connect(x1.y, line.x1);
  connect(f1.y, line.f1);
  connect(x2.y, line.x2);
  connect(f2.y, line.f2);
  connect(TOa, line.u);
  connect(line.y, TSupSp);
end SupplyAirReset;
