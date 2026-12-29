within AIBench;
block PumpMinOnOff "T2 pump command with minimum on/off times"
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uReq "Pump request";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum "Pump command";
  Buildings.Controls.OBC.CDL.Logical.TrueFalseHold hold(
    final trueHoldDuration=300,
    final falseHoldDuration=180)
    "Minimum on 300 s, minimum off 180 s (terminal unit fan/pump pattern)";
equation
  connect(uReq, hold.u);
  connect(hold.y, yPum);
end PumpMinOnOff;