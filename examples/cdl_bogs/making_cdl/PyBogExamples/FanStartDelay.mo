within PyBogExamples;
block FanStartDelay
  "Hold the fan command off until the start request has stayed true"
  parameter Real delayTime=2
    "Seconds the start request must stay true before the fan command turns on";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uStart
    "Fan start request";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yFan
    "Fan command";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delay(final delayTime=delayTime)
    "On delay. A false request turns the command off immediately";
equation
  connect(uStart, delay.u);
  connect(delay.y, yFan);
end FanStartDelay;
