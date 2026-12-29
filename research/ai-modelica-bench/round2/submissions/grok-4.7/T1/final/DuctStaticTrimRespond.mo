within AIBenchR2;
block DuctStaticTrimRespond
  "Duct static pressure trim and respond reset"
  final parameter Real iniSet=120 "Initial setpoint (Pa)";
  final parameter Real minSet=37 "Minimum setpoint (Pa)";
  final parameter Real maxSet=370 "Maximum setpoint (Pa)";
  final parameter Real delTim=300 "Delay after device on (s)";
  final parameter Real samplePeriod=120 "Sample period (s)";
  final parameter Integer numIgnReq=2 "Ignored requests";
  final parameter Real triAmo=-10 "Trim amount (Pa)";
  final parameter Real resAmo=15 "Respond amount (Pa)";
  final parameter Real maxRes=37 "Max respond per step (Pa)";
  final parameter Boolean have_hol=false "Hold option unused";

  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uDevSta
    "Device proved on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput nReq
    "Count of active pressure requests";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput ySet
    "Static pressure setpoint (Pa)";

  Buildings.Controls.OBC.CDL.Logical.TrueDelay delOn(
    final delayTime=delTim,
    final delayOnInit=true)
    "Wait delTim after the device proves on";
  Buildings.Controls.OBC.CDL.Logical.Edge edgAct
    "First sample when the delay expires";
  Buildings.Controls.OBC.CDL.Logical.FallingEdge falAct
    "Reset when trim and respond deactivates";
  Buildings.Controls.OBC.CDL.Logical.Timer timSte(final t=samplePeriod)
    "Periodic step timer";
  Buildings.Controls.OBC.CDL.Logical.Pre prePas
    "Break the self-reset algebraic loop";
  Buildings.Controls.OBC.CDL.Logical.Not notPas
    "Timer runs until the step expires";
  Buildings.Controls.OBC.CDL.Logical.And andTim
    "Run the step timer only while active";
  Buildings.Controls.OBC.CDL.Logical.Or orSte
    "Sample on activation or on each period";
  Buildings.Controls.OBC.CDL.Logical.Or orUpd
    "Update the stored setpoint on sample or deactivation";

  Buildings.Controls.OBC.CDL.Integers.GreaterThreshold greIgn(final t=numIgnReq)
    "True when requests exceed the ignored count";
  Buildings.Controls.OBC.CDL.Integers.AddParameter subIgn(final p=-numIgnReq)
    "Requests above the ignored count";
  Buildings.Controls.OBC.CDL.Conversions.IntegerToReal intToRea
    "Net requests as Real";
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gaiRes(final k=resAmo)
    "Uncapped respond amount";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conMax(final k=maxRes)
    "Maximum respond per step";
  Buildings.Controls.OBC.CDL.Reals.Min minRes
    "Cap the respond amount";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTri(final k=triAmo)
    "Trim amount";
  Buildings.Controls.OBC.CDL.Reals.Switch swiDel
    "Respond when requests exceed ignored, otherwise trim";

  Buildings.Controls.OBC.CDL.Reals.Add addSet
    "Current setpoint plus the step change";
  Buildings.Controls.OBC.CDL.Reals.Limiter limSet(
    final uMin=minSet,
    final uMax=maxSet)
    "Clamp to minSet and maxSet";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conIni(final k=iniSet)
    "Initial setpoint";
  Buildings.Controls.OBC.CDL.Reals.Switch swiNex
    "Updated setpoint while active, otherwise initial";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conZer(final k=0)
    "Hold the integrator between samples";
  Buildings.Controls.OBC.CDL.Reals.IntegratorWithReset staSet(
    final k=1,
    final y_start=iniSet)
    "Stored setpoint";
  Buildings.Controls.OBC.CDL.Reals.Switch swiOut
    "Output initial setpoint while the device is off or still in delay";
equation
  connect(uDevSta, delOn.u);
  connect(delOn.y, edgAct.u);
  connect(delOn.y, falAct.u);

  connect(timSte.passed, prePas.u);
  connect(prePas.y, notPas.u);
  connect(delOn.y, andTim.u1);
  connect(notPas.y, andTim.u2);
  connect(andTim.y, timSte.u);

  connect(edgAct.y, orSte.u1);
  connect(timSte.passed, orSte.u2);
  connect(orSte.y, orUpd.u1);
  connect(falAct.y, orUpd.u2);

  connect(nReq, greIgn.u);
  connect(nReq, subIgn.u);
  connect(subIgn.y, intToRea.u);
  connect(intToRea.y, gaiRes.u);
  connect(gaiRes.y, minRes.u1);
  connect(conMax.y, minRes.u2);
  connect(minRes.y, swiDel.u1);
  connect(greIgn.y, swiDel.u2);
  connect(conTri.y, swiDel.u3);

  connect(staSet.y, addSet.u1);
  connect(swiDel.y, addSet.u2);
  connect(addSet.y, limSet.u);
  connect(limSet.y, swiNex.u1);
  connect(delOn.y, swiNex.u2);
  connect(conIni.y, swiNex.u3);

  connect(conZer.y, staSet.u);
  connect(swiNex.y, staSet.y_reset_in);
  connect(orUpd.y, staSet.trigger);

  connect(staSet.y, swiOut.u1);
  connect(delOn.y, swiOut.u2);
  connect(conIni.y, swiOut.u3);
  connect(swiOut.y, ySet);
  annotation (Documentation(info="<html><p>CDL implementation of duct static trim and respond. have_hol is unused because the spec sets it false.</p></html>"));
end DuctStaticTrimRespond;
