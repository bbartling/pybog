within AIBench;
block SupplyAirTempReset
  "Reset the supply-air temperature setpoint from outdoor air and cooling demand"
  parameter Real TOutMin=289.15
    "Outdoor-air temperature at or below which TMax is 291.15 K";
  parameter Real TOutMax=294.15
    "Outdoor-air temperature at or above which TMax is 285.95 K";
  parameter Real TSupMax=291.15
    "Maximum supply-air temperature setpoint (K)";
  parameter Real TSupMin=285.95
    "Minimum supply-air temperature setpoint (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut(unit="K")
    "Outdoor air temperature";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uCooDem
    "Normalized zone cooling demand";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupSet(unit="K")
    "Supply air temperature setpoint";

  Buildings.Controls.OBC.CDL.Reals.Sources.Constant x1(final k=TOutMin);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant f1(final k=TSupMax);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant x2(final k=TOutMax);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant f2(final k=TSupMin);
  Buildings.Controls.OBC.CDL.Reals.Line linTMax
    "TMax from outdoor-air temperature, clamped outside the reset range";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant tMin(final k=TSupMin);
  Buildings.Controls.OBC.CDL.Reals.Subtract spa
    "TMax minus the minimum supply setpoint";
  Buildings.Controls.OBC.CDL.Reals.Multiply gai
    "Cooling demand times the available reset span";
  Buildings.Controls.OBC.CDL.Reals.Subtract sub
    "TMax minus demand-scaled span";
  Buildings.Controls.OBC.CDL.Reals.Limiter lim(
    final uMin=TSupMin,
    final uMax=TSupMax)
    "Clip the setpoint to 285.95 K through 291.15 K";
equation
  connect(x1.y, linTMax.x1);
  connect(f1.y, linTMax.f1);
  connect(x2.y, linTMax.x2);
  connect(f2.y, linTMax.f2);
  connect(TOut, linTMax.u);
  connect(linTMax.y, spa.u1);
  connect(tMin.y, spa.u2);
  connect(uCooDem, gai.u1);
  connect(spa.y, gai.u2);
  connect(linTMax.y, sub.u1);
  connect(gai.y, sub.u2);
  connect(sub.y, lim.u);
  connect(lim.y, TSupSet);
  annotation (Documentation(info="<html>
<p>
TMax is 291.15 K at or below 289.15 K outdoor air and falls linearly
to 285.95 K at or above 294.15 K. The supply setpoint is
TMax - uCooDem*(TMax - 285.95), clipped to 285.95 K through 291.15 K.
</p>
</html>"));
end SupplyAirTempReset;
