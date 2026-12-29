within AIBenchR2;
block SetpointTimeSuppression
  "Suppress related action after a zone setpoint change"
  final parameter Real chaRat=540 "Suppression gain (s/K)";
  final parameter Real maxTim=1800 "Maximum suppression time (s)";
  final parameter Real samplePeriod=120 "Sample period (s)";
  final parameter Real dTHys=0.25 "Setpoint-change hysteresis (K)";

  Buildings.Controls.OBC.CDL.Interfaces.RealInput TSet "Setpoint temperature (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TZon "Zone temperature (K)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yAftSup
    "True when suppression is finished or no change occurred";

  Buildings.Controls.OBC.CDL.Discrete.Sampler samSet(final samplePeriod=samplePeriod)
    "Sample the setpoint";
  Buildings.Controls.OBC.CDL.Discrete.UnitDelay uniDel(
    final samplePeriod=samplePeriod,
    final y_start=0)
    "Previous sampled setpoint";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant conTru(final k=true);
  Buildings.Controls.OBC.CDL.Logical.TrueDelay ignFir(
    final delayTime=samplePeriod,
    final delayOnInit=true)
    "Ignore the first sampling period";
  Buildings.Controls.OBC.CDL.Reals.Subtract subSam
    "Sampled setpoint minus previous sample";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conZer(final k=0);
  Buildings.Controls.OBC.CDL.Reals.Switch swiDif
    "Zero the difference during the first sample period";
  Buildings.Controls.OBC.CDL.Reals.Abs absDif
    "Absolute sampled setpoint change";
  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold greCha(
    final t=dTHys,
    final h=0.5*dTHys)
    "True when the sampled change exceeds the hysteresis";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant conFal(final k=false)
    "Latch clear held false so a detected change stays latched";
  Buildings.Controls.OBC.CDL.Logical.Latch latCha
    "Hold that a setpoint change has been seen";
  Buildings.Controls.OBC.CDL.Logical.Edge edgCha
    "Rising edge of a detected change";
  Buildings.Controls.OBC.CDL.Logical.Timer timSup
    "Elapsed time since the change";
  Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler samTSet(final y_start=0)
    "Setpoint at the change";
  Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler samTZon(final y_start=0)
    "Zone temperature at the change";
  Buildings.Controls.OBC.CDL.Reals.Subtract subTZ
    "Setpoint minus zone temperature at the change";
  Buildings.Controls.OBC.CDL.Reals.Abs absTZ;
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gaiTim(final k=chaRat)
    "Temperature-proportional suppression time";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conMax(final k=maxTim);
  Buildings.Controls.OBC.CDL.Reals.Min minTim
    "Cap suppression time at maxTim";
  Buildings.Controls.OBC.CDL.Reals.Greater grePas
    "True when elapsed time exceeds the suppression time";
  Buildings.Controls.OBC.CDL.Logical.Latch latDon
    "Hold that suppression has finished until the next change";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant truOut(final k=true);
  Buildings.Controls.OBC.CDL.Logical.Switch swiOut
    "After a change, wait until suppression finishes; otherwise true";
equation
  connect(TSet, samSet.u);
  connect(samSet.y, uniDel.u);
  connect(samSet.y, subSam.u1);
  connect(uniDel.y, subSam.u2);
  connect(conTru.y, ignFir.u);
  connect(subSam.y, swiDif.u1);
  connect(ignFir.y, swiDif.u2);
  connect(conZer.y, swiDif.u3);
  connect(swiDif.y, absDif.u);
  connect(absDif.y, greCha.u);
  connect(greCha.y, latCha.u);
  connect(conFal.y, latCha.clr);
  connect(latCha.y, edgCha.u);
  connect(latCha.y, timSup.u);

  connect(TSet, samTSet.u);
  connect(edgCha.y, samTSet.trigger);
  connect(TZon, samTZon.u);
  connect(edgCha.y, samTZon.trigger);
  connect(samTSet.y, subTZ.u1);
  connect(samTZon.y, subTZ.u2);
  connect(subTZ.y, absTZ.u);
  connect(absTZ.y, gaiTim.u);
  connect(gaiTim.y, minTim.u1);
  connect(conMax.y, minTim.u2);
  connect(timSup.y, grePas.u1);
  connect(minTim.y, grePas.u2);

  connect(grePas.y, latDon.u);
  connect(edgCha.y, latDon.clr);
  connect(latDon.y, swiOut.u1);
  connect(latCha.y, swiOut.u2);
  connect(truOut.y, swiOut.u3);
  connect(swiOut.y, yAftSup);
end SetpointTimeSuppression;
