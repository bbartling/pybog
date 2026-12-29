within AIBenchR2;
block DuctStaticTrimRespond
  "Duct static pressure trim-and-respond reset"
  final parameter Real iniSet=120
    "Initial setpoint";
  final parameter Real minSet=37
    "Minimum setpoint";
  final parameter Real maxSet=370
    "Maximum setpoint";
  final parameter Real delTim=300
    "Delay after the device is proven on";
  final parameter Real samplePeriod=120
    "Sample period";
  final parameter Integer numIgnReq=2
    "Number of ignored requests";
  final parameter Real triAmo=-10
    "Trim amount";
  final parameter Real resAmo=15
    "Respond amount per request above the ignore count";
  final parameter Real maxRes=37
    "Maximum response per time interval";
  final parameter Boolean have_hol=false
    "Hold option is not used";

  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uDevSta
    "Device proved on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput nReq
    "Count of active pressure requests";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput ySet
    "Static pressure setpoint";

  Buildings.Controls.OBC.CDL.Logical.TrueDelay tim(
    final delayTime=delTim + samplePeriod,
    final delayOnInit=true)
    "Reset is active after device-on delay plus one sample period";
  Buildings.Controls.OBC.CDL.Conversions.IntegerToReal intToRea
    "Convert request count";
  Buildings.Controls.OBC.CDL.Discrete.Sampler sampler(
    final samplePeriod=samplePeriod)
    "Sample the request count";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant numIgn(
    final k=numIgnReq)
    "Ignored request count";
  Buildings.Controls.OBC.CDL.Reals.Subtract difReq
    "Requests above the ignore count";
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gaiRes(
    final k=resAmo)
    "Respond amount times extra requests";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conMaxRes(
    final k=maxRes)
    "Maximum response";
  Buildings.Controls.OBC.CDL.Reals.Min minRes
    "Cap the respond amount";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conZer(
    final k=0)
    "Zero";
  Buildings.Controls.OBC.CDL.Reals.Max maxResPos
    "No negative response when requests are at or below the ignore count";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTri(
    final k=triAmo)
    "Trim amount";
  Buildings.Controls.OBC.CDL.Reals.Add addNet
    "Trim plus capped respond";
  Buildings.Controls.OBC.CDL.Reals.Switch swiNet
    "Hold the net change at zero until the delay has elapsed";
  Buildings.Controls.OBC.CDL.Discrete.UnitDelay uniDel(
    final samplePeriod=samplePeriod,
    final y_start=iniSet)
    "Previous setpoint";
  Buildings.Controls.OBC.CDL.Reals.Add addSet
    "Apply the net change";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conMaxSet(
    final k=maxSet)
    "Maximum setpoint";
  Buildings.Controls.OBC.CDL.Reals.Min minSetLim
    "Limit to the maximum setpoint";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conMinSet(
    final k=minSet)
    "Minimum setpoint";
  Buildings.Controls.OBC.CDL.Reals.Max maxSetLim
    "Limit to the minimum setpoint";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conIni(
    final k=iniSet)
    "Initial setpoint";
  Buildings.Controls.OBC.CDL.Logical.Not notDev
    "Device is off";
  Buildings.Controls.OBC.CDL.Reals.Switch swiOff
    "Return to the initial setpoint when the device is off";
  Buildings.Controls.OBC.CDL.Reals.Switch swiAct
    "Use the reset value only after the delay";

equation
  connect(uDevSta, tim.u);
  connect(nReq, intToRea.u);
  connect(intToRea.y, sampler.u);
  connect(sampler.y, difReq.u1);
  connect(numIgn.y, difReq.u2);
  connect(difReq.y, gaiRes.u);
  connect(gaiRes.y, minRes.u1);
  connect(conMaxRes.y, minRes.u2);
  connect(minRes.y, maxResPos.u1);
  connect(conZer.y, maxResPos.u2);
  connect(conTri.y, addNet.u1);
  connect(maxResPos.y, addNet.u2);
  connect(addNet.y, swiNet.u1);
  connect(conZer.y, swiNet.u3);
  connect(tim.y, swiNet.u2);
  connect(uniDel.y, addSet.u1);
  connect(swiNet.y, addSet.u2);
  connect(addSet.y, minSetLim.u1);
  connect(conMaxSet.y, minSetLim.u2);
  connect(minSetLim.y, maxSetLim.u1);
  connect(conMinSet.y, maxSetLim.u2);
  connect(uDevSta, notDev.u);
  connect(conIni.y, swiOff.u1);
  connect(notDev.y, swiOff.u2);
  connect(maxSetLim.y, swiOff.u3);
  connect(swiOff.y, swiAct.u1);
  connect(conIni.y, swiAct.u3);
  connect(tim.y, swiAct.u2);
  connect(swiAct.y, uniDel.u);
  connect(swiAct.y, ySet);
end DuctStaticTrimRespond;
