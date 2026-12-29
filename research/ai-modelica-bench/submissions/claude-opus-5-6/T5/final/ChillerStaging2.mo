within AIBench;
block ChillerStaging2
  "Stage two chillers from the part-load ratio of the current stage"
  parameter Real plrUp(
    final unit="1")=0.9
    "Stage up when the part-load ratio stays above this value";
  parameter Real plrDow(
    final unit="1")=0.4
    "Stage down when the part-load ratio stays below this value";
  parameter Real staTim(
    final quantity="Time",
    final unit="s")=900
    "Time that a stage must be held and that the part-load ratio must persist";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uPlr(
    final unit="1")
    "Part-load ratio relative to the capacity of the current stage"
    annotation (Placement(transformation(extent={{-200,20},{-160,60}})));
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna
    "True when the chiller plant is enabled"
    annotation (Placement(transformation(extent={{-200,-100},{-160,-60}})));
  Buildings.Controls.OBC.CDL.Interfaces.IntegerOutput ySta
    "Chiller stage, 0 to 2"
    annotation (Placement(transformation(extent={{160,-20},{200,20}})));

protected
  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold greThr(
    final t=plrUp,
    final h=0)
    "Part-load ratio is high"
    annotation (Placement(transformation(extent={{-140,50},{-120,70}})));
  Buildings.Controls.OBC.CDL.Reals.LessThreshold lesThr(
    final t=plrDow,
    final h=0)
    "Part-load ratio is low"
    annotation (Placement(transformation(extent={{-140,10},{-120,30}})));
  Buildings.Controls.OBC.CDL.Logical.Not notSta2
    "True when the plant is not in stage 2"
    annotation (Placement(transformation(extent={{-100,90},{-80,110}})));
  Buildings.Controls.OBC.CDL.Logical.And inSta1
    "True when the plant is in stage 1"
    annotation (Placement(transformation(extent={{-60,90},{-40,110}})));
  Buildings.Controls.OBC.CDL.Logical.And higInSta1
    "High part-load ratio while in stage 1"
    annotation (Placement(transformation(extent={{-20,50},{0,70}})));
  Buildings.Controls.OBC.CDL.Logical.And lowInSta2
    "Low part-load ratio while in stage 2"
    annotation (Placement(transformation(extent={{-20,10},{0,30}})));
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delUp(
    final delayTime=staTim,
    final delayOnInit=true)
    "Stage up after the condition has persisted in stage 1"
    annotation (Placement(transformation(extent={{20,50},{40,70}})));
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delDow(
    final delayTime=staTim,
    final delayOnInit=true)
    "Stage down after the condition has persisted in stage 2"
    annotation (Placement(transformation(extent={{20,10},{40,30}})));
  Buildings.Controls.OBC.CDL.Logical.Not notEna
    "True when the plant is disabled"
    annotation (Placement(transformation(extent={{-60,-50},{-40,-30}})));
  Buildings.Controls.OBC.CDL.Logical.Or or2
    "Leave stage 2 on stage down or on disable"
    annotation (Placement(transformation(extent={{50,-20},{70,0}})));
  Buildings.Controls.OBC.CDL.Logical.Latch latSta2
    "True while the plant is in stage 2"
    annotation (Placement(transformation(extent={{80,30},{100,50}})));
  Buildings.Controls.OBC.CDL.Logical.Pre preSta2
    "Break the loop from the stage to its own transition conditions"
    annotation (Placement(transformation(extent={{120,90},{140,110}})));
  Buildings.Controls.OBC.CDL.Conversions.BooleanToInteger intEna
    "One stage while the plant is enabled"
    annotation (Placement(transformation(extent={{80,-90},{100,-70}})));
  Buildings.Controls.OBC.CDL.Conversions.BooleanToInteger intSta2
    "One more stage while in stage 2"
    annotation (Placement(transformation(extent={{80,-50},{100,-30}})));
  Buildings.Controls.OBC.CDL.Integers.Add addInt
    "Chiller stage"
    annotation (Placement(transformation(extent={{120,-10},{140,10}})));

equation
  connect(uPlr, greThr.u);
  connect(uPlr, lesThr.u);
  connect(latSta2.y, preSta2.u);
  connect(preSta2.y, notSta2.u);
  connect(uEna, inSta1.u1);
  connect(notSta2.y, inSta1.u2);
  connect(greThr.y, higInSta1.u1);
  connect(inSta1.y, higInSta1.u2);
  connect(lesThr.y, lowInSta2.u1);
  connect(preSta2.y, lowInSta2.u2);
  connect(higInSta1.y, delUp.u);
  connect(lowInSta2.y, delDow.u);
  connect(uEna, notEna.u);
  connect(delDow.y, or2.u1);
  connect(notEna.y, or2.u2);
  connect(delUp.y, latSta2.u);
  connect(or2.y, latSta2.clr);
  connect(uEna, intEna.u);
  connect(latSta2.y, intSta2.u);
  connect(intEna.y, addInt.u1);
  connect(intSta2.y, addInt.u2);
  connect(addInt.y, ySta);
  annotation (
    defaultComponentName="chiSta",
    Diagram(coordinateSystem(extent={{-160,-120},{160,120}})),
    Icon(coordinateSystem(extent={{-160,-120},{160,120}})),
    Documentation(info="<html>
<p>
The stage is 0 while <code>uEna</code> is false and at least 1 while it is true.
The plant stages up to 2 when <code>uPlr</code> has been above
<code>plrUp</code> for <code>staTim</code>, and back to 1 when it has been below
<code>plrDow</code> for <code>staTim</code>.
</p>
<p>
The hold after a stage change needs no timer of its own. The stage up delay
runs only in stage 1 and the stage down delay runs only in stage 2, so each
starts from zero at the stage change and cannot expire until the new stage has
been held for <code>staTim</code>. This includes the change from stage 0 to
stage 1. The persistence time and the hold run at the same time, not one after
the other.
</p>
<p>
Enable and disable take effect at once and are not subject to the hold.
</p>
</html>"));
end ChillerStaging2;
