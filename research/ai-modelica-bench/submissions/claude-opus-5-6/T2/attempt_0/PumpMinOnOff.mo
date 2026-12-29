within AIBench;
block PumpMinOnOff
  "Pump command that enforces a minimum on time and a minimum off time"
  parameter Real minOnTim(
    final quantity="Time",
    final unit="s")=300
    "Minimum time that the pump stays on";
  parameter Real minOffTim(
    final quantity="Time",
    final unit="s")=180
    "Minimum time that the pump stays off";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uReq
    "True when the pump is requested"
    annotation (Placement(transformation(extent={{-140,-20},{-100,20}})));
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum
    "Pump command"
    annotation (Placement(transformation(extent={{100,-20},{140,20}})));

protected
  Buildings.Controls.OBC.CDL.Logical.TrueFalseHold truFalHol(
    final trueHoldDuration=minOnTim,
    final falseHoldDuration=minOffTim)
    "Hold the command for the minimum on and off times"
    annotation (Placement(transformation(extent={{-10,-10},{10,10}})));

equation
  connect(uReq, truFalHol.u);
  connect(truFalHol.y, yPum);
  annotation (
    defaultComponentName="pumMinOnOff",
    Documentation(info="<html>
<p>
The pump command follows <code>uReq</code>, except that each on period lasts at
least <code>minOnTim</code> and each off period lasts at least
<code>minOffTim</code>. When a hold expires the command takes the current value
of <code>uReq</code>.
</p>
<p>
The state at initial time equals <code>uReq</code> and starts its own hold. A
pump that is off at initial time therefore stays off for
<code>minOffTim</code>, because its earlier off time is not known.
</p>
</html>"));
end PumpMinOnOff;
