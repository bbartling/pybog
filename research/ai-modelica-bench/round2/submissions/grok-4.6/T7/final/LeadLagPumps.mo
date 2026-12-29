within AIBenchR2;
block LeadLagPumps
  "Rotating lead/lag of two pumps with fault switchover"
  parameter Real leadInterval=604800
    "Enabled runtime after which the lead pump alternates";

  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna
    "Pumps enabled";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau1
    "Pump 1 faulted";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau2
    "Pump 2 faulted";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum1
    "Pump 1 command";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum2
    "Pump 2 command";

  Buildings.Controls.OBC.CDL.Logical.TimerAccumulating timAcc(
    final t=leadInterval)
    "Enabled runtime since the last alternation";
  Buildings.Controls.OBC.CDL.Logical.Pre preRes
    "Reset the runtime once the interval has been counted";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant conFal(
    final k=false)
    "Lead selection is never cleared by this input";
  Buildings.Controls.OBC.CDL.Logical.Toggle togLea
    "True when pump 2 is the lead pump";
  Buildings.Controls.OBC.CDL.Logical.Not lea1
    "True when pump 1 is the lead pump";
  Buildings.Controls.OBC.CDL.Logical.Not hea1
    "Pump 1 is healthy";
  Buildings.Controls.OBC.CDL.Logical.Not hea2
    "Pump 2 is healthy";
  Buildings.Controls.OBC.CDL.Logical.Or sel1
    "Pump 1 is lead or replaces a faulted pump 2";
  Buildings.Controls.OBC.CDL.Logical.Or sel2
    "Pump 2 is lead or replaces a faulted pump 1";
  Buildings.Controls.OBC.CDL.Logical.And ava1
    "Pump 1 is enabled and healthy";
  Buildings.Controls.OBC.CDL.Logical.And ava2
    "Pump 2 is enabled and healthy";
  Buildings.Controls.OBC.CDL.Logical.And run1
    "Pump 1 command";
  Buildings.Controls.OBC.CDL.Logical.And run2
    "Pump 2 command";

equation
  connect(uEna, timAcc.u);
  connect(timAcc.passed, preRes.u);
  connect(preRes.y, timAcc.reset);
  connect(timAcc.passed, togLea.u);
  connect(conFal.y, togLea.clr);
  connect(togLea.y, lea1.u);
  connect(uFau1, hea1.u);
  connect(uFau2, hea2.u);
  connect(lea1.y, sel1.u1);
  connect(uFau2, sel1.u2);
  connect(togLea.y, sel2.u1);
  connect(uFau1, sel2.u2);
  connect(uEna, ava1.u1);
  connect(hea1.y, ava1.u2);
  connect(uEna, ava2.u1);
  connect(hea2.y, ava2.u2);
  connect(sel1.y, run1.u1);
  connect(ava1.y, run1.u2);
  connect(sel2.y, run2.u1);
  connect(ava2.y, run2.u2);
  connect(run1.y, yPum1);
  connect(run2.y, yPum2);
end LeadLagPumps;
