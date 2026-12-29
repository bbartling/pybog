within AIBench;
block PumpMinOnOff
  "Follow the pump request while enforcing minimum on and off times"
  parameter Real minOnTime=300
    "Minimum pump on time (s)";
  parameter Real minOffTime=180
    "Minimum pump off time (s)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uReq
    "Pump run request";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum
    "Pump command";
  Buildings.Controls.OBC.CDL.Logical.TrueFalseHold hol(
    final trueHoldDuration=minOnTime,
    final falseHoldDuration=minOffTime)
    "Hold on for 300 s and off for 180 s";
equation
  connect(uReq, hol.u);
  connect(hol.y, yPum);
  annotation (Documentation(info="<html>
<p>
The pump command follows the request, except that a start is held
for at least 300 s and a stop is held for at least 180 s.
</p>
</html>"));
end PumpMinOnOff;
