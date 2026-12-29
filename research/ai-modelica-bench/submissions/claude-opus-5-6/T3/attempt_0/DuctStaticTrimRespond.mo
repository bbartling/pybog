within AIBench;
block DuctStaticTrimRespond
  "Trim and respond reset of the duct static pressure setpoint"
  parameter Real iniSet(
    final quantity="PressureDifference",
    final unit="Pa")=125
    "Initial setpoint";
  parameter Real minSet(
    final quantity="PressureDifference",
    final unit="Pa")=25
    "Minimum setpoint";
  parameter Real maxSet(
    final quantity="PressureDifference",
    final unit="Pa")=375
    "Maximum setpoint";
  parameter Real delTim(
    final quantity="Time",
    final unit="s")=600
    "Delay after the fan is proven on before the reset becomes active";
  parameter Real samplePeriod(
    final quantity="Time",
    final unit="s")=120
    "Time step of the reset";
  parameter Integer numIgnReq=2
    "Number of ignored requests";
  parameter Real triAmo(
    final quantity="PressureDifference",
    final unit="Pa")=-12
    "Trim amount, applied at every time step";
  parameter Real resAmo(
    final quantity="PressureDifference",
    final unit="Pa")=15
    "Respond amount for each request that is not ignored";
  parameter Real maxRes(
    final quantity="PressureDifference",
    final unit="Pa")=32
    "Maximum response at each time step, before the trim is added";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uDevSta
    "True when the fan is proven on"
    annotation (Placement(transformation(extent={{-200,60},{-160,100}})));
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput nReq
    "Number of zone static pressure requests"
    annotation (Placement(transformation(extent={{-200,-100},{-160,-60}})));
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput ySet(
    final quantity="PressureDifference",
    final unit="Pa")
    "Duct static pressure setpoint"
    annotation (Placement(transformation(extent={{160,-20},{200,20}})));

protected
  Buildings.Controls.OBC.CDL.Logical.TrueDelay truDel(
    final delayTime=delTim,
    final delayOnInit=true)
    "True when the reset is active"
    annotation (Placement(transformation(extent={{-140,70},{-120,90}})));
  Buildings.Controls.OBC.CDL.Logical.Pre pre
    "Exclude a time step that coincides with the end of the delay"
    annotation (Placement(transformation(extent={{-100,70},{-80,90}})));
  Buildings.Controls.OBC.CDL.Integers.AddParameter addIgn(
    final p=-numIgnReq)
    "Requests above the ignored number"
    annotation (Placement(transformation(extent={{-140,-90},{-120,-70}})));
  Buildings.Controls.OBC.CDL.Conversions.IntegerToReal intToRea
    "Convert the request number to a real value"
    annotation (Placement(transformation(extent={{-110,-90},{-90,-70}})));
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gai(
    final k=resAmo)
    "Response to the requests"
    annotation (Placement(transformation(extent={{-80,-90},{-60,-70}})));
  Buildings.Controls.OBC.CDL.Reals.Limiter limRes(
    final uMax=maxRes,
    final uMin=0)
    "No response at or below the ignored number, and no more than the maximum"
    annotation (Placement(transformation(extent={{-50,-90},{-30,-70}})));
  Buildings.Controls.OBC.CDL.Reals.AddParameter addTri(
    final p=triAmo)
    "Net change at this time step"
    annotation (Placement(transformation(extent={{-20,-90},{0,-70}})));
  Buildings.Controls.OBC.CDL.Reals.Add add2
    "Setpoint after the net change"
    annotation (Placement(transformation(extent={{-60,-30},{-40,-10}})));
  Buildings.Controls.OBC.CDL.Reals.Limiter limSet(
    final uMax=maxSet,
    final uMin=minSet)
    "Keep the setpoint between its limits"
    annotation (Placement(transformation(extent={{-30,-30},{-10,-10}})));
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conIni(
    final k=iniSet)
    "Initial setpoint"
    annotation (Placement(transformation(extent={{-60,10},{-40,30}})));
  Buildings.Controls.OBC.CDL.Reals.Switch swiNex
    "Next setpoint, equal to the initial setpoint while the reset is inactive"
    annotation (Placement(transformation(extent={{20,-10},{40,10}})));
  Buildings.Controls.OBC.CDL.Discrete.ZeroOrderHold zerOrdHol(
    final samplePeriod=samplePeriod)
    "Setpoint stored at the last time step"
    annotation (Placement(transformation(extent={{60,-10},{80,10}})));
  Buildings.Controls.OBC.CDL.Reals.Switch swiOut
    "Return to the initial setpoint as soon as the fan is off"
    annotation (Placement(transformation(extent={{120,-10},{140,10}})));

equation
  connect(uDevSta, truDel.u);
  connect(truDel.y, pre.u);
  connect(nReq, addIgn.u);
  connect(addIgn.y, intToRea.u);
  connect(intToRea.y, gai.u);
  connect(gai.y, limRes.u);
  connect(limRes.y, addTri.u);
  connect(zerOrdHol.y, add2.u1);
  connect(addTri.y, add2.u2);
  connect(add2.y, limSet.u);
  connect(limSet.y, swiNex.u1);
  connect(pre.y, swiNex.u2);
  connect(conIni.y, swiNex.u3);
  connect(swiNex.y, zerOrdHol.u);
  connect(zerOrdHol.y, swiOut.u1);
  connect(truDel.y, swiOut.u2);
  connect(conIni.y, swiOut.u3);
  connect(swiOut.y, ySet);
  annotation (
    defaultComponentName="triRes",
    Diagram(coordinateSystem(extent={{-160,-120},{160,120}})),
    Icon(coordinateSystem(extent={{-160,-120},{160,120}})),
    Documentation(info="<html>
<p>
The setpoint stays at <code>iniSet</code> until the fan has been proven on for
<code>delTim</code>. After that, at every time step it changes by
</p>
<pre>
  triAmo + min(maxRes, resAmo*max(0, nReq - numIgnReq))
</pre>
<p>
and is limited to <code>minSet</code> and <code>maxSet</code>. The limit
<code>maxRes</code> applies to the response alone, so the largest net increase
in one step is <code>maxRes + triAmo</code>. The setpoint returns to
<code>iniSet</code> as soon as <code>uDevSta</code> is false.
</p>
<p>
Time steps are multiples of <code>samplePeriod</code> in absolute time. A time
step that coincides with the end of the delay is not used, so a fan that starts
on a time step has its first change at <code>delTim + samplePeriod</code>.
</p>
</html>"));
end DuctStaticTrimRespond;
