within AIBenchR2;
block DuctStaticTrimRespond
  "Duct static pressure trim-and-respond using CDL elementary blocks"
  parameter Real iniSet(
    final quantity="PressureDifference",
    final unit="Pa")=120
    "Initial setpoint";
  parameter Real minSet(
    final quantity="PressureDifference",
    final unit="Pa")=37
    "Minimum setpoint";
  parameter Real maxSet(
    final quantity="PressureDifference",
    final unit="Pa")=370
    "Maximum setpoint";
  parameter Real delTim(
    final quantity="Time",
    final unit="s")=300
    "Delay after device proven on";
  parameter Real samplePeriod(
    final quantity="Time",
    final unit="s")=120
    "Sample period of the reset";
  parameter Integer numIgnReq=2
    "Number of ignored requests";
  parameter Real triAmo(
    final quantity="PressureDifference",
    final unit="Pa")=-10
    "Trim amount";
  parameter Real resAmo(
    final quantity="PressureDifference",
    final unit="Pa")=15
    "Respond amount";
  parameter Real maxRes(
    final quantity="PressureDifference",
    final unit="Pa")=37
    "Maximum response per sample";
  parameter Boolean have_hol=false
    "Hold option (unused when false)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uDevSta
    "Device proved on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput nReq
    "Number of active pressure requests";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput ySet(
    final quantity="PressureDifference",
    final unit="Pa")
    "Static pressure setpoint";

protected
  Buildings.Controls.OBC.CDL.Logical.TrueDelay tim(
    final delayTime=delTim + samplePeriod,
    final delayOnInit=true)
    "Active after device on plus delay plus one sample";
  Buildings.Controls.OBC.CDL.Conversions.IntegerToReal intToRea
    "Convert request count";
  Buildings.Controls.OBC.CDL.Discrete.Sampler sampler(
    final samplePeriod=samplePeriod)
    "Sample requests";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant numIgnReqCon(
    final k=numIgnReq)
    "Ignored requests";
  Buildings.Controls.OBC.CDL.Reals.Subtract difReqIgnReq
    "Requests above ignored";
  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold greThr(
    final t=0)
    "More requests than ignored";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant triAmoCon(
    final k=triAmo)
    "Trim amount";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant resAmoCon(
    final k=resAmo)
    "Respond amount";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant maxResCon(
    final k=maxRes)
    "Max respond";
  Buildings.Controls.OBC.CDL.Reals.Abs absRes
    "Absolute respond amount";
  Buildings.Controls.OBC.CDL.Reals.Abs absMax
    "Absolute max respond";
  Buildings.Controls.OBC.CDL.Reals.Multiply pro
    "Excess requests times |resAmo|";
  Buildings.Controls.OBC.CDL.Reals.Min minInp
    "Cap response magnitude";
  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold greThr1(
    final t=0)
    "Respond amount positive";
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gai(
    final k=-1)
    "Negative response";
  Buildings.Controls.OBC.CDL.Reals.Switch swi3
    "Signed capped response";
  Buildings.Controls.OBC.CDL.Reals.Add add2
    "Trim plus respond";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant zerTri(
    final k=0)
    "Zero change before delay";
  Buildings.Controls.OBC.CDL.Reals.Switch swi1
    "Trim only after delay, else zero";
  Buildings.Controls.OBC.CDL.Logical.And and2
    "Delay elapsed and requests exceed ignore";
  Buildings.Controls.OBC.CDL.Reals.Switch netRes
    "Net change this sample";
  Buildings.Controls.OBC.CDL.Discrete.UnitDelay uniDel(
    final samplePeriod=samplePeriod,
    final y_start=iniSet)
    "Previous setpoint";
  Buildings.Controls.OBC.CDL.Reals.Add add1
    "Apply net change";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant maxSetCon(
    final k=maxSet)
    "Maximum setpoint";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant minSetCon(
    final k=minSet)
    "Minimum setpoint";
  Buildings.Controls.OBC.CDL.Reals.Min min1
    "Cap at maximum";
  Buildings.Controls.OBC.CDL.Reals.Max maxInp
    "Floor at minimum";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant iniSetCon(
    final k=iniSet)
    "Initial setpoint";
  Buildings.Controls.OBC.CDL.Logical.Not not1
    "Device off";
  Buildings.Controls.OBC.CDL.Reals.Switch swi2
    "Initial when device off";
  Buildings.Controls.OBC.CDL.Reals.Switch swi
    "Initial until delay elapsed";

equation
  connect(nReq, intToRea.u);
  connect(intToRea.y, sampler.u);
  connect(sampler.y, difReqIgnReq.u1);
  connect(numIgnReqCon.y, difReqIgnReq.u2);
  connect(difReqIgnReq.y, greThr.u);
  connect(difReqIgnReq.y, pro.u1);
  connect(resAmoCon.y, absRes.u);
  connect(absRes.y, pro.u2);
  connect(pro.y, minInp.u1);
  connect(maxResCon.y, absMax.u);
  connect(absMax.y, minInp.u2);
  connect(minInp.y, swi3.u1);
  connect(minInp.y, gai.u);
  connect(gai.y, swi3.u3);
  connect(resAmoCon.y, greThr1.u);
  connect(greThr1.y, swi3.u2);
  connect(triAmoCon.y, add2.u1);
  connect(swi3.y, add2.u2);
  connect(add2.y, netRes.u1);
  connect(triAmoCon.y, swi1.u1);
  connect(zerTri.y, swi1.u3);
  connect(uDevSta, tim.u);
  connect(tim.y, swi1.u2);
  connect(tim.y, and2.u1);
  connect(greThr.y, and2.u2);
  connect(and2.y, netRes.u2);
  connect(swi1.y, netRes.u3);
  connect(uniDel.y, add1.u1);
  connect(netRes.y, add1.u2);
  connect(add1.y, min1.u1);
  connect(maxSetCon.y, min1.u2);
  connect(min1.y, maxInp.u1);
  connect(minSetCon.y, maxInp.u2);
  connect(uDevSta, not1.u);
  connect(iniSetCon.y, swi2.u1);
  connect(not1.y, swi2.u2);
  connect(maxInp.y, swi2.u3);
  connect(swi2.y, uniDel.u);
  connect(swi2.y, swi.u1);
  connect(tim.y, swi.u2);
  connect(iniSetCon.y, swi.u3);
  connect(swi.y, ySet);
end DuctStaticTrimRespond;
