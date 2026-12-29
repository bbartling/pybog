within AIBench;
block DuctStaticTrimRespond
  "Trim and respond duct static pressure setpoint"
  parameter Real pIni=125
    "Initial and reset duct static pressure setpoint (Pa)";
  parameter Real pMin=25
    "Minimum duct static pressure setpoint (Pa)";
  parameter Real pMax=375
    "Maximum duct static pressure setpoint (Pa)";
  parameter Real delayTime=600
    "Delay after fan proof before trim and respond starts (s)";
  parameter Real samplePeriod=120
    "Trim and respond time step (s)";
  parameter Integer nIgn=2
    "Number of ignored zone pressure requests";
  parameter Real trimAmount=12
    "Trim amount when requests are at or below the ignore count (Pa)";
  parameter Real respondAmount=15
    "Respond amount per request above the ignore count (Pa)";
  parameter Real maxRespond=32
    "Maximum respond increase in one time step (Pa)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uDevSta
    "Fan proven on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput nReq
    "Zone pressure requests";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput ySet(unit="Pa")
    "Duct static pressure setpoint";

  Buildings.Controls.OBC.CDL.Logical.TrueDelay fanDel(
    final delayTime=delayTime,
    delayOnInit=true)
    "Wait 600 s after fan proof before updates are allowed";
  Buildings.Controls.OBC.CDL.Logical.Sources.SampleTrigger samTri(
    final period=samplePeriod)
    "120 s sample clock";
  Buildings.Controls.OBC.CDL.Logical.Edge clkEdg
    "Rising edge of the sample clock";
  Buildings.Controls.OBC.CDL.Logical.And perUpd
    "Periodic update after the start delay";
  Buildings.Controls.OBC.CDL.Logical.FallingEdge fanOff
    "Fan proof lost";
  Buildings.Controls.OBC.CDL.Logical.Or tri
    "Sample the next setpoint, including reset when the fan stops";

  Buildings.Controls.OBC.CDL.Conversions.IntegerToReal reqRea
    "Requests as a real signal";
  Buildings.Controls.OBC.CDL.Integers.Sources.Constant ignInt(final k=nIgn)
    "Ignore count";
  Buildings.Controls.OBC.CDL.Conversions.IntegerToReal ignCnt
    "Ignore count as a real value";
  Buildings.Controls.OBC.CDL.Reals.Subtract nExc
    "Requests above the ignore count";
  Buildings.Controls.OBC.CDL.Integers.GreaterThreshold greIgn(final t=nIgn)
    "Respond when requests exceed the ignore count";
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gaiRes(final k=respondAmount)
    "Respond 15 Pa per extra request";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant maxRes(final k=maxRespond);
  Buildings.Controls.OBC.CDL.Reals.Min capRes
    "Cap the respond increase at 32 Pa";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant triAmt(final k=-trimAmount)
    "Trim by 12 Pa";
  Buildings.Controls.OBC.CDL.Reals.Switch swiDel
    "Respond or trim";

  Buildings.Controls.OBC.CDL.Discrete.UnitDelay preSet(
    final samplePeriod=samplePeriod,
    final y_start=pIni)
    "Previous sampled setpoint, breaking the sampler feedback loop";
  Buildings.Controls.OBC.CDL.Reals.Add addSet
    "Apply the trim or respond increment";
  Buildings.Controls.OBC.CDL.Reals.Limiter limSet(
    final uMin=pMin,
    final uMax=pMax)
    "Keep the setpoint between 25 Pa and 375 Pa";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant iniSet(final k=pIni);
  Buildings.Controls.OBC.CDL.Reals.Switch swiNex
    "Next sampled setpoint, or the initial value before the delay";
  Buildings.Controls.OBC.CDL.Discrete.TriggeredSampler samSet(final y_start=pIni)
    "Held duct static pressure setpoint";
  Buildings.Controls.OBC.CDL.Logical.And outEna
    "Show the running setpoint only after the start delay";
  Buildings.Controls.OBC.CDL.Reals.Switch swiOut
    "Reset to the initial setpoint unless the fan is proven and the delay has passed";
equation
  connect(uDevSta, fanDel.u);
  connect(samTri.y, clkEdg.u);
  connect(clkEdg.y, perUpd.u1);
  connect(fanDel.y, perUpd.u2);
  connect(uDevSta, fanOff.u);
  connect(perUpd.y, tri.u1);
  connect(fanOff.y, tri.u2);

  connect(nReq, reqRea.u);
  connect(ignInt.y, ignCnt.u);
  connect(reqRea.y, nExc.u1);
  connect(ignCnt.y, nExc.u2);
  connect(nReq, greIgn.u);
  connect(nExc.y, gaiRes.u);
  connect(gaiRes.y, capRes.u1);
  connect(maxRes.y, capRes.u2);
  connect(capRes.y, swiDel.u1);
  connect(greIgn.y, swiDel.u2);
  connect(triAmt.y, swiDel.u3);

  connect(preSet.y, addSet.u1);
  connect(swiDel.y, addSet.u2);
  connect(addSet.y, limSet.u);
  connect(limSet.y, swiNex.u1);
  connect(fanDel.y, swiNex.u2);
  connect(iniSet.y, swiNex.u3);
  connect(swiNex.y, samSet.u);
  connect(tri.y, samSet.trigger);
  connect(samSet.y, preSet.u);

  connect(uDevSta, outEna.u1);
  connect(fanDel.y, outEna.u2);
  connect(samSet.y, swiOut.u1);
  connect(outEna.y, swiOut.u2);
  connect(iniSet.y, swiOut.u3);
  connect(swiOut.y, ySet);
  annotation (Documentation(info="<html>
<p>
While the fan is proven on, the duct static pressure setpoint starts
at 125 Pa. After 600 s, the setpoint is updated on a 120 s clock: it
trims down 12 Pa when there are two or fewer zone pressure requests,
and otherwise responds up 15 Pa per extra request, limited to 32 Pa
per step. The setpoint is held between 25 Pa and 375 Pa and returns
to 125 Pa when the fan is not proven.
</p>
</html>"));
end DuctStaticTrimRespond;
