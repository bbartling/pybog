within AIBench;
block SupplyAirTempReset
  "Reset supply air temperature setpoint from outdoor temperature and zone cooling demand"
  parameter Real TOutLow(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=289.15
    "Outdoor air temperature at or below which maximum supply setpoint is TMaxHigh";
  parameter Real TOutHigh(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=294.15
    "Outdoor air temperature at or above which maximum supply setpoint is TMin";
  parameter Real TMaxHigh(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=291.15
    "Upper bound of supply air temperature setpoint";
  parameter Real TMin(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=285.95
    "Lower bound of supply air temperature setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Outdoor air temperature";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uCooDem(
    final unit="1")
    "Normalized zone cooling demand (0 to 1)";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupSet(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Supply air temperature setpoint";

  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTOutLow(
    final k=TOutLow)
    "Lower outdoor air temperature reset point";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTOutHigh(
    final k=TOutHigh)
    "Upper outdoor air temperature reset point";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTMaxHigh(
    final k=TMaxHigh)
    "Maximum supply temperature at low outdoor air temperature";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTMin(
    final k=TMin)
    "Minimum supply air temperature setpoint";
  Buildings.Controls.OBC.CDL.Reals.Line linTMax(
    final limitBelow=true,
    final limitAbove=true)
    "Linear reset of TMax from TOut";
  Buildings.Controls.OBC.CDL.Reals.Subtract subSpa
    "Available reset span (TMax - TMin)";
  Buildings.Controls.OBC.CDL.Reals.Multiply mulDem
    "Demand-scaled reset amount";
  Buildings.Controls.OBC.CDL.Reals.Subtract subSet
    "Unclipped supply air temperature setpoint";
  Buildings.Controls.OBC.CDL.Reals.Limiter limSet(
    final uMin=TMin,
    final uMax=TMaxHigh)
    "Clip supply air temperature setpoint to [TMin, TMaxHigh]";
equation
  connect(conTOutLow.y, linTMax.x1);
  connect(conTMaxHigh.y, linTMax.f1);
  connect(conTOutHigh.y, linTMax.x2);
  connect(conTMin.y, linTMax.f2);
  connect(TOut, linTMax.u);

  connect(linTMax.y, subSpa.u1);
  connect(conTMin.y, subSpa.u2);
  connect(uCooDem, mulDem.u1);
  connect(subSpa.y, mulDem.u2);
  connect(linTMax.y, subSet.u1);
  connect(mulDem.y, subSet.u2);
  connect(subSet.y, limSet.u);
  connect(limSet.y, TSupSet);
end SupplyAirTempReset;
