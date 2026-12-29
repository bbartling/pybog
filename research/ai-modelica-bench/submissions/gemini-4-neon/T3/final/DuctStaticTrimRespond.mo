within AIBench;
block DuctStaticTrimRespond
  "G36-style duct static pressure trim and respond setpoint reset"
  parameter Real iniSet(
    final quantity="Pressure",
    final unit="Pa")=125
    "Initial static pressure setpoint";
  parameter Real minSet(
    final quantity="Pressure",
    final unit="Pa")=25
    "Minimum static pressure setpoint";
  parameter Real maxSet(
    final quantity="Pressure",
    final unit="Pa")=375
    "Maximum static pressure setpoint";
  parameter Real delTim(
    final quantity="Time",
    final unit="s")=600
    "Delay time after device starts before trim and respond activates";
  parameter Real samTim(
    final quantity="Time",
    final unit="s")=120
    "Time step between trim and respond adjustments";
  parameter Integer numIgnReq=2
    "Number of ignored pressure requests";
  parameter Real triAmo(
    final quantity="Pressure",
    final unit="Pa")=-12
    "Trim amount per step when requests do not exceed ignored count";
  parameter Real resAmo(
    final quantity="Pressure",
    final unit="Pa")=15
    "Respond amount per net request above ignored count";
  parameter Real maxRes(
    final quantity="Pressure",
    final unit="Pa")=32
    "Maximum positive response per step";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uDevSta
    "Fan proven on status";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput nReq
    "Number of zone static pressure requests";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput ySet(
    final quantity="Pressure",
    final unit="Pa")
    "Duct static pressure setpoint";

  Buildings.Controls.OBC.CDL.Logical.TrueDelay truDel(
    final delayTime=delTim,
    final delayOnInit=true)
    "Startup delay before trim and respond activates";
  Buildings.Controls.OBC.CDL.Logical.Edge edgAct(
    final pre_u_start=false)
    "Detect rising edge when startup delay completes";
  Buildings.Controls.OBC.CDL.Logical.FallingEdge falAct(
    final pre_u_start=false)
    "Detect falling edge when trim and respond deactivates";
  Buildings.Controls.OBC.CDL.Logical.Timer timSte(
    final t=samTim)
    "Periodic step timer";
  Buildings.Controls.OBC.CDL.Logical.Pre preTim(
    final pre_u_start=false)
    "Break algebraic loop for self-resetting step timer";
  Buildings.Controls.OBC.CDL.Logical.Not notPreTim
    "Reset timer for one event iteration when step expires";
  Buildings.Controls.OBC.CDL.Logical.And andTim
    "Run periodic timer while active";
  Buildings.Controls.OBC.CDL.Logical.Or orSteTri
    "Trigger update on activation edge or step timer expiry";
  Buildings.Controls.OBC.CDL.Logical.Or orUpdTri
    "Trigger integrator reinit on active step or deactivation reset";

  Buildings.Controls.OBC.CDL.Integers.GreaterThreshold greIgn(
    final t=numIgnReq)
    "True when request count exceeds ignored requests";
  Buildings.Controls.OBC.CDL.Integers.AddParameter subIgn(
    final p=-numIgnReq)
    "Net requests above ignored threshold";
  Buildings.Controls.OBC.CDL.Conversions.IntegerToReal intToRea
    "Convert net requests to Real";
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gaiRes(
    final k=resAmo)
    "Uncapped response amount";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conMaxRes(
    final k=maxRes)
    "Maximum response amount per step";
  Buildings.Controls.OBC.CDL.Reals.Min minRes
    "Cap response amount at maxRes";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTri(
    final k=triAmo)
    "Trim amount per step";
  Buildings.Controls.OBC.CDL.Reals.Switch swiDel
    "Select respond amount or trim amount";

  Buildings.Controls.OBC.CDL.Reals.Add addSet
    "Previous setpoint plus step delta";
  Buildings.Controls.OBC.CDL.Reals.Limiter limSet(
    final uMin=minSet,
    final uMax=maxSet)
    "Clamp updated setpoint between minSet and maxSet";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conIni(
    final k=iniSet)
    "Initial setpoint constant";
  Buildings.Controls.OBC.CDL.Reals.Switch swiRes
    "Select updated setpoint when active or initial setpoint when inactive";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conZer(
    final k=0)
    "Zero derivative input so integrator holds state between steps";
  Buildings.Controls.OBC.CDL.Reals.IntegratorWithReset intSet(
    final k=1,
    final y_start=iniSet)
    "State holding the current setpoint between steps";
  Buildings.Controls.OBC.CDL.Reals.Switch swiOut
    "Output current setpoint when active or initial setpoint otherwise";
equation
  connect(uDevSta, truDel.u);
  connect(truDel.y, edgAct.u);
  connect(truDel.y, falAct.u);

  connect(timSte.passed, preTim.u);
  connect(preTim.y, notPreTim.u);
  connect(truDel.y, andTim.u1);
  connect(notPreTim.y, andTim.u2);
  connect(andTim.y, timSte.u);

  connect(edgAct.y, orSteTri.u1);
  connect(timSte.passed, orSteTri.u2);
  connect(orSteTri.y, orUpdTri.u1);
  connect(falAct.y, orUpdTri.u2);

  connect(nReq, greIgn.u);
  connect(nReq, subIgn.u);
  connect(subIgn.y, intToRea.u);
  connect(intToRea.y, gaiRes.u);
  connect(gaiRes.y, minRes.u1);
  connect(conMaxRes.y, minRes.u2);
  connect(minRes.y, swiDel.u1);
  connect(greIgn.y, swiDel.u2);
  connect(conTri.y, swiDel.u3);

  connect(intSet.y, addSet.u1);
  connect(swiDel.y, addSet.u2);
  connect(addSet.y, limSet.u);
  connect(limSet.y, swiRes.u1);
  connect(truDel.y, swiRes.u2);
  connect(conIni.y, swiRes.u3);

  connect(conZer.y, intSet.u);
  connect(swiRes.y, intSet.y_reset_in);
  connect(orUpdTri.y, intSet.trigger);

  connect(intSet.y, swiOut.u1);
  connect(truDel.y, swiOut.u2);
  connect(conIni.y, swiOut.u3);
  connect(swiOut.y, ySet);
end DuctStaticTrimRespond;
