within AIBench;
block PumpMinOnOff
  "Follow pump request while enforcing minimum on time and minimum off time"
  parameter Real minOnTim(
    final quantity="Time",
    final unit="s")=300
    "Minimum pump on time";
  parameter Real minOffTim(
    final quantity="Time",
    final unit="s")=180
    "Minimum pump off time";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uReq
    "Pump run request";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum
    "Pump command with minimum on/off enforcement";
  Buildings.Controls.OBC.CDL.Logical.TrueFalseHold truFalHol(
    final trueHoldDuration=minOnTim,
    final falseHoldDuration=minOffTim)
    "Hold pump on for minOnTim and off for minOffTim";
equation
  connect(uReq, truFalHol.u);
  connect(truFalHol.y, yPum);
end PumpMinOnOff;
