within AIBenchR2;
block SetpointTimeSuppression
  "Suppress control after a setpoint change for a temperature-proportional time"
  parameter Real chaRat(
    final unit="s/K")=540
    "Suppression seconds per kelvin of zone-to-setpoint difference";
  parameter Real maxTim(
    final quantity="Time",
    final unit="s")=1800
    "Maximum suppression time";
  parameter Real samplePeriod(
    final quantity="Time",
    final unit="s")=120
    "Sample period";
  parameter Real dTHys(
    final quantity="TemperatureDifference",
    final unit="K")=0.25
    "Setpoint-change detection hysteresis";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TSet(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Setpoint temperature";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TZon(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Zone temperature";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yAftSup
    "True when no change is pending or suppression has finished";

protected
  Buildings.Controls.OBC.CDL.Discrete.Sampler samSet(
    final samplePeriod=samplePeriod)
    "Sample current setpoint";
  Buildings.Controls.OBC.CDL.Discrete.UnitDelay uniDel(
    final samplePeriod=samplePeriod)
    "Previous sampled setpoint";
  Buildings.Controls.OBC.CDL.Reals.Subtract sub1
    "Sample-to-sample setpoint change";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant con1(
    final k=true)
    "Constant true";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay truDel(
    final delayTime=samplePeriod,
    final delayOnInit=true)
    "Ignore the first sampling period";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conZer(
    final k=0)
    "Zero";
  Buildings.Controls.OBC.CDL.Reals.Switch swi
    "Pass change only after first sample";
  Buildings.Controls.OBC.CDL.Reals.Abs abs1
    "Absolute setpoint change";
  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold greThr(
    final t=dTHys,
    final h=0.5*dTHys)
    "Detect setpoint change";
  Buildings.Controls.OBC.CDL.Logical.Latch lat
    "Hold change-detected until suppression ends";
  Buildings.Controls.OBC.CDL.Logical.Pre pre1
    "Break algebraic loop on latch clear";
  Buildings.Controls.OBC.CDL.Logical.Edge edg
    "Rising edge of change detection";
  Buildings.Controls.OBC.CDL.Logical.Timer tim
    "Elapsed time since change";
  Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler triSam
    "Setpoint at change instant";
  Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler triSam1
    "Zone temperature at change instant";
  Buildings.Controls.OBC.CDL.Reals.Subtract temDif
    "Setpoint minus zone at change";
  Buildings.Controls.OBC.CDL.Reals.Abs abs2
    "Absolute temperature difference";
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gai(
    final k=chaRat)
    "chaRat times temperature difference";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant maxSupTim(
    final k=maxTim)
    "Maximum suppression";
  Buildings.Controls.OBC.CDL.Reals.Min supTim
    "Suppression duration";
  Buildings.Controls.OBC.CDL.Reals.Greater pasSup
    "Timer exceeded suppression duration";
  Buildings.Controls.OBC.CDL.Logical.Latch lat1
    "Suppression finished";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant con5(
    final k=true)
    "True when no change is active";
  Buildings.Controls.OBC.CDL.Logical.Switch pasSupTim
    "Output after-suppression status";

equation
  connect(TSet, samSet.u);
  connect(samSet.y, uniDel.u);
  connect(samSet.y, sub1.u1);
  connect(uniDel.y, sub1.u2);
  connect(con1.y, truDel.u);
  connect(sub1.y, swi.u1);
  connect(truDel.y, swi.u2);
  connect(conZer.y, swi.u3);
  connect(swi.y, abs1.u);
  connect(abs1.y, greThr.u);
  connect(greThr.y, lat.u);
  connect(pre1.y, lat.clr);
  connect(lat.y, edg.u);
  connect(lat.y, tim.u);
  connect(TSet, triSam.u);
  connect(TZon, triSam1.u);
  connect(edg.y, triSam.trigger);
  connect(edg.y, triSam1.trigger);
  connect(edg.y, lat1.clr);
  connect(triSam.y, temDif.u1);
  connect(triSam1.y, temDif.u2);
  connect(temDif.y, abs2.u);
  connect(abs2.y, gai.u);
  connect(gai.y, supTim.u1);
  connect(maxSupTim.y, supTim.u2);
  connect(tim.y, pasSup.u1);
  connect(supTim.y, pasSup.u2);
  connect(pasSup.y, lat1.u);
  connect(pasSup.y, pre1.u);
  connect(lat1.y, pasSupTim.u1);
  connect(lat.y, pasSupTim.u2);
  connect(con5.y, pasSupTim.u3);
  connect(pasSupTim.y, yAftSup);
end SetpointTimeSuppression;
