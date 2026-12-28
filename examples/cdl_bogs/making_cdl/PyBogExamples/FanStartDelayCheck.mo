within PyBogExamples;
model FanStartDelayCheck
  "Drive FanStartDelay through a delayed start and an immediate stop"
  FanStartDelay seq;
  Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable uStart(
    table=[0,0; 1,1; 4,0; 6,0],
    period=6)
    "Fan start request";
equation
  connect(uStart.y[1], seq.uStart);
end FanStartDelayCheck;
