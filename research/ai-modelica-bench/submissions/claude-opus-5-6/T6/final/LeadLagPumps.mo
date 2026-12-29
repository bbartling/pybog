within AIBench;
block LeadLagPumps
  "Run one of two pumps with runtime alternation and fault switchover"
  parameter Real altTim(
    final quantity="Time",
    final unit="s")=604800
    "Enabled runtime after which the lead pump alternates";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna
    "True when the pumps are enabled"
    annotation (Placement(transformation(extent={{-200,60},{-160,100}})));
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau1
    "True when pump 1 has a fault"
    annotation (Placement(transformation(extent={{-200,-20},{-160,20}})));
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau2
    "True when pump 2 has a fault"
    annotation (Placement(transformation(extent={{-200,-100},{-160,-60}})));
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum1
    "Pump 1 command"
    annotation (Placement(transformation(extent={{160,20},{200,60}})));
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum2
    "Pump 2 command"
    annotation (Placement(transformation(extent={{160,-60},{200,-20}})));

protected
  Buildings.Controls.OBC.CDL.Logical.TimerAccumulating timAcc(
    final t=altTim)
    "Enabled runtime since the last alternation"
    annotation (Placement(transformation(extent={{-120,70},{-100,90}})));
  Buildings.Controls.OBC.CDL.Logical.Pre preRes
    "Reset the runtime once the alternation has been counted"
    annotation (Placement(transformation(extent={{-80,90},{-60,110}})));
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant conFal(
    final k=false)
    "The lead selection is never cleared"
    annotation (Placement(transformation(extent={{-80,30},{-60,50}})));
  Buildings.Controls.OBC.CDL.Logical.Toggle togLea
    "True when pump 2 is the lead pump"
    annotation (Placement(transformation(extent={{-40,60},{-20,80}})));
  Buildings.Controls.OBC.CDL.Logical.Not lea1
    "True when pump 1 is the lead pump"
    annotation (Placement(transformation(extent={{0,60},{20,80}})));
  Buildings.Controls.OBC.CDL.Logical.Not hea1
    "True when pump 1 is healthy"
    annotation (Placement(transformation(extent={{-120,-10},{-100,10}})));
  Buildings.Controls.OBC.CDL.Logical.Not hea2
    "True when pump 2 is healthy"
    annotation (Placement(transformation(extent={{-120,-90},{-100,-70}})));
  Buildings.Controls.OBC.CDL.Logical.Or sel1
    "Pump 1 is the lead pump or replaces pump 2"
    annotation (Placement(transformation(extent={{40,50},{60,70}})));
  Buildings.Controls.OBC.CDL.Logical.Or sel2
    "Pump 2 is the lead pump or replaces pump 1"
    annotation (Placement(transformation(extent={{40,-50},{60,-30}})));
  Buildings.Controls.OBC.CDL.Logical.And ava1
    "Pump 1 is enabled and healthy"
    annotation (Placement(transformation(extent={{40,10},{60,30}})));
  Buildings.Controls.OBC.CDL.Logical.And ava2
    "Pump 2 is enabled and healthy"
    annotation (Placement(transformation(extent={{40,-90},{60,-70}})));
  Buildings.Controls.OBC.CDL.Logical.And run1
    "Pump 1 command"
    annotation (Placement(transformation(extent={{100,30},{120,50}})));
  Buildings.Controls.OBC.CDL.Logical.And run2
    "Pump 2 command"
    annotation (Placement(transformation(extent={{100,-50},{120,-30}})));

equation
  connect(uEna, timAcc.u);
  connect(timAcc.passed, preRes.u);
  connect(preRes.y, timAcc.reset);
  connect(timAcc.passed, togLea.u);
  connect(conFal.y, togLea.clr);
  connect(togLea.y, lea1.u);
  connect(uFau1, hea1.u);
  connect(uFau2, hea2.u);
  connect(lea1.y, sel1.u1);
  connect(uFau2, sel1.u2);
  connect(togLea.y, sel2.u1);
  connect(uFau1, sel2.u2);
  connect(uEna, ava1.u1);
  connect(hea1.y, ava1.u2);
  connect(uEna, ava2.u1);
  connect(hea2.y, ava2.u2);
  connect(sel1.y, run1.u1);
  connect(ava1.y, run1.u2);
  connect(sel2.y, run2.u1);
  connect(ava2.y, run2.u2);
  connect(run1.y, yPum1);
  connect(run2.y, yPum2);
  annotation (
    defaultComponentName="leaLagPum",
    Diagram(coordinateSystem(extent={{-160,-120},{160,120}})),
    Icon(coordinateSystem(extent={{-160,-120},{160,120}})),
    Documentation(info="<html>
<p>
Pump 1 is the lead pump at initial time. The lead alternates each time
<code>uEna</code> has been true for a total of <code>altTim</code>. Time while
disabled does not count, and the accumulated time is kept through a disable.
</p>
<p>
A pump runs when it is enabled, healthy, and either the lead pump or the
replacement for a faulted pump. At most one pump runs, and none runs when both
have a fault.
</p>
<p>
A fault does not change the lead selection or the alternation schedule. When
the fault of the lead pump clears, that pump runs again.
</p>
</html>"));
end LeadLagPumps;
