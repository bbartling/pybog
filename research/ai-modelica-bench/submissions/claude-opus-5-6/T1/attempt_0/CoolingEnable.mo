within AIBench;
block CoolingEnable
  "Enable cooling from the outdoor air temperature with hysteresis"
  parameter Real TEna(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=291.15
    "Enable cooling above this outdoor air temperature";
  parameter Real TDis(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=289.15
    "Disable cooling below this outdoor air temperature";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Outdoor air temperature"
    annotation (Placement(transformation(extent={{-140,-20},{-100,20}})));
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yEna
    "True when cooling is enabled"
    annotation (Placement(transformation(extent={{100,-20},{140,20}})));

protected
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uLow=TDis,
    final uHigh=TEna)
    "Outdoor air temperature comparison with deadband"
    annotation (Placement(transformation(extent={{-10,-10},{10,10}})));

equation
  connect(TOut, hys.u);
  connect(hys.y, yEna);
  annotation (
    defaultComponentName="cooEna",
    Documentation(info="<html>
<p>
Cooling is enabled when <code>TOut</code> rises above <code>TEna</code> and
disabled when it falls below <code>TDis</code>. Between the two limits the
output keeps its last value. The output is false if the simulation starts
inside the deadband.
</p>
</html>"));
end CoolingEnable;
