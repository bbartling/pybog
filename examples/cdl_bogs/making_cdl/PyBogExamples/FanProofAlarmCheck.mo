within PyBogExamples;
model FanProofAlarmCheck
  "Drive FanProofAlarm through a successful start and a failed start"
  FanProofAlarm seq;
  Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable uFan(
    table=[0,0; 1,1; 5,0; 6,1; 10,1],
    period=10)
    "Fan command";
  Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable uProof(
    table=[0,0; 1.5,1; 5,0; 10,0],
    period=10)
    "Fan proof. The second start never proves.";
equation
  connect(uFan.y[1], seq.uFan);
  connect(uProof.y[1], seq.uProof);
end FanProofAlarmCheck;
