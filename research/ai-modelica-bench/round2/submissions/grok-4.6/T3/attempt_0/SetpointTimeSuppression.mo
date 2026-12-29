within AIBenchR2;
block SetpointTimeSuppression
  "Suppress related control action after a setpoint change"
  final parameter Real chaRat=540
    "Suppression time per kelvin of setpoint-to-zone difference";
  final parameter Real maxTim=1800
    "Maximum suppression time";
  final parameter Real samplePeriod=120
    "Sample period";
  final parameter Real dTHys=0.25
    "Temperature difference treated as zero";

  Buildings.Controls.OBC.CDL.Interfaces.RealInput TSet
    "Setpoint temperature";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TZon
    "Zone temperature";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yAftSup
    "True when there is no setpoint change, or the suppression time has elapsed";

  Buildings.Controls.OBC.CDL.Discrete.Sampler samSet(
    final samplePeriod=samplePeriod)
    "Sample the setpoint";
  Buildings.Controls.OBC.CDL.Discrete.UnitDelay uniDel(
    final samplePeriod=samplePeriod)
    "Previous sampled setpoint";
  Buildings.Controls.OBC.CDL.Reals.Subtract subSet
    "Change in sampled setpoint";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant conTru(
    final k=true)
    "Constant true";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay truDel(
    final delayTime=samplePeriod,
    final delayOnInit=true)
    "Ignore the first sampling period";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conZer(
    final k=0)
    "Zero";
  Buildings.Controls.OBC.CDL.Reals.Switch swiCha
    "Hold the setpoint change at zero during the first sample period";
  Buildings.Controls.OBC.CDL.Reals.Abs absCha
    "Absolute setpoint change";
  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold greThr(
    final t=dTHys,
    final h=0.5*dTHys)
    "Setpoint changed by more than the hysteresis";
  Buildings.Controls.OBC.CDL.Logical.Latch lat
    "Hold true from the setpoint change until the suppression time has elapsed";
  Buildings.Controls.OBC.CDL.Logical.Timer tim
    "Elapsed time since the setpoint change";
  Buildings.Controls.OBC.CDL.Logical.Edge edg
    "Rising edge of a new setpoint change";
  Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler triSamSet
    "Setpoint at the change instant";
  Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler triSamZon
    "Zone temperature at the change instant";
  Buildings.Controls.OBC.CDL.Reals.Subtract temDif
    "Setpoint minus zone temperature at the change";
  Buildings.Controls.OBC.CDL.Reals.Abs absTem
    "Absolute temperature difference at the change";
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gai(
    final k=chaRat)
    "Required suppression time";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conMaxTim(
    final k=maxTim)
    "Maximum suppression time";
  Buildings.Controls.OBC.CDL.Reals.Min supTim
    "Suppression time limited to maxTim";
  Buildings.Controls.OBC.CDL.Reals.Greater pasSup
    "Elapsed time has reached the required suppression time";
  Buildings.Controls.OBC.CDL.Logical.Pre pre1
    "Break the algebraic loop on the latch clear";
  Buildings.Controls.OBC.CDL.Logical.Latch latPas
    "True after the suppression time has elapsed, until the next change";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant conTru1(
    final k=true)
    "True when no suppression is active";
  Buildings.Controls.OBC.CDL.Logical.Switch pasSupTim
    "After suppression if a change is latched, otherwise true";

equation
  connect(TSet, samSet.u);
  connect(samSet.y, uniDel.u);
  connect(samSet.y, subSet.u1);
  connect(uniDel.y, subSet.u2);
  connect(conTru.y, truDel.u);
  connect(subSet.y, swiCha.u1);
  connect(conZer.y, swiCha.u3);
  connect(truDel.y, swiCha.u2);
  connect(swiCha.y, absCha.u);
  connect(absCha.y, greThr.u);
  connect(greThr.y, lat.u);
  connect(lat.y, tim.u);
  connect(lat.y, edg.u);
  connect(TSet, triSamSet.u);
  connect(TZon, triSamZon.u);
  connect(edg.y, triSamSet.trigger);
  connect(edg.y, triSamZon.trigger);
  connect(triSamSet.y, temDif.u1);
  connect(triSamZon.y, temDif.u2);
  connect(temDif.y, absTem.u);
  connect(absTem.y, gai.u);
  connect(gai.y, supTim.u1);
  connect(conMaxTim.y, supTim.u2);
  connect(tim.y, pasSup.u1);
  connect(supTim.y, pasSup.u2);
  connect(pasSup.y, pre1.u);
  connect(pre1.y, lat.clr);
  connect(pasSup.y, latPas.u);
  connect(edg.y, latPas.clr);
  connect(lat.y, pasSupTim.u2);
  connect(latPas.y, pasSupTim.u1);
  connect(conTru1.y, pasSupTim.u3);
  connect(pasSupTim.y, yAftSup);
end SetpointTimeSuppression;
