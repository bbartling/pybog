within AIBench;
block SupplyAirTempReset
  "Supply air temperature setpoint from outdoor air temperature and cooling demand"
  parameter Real TSupMin(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=285.95
    "Minimum supply air temperature setpoint";
  parameter Real TSupMax(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=291.15
    "Maximum supply air temperature setpoint";
  parameter Real TOutMin(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=289.15
    "Outdoor air temperature at and below which the upper limit is TSupMax";
  parameter Real TOutMax(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=294.15
    "Outdoor air temperature at and above which the upper limit is TSupMin";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Outdoor air temperature"
    annotation (Placement(transformation(extent={{-180,20},{-140,60}})));
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uCooDem(
    final unit="1")
    "Normalized zone cooling demand, 0 to 1"
    annotation (Placement(transformation(extent={{-180,-80},{-140,-40}})));
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupSet(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Supply air temperature setpoint"
    annotation (Placement(transformation(extent={{140,-20},{180,20}})));

protected
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTOutMin(
    final k=TOutMin)
    "Lower outdoor air temperature of the reset"
    annotation (Placement(transformation(extent={{-120,90},{-100,110}})));
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTSupMax(
    final k=TSupMax)
    "Upper limit at the lower outdoor air temperature"
    annotation (Placement(transformation(extent={{-120,60},{-100,80}})));
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTOutMax(
    final k=TOutMax)
    "Upper outdoor air temperature of the reset"
    annotation (Placement(transformation(extent={{-120,0},{-100,20}})));
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTSupMin(
    final k=TSupMin)
    "Upper limit at the upper outdoor air temperature"
    annotation (Placement(transformation(extent={{-120,-30},{-100,-10}})));
  Buildings.Controls.OBC.CDL.Reals.Line lin(
    final limitBelow=true,
    final limitAbove=true)
    "Upper limit TMax of the setpoint, reset by outdoor air temperature"
    annotation (Placement(transformation(extent={{-60,30},{-40,50}})));
  Buildings.Controls.OBC.CDL.Reals.AddParameter addPar(
    final p=-TSupMin)
    "Range available for the demand reset"
    annotation (Placement(transformation(extent={{-20,-30},{0,-10}})));
  Buildings.Controls.OBC.CDL.Reals.Multiply mul
    "Reduction due to cooling demand"
    annotation (Placement(transformation(extent={{20,-50},{40,-30}})));
  Buildings.Controls.OBC.CDL.Reals.Subtract sub
    "Setpoint before the final limit"
    annotation (Placement(transformation(extent={{60,-10},{80,10}})));
  Buildings.Controls.OBC.CDL.Reals.Limiter lim(
    final uMax=TSupMax,
    final uMin=TSupMin)
    "Keep the setpoint between its limits"
    annotation (Placement(transformation(extent={{100,-10},{120,10}})));

equation
  connect(conTOutMin.y, lin.x1);
  connect(conTSupMax.y, lin.f1);
  connect(conTOutMax.y, lin.x2);
  connect(conTSupMin.y, lin.f2);
  connect(TOut, lin.u);
  connect(lin.y, addPar.u);
  connect(addPar.y, mul.u1);
  connect(uCooDem, mul.u2);
  connect(lin.y, sub.u1);
  connect(mul.y, sub.u2);
  connect(sub.y, lim.u);
  connect(lim.y, TSupSet);
  annotation (
    defaultComponentName="supTemRes",
    Diagram(coordinateSystem(extent={{-140,-120},{140,120}})),
    Icon(coordinateSystem(extent={{-140,-120},{140,120}})),
    Documentation(info="<html>
<p>
The upper limit <i>TMax</i> is <code>TSupMax</code> for <code>TOut</code> at or
below <code>TOutMin</code>, falls linearly to <code>TSupMin</code> at
<code>TOutMax</code>, and stays there above it. The setpoint is
</p>
<pre>
  TSupSet = TMax - uCooDem*(TMax - TSupMin)
</pre>
<p>
limited to <code>TSupMin</code> and <code>TSupMax</code>.
</p>
</html>"));
end SupplyAirTempReset;
