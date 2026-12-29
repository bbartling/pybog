within PyBogExamples;
block FanProofAlarm
  "Simulation-only fan proof. Logical.Proof has no stock Niagara mapping."
  parameter Real debounce=0
    "Seconds the inputs must stay unchanged before they are treated as valid";
  parameter Real feedbackDelay=2
    "Seconds after a command change before command and feedback are compared";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFan
    "Fan command";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uProof
    "Fan proof feedback";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yFailOff
    "True when the fan was commanded on and proof stayed off";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yFailOn
    "True when the fan was commanded off and proof stayed on";
  Buildings.Controls.OBC.CDL.Logical.Proof proof(
    final debounce=debounce,
    final feedbackDelay=feedbackDelay)
    "Command and feedback comparison";
equation
  connect(uFan, proof.u_s);
  connect(uProof, proof.u_m);
  connect(proof.yLocFal, yFailOff);
  connect(proof.yLocTru, yFailOn);
end FanProofAlarm;
