within AIBenchR2;
block LeadLagPumps
  "Rotating lead/lag pumps with fault failover"
  parameter Real leadInterval=604800
    "Enabled runtime between lead alternations (s)";

  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna "Enable";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau1
    "Pump 1 faulted";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau2
    "Pump 2 faulted";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum1 "Pump 1 command";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum2 "Pump 2 command";

  Buildings.Controls.OBC.CDL.Logical.TimerAccumulating accRun(final t=leadInterval)
    "Accumulate enabled runtime";
  Buildings.Controls.OBC.CDL.Logical.Pre prePas
    "Break the self-reset algebraic loop";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant conFal(final k=false);
  Buildings.Controls.OBC.CDL.Logical.Toggle togLea
    "False = pump 1 lead, true = pump 2 lead";
  Buildings.Controls.OBC.CDL.Logical.Not notLea2
    "Pump 1 is lead";
  Buildings.Controls.OBC.CDL.Logical.Not hea1 "Pump 1 healthy";
  Buildings.Controls.OBC.CDL.Logical.Not hea2 "Pump 2 healthy";

  Buildings.Controls.OBC.CDL.Logical.Or sel1
    "Pump 1 is lead or pump 2 is faulted";
  Buildings.Controls.OBC.CDL.Logical.And run1
    "Pump 1 healthy and selected";
  Buildings.Controls.OBC.CDL.Logical.And cmd1
    "Pump 1 runs only when enabled";

  Buildings.Controls.OBC.CDL.Logical.Or sel2
    "Pump 2 is lead or pump 1 is faulted";
  Buildings.Controls.OBC.CDL.Logical.And run2
    "Pump 2 healthy and selected";
  Buildings.Controls.OBC.CDL.Logical.And cmd2
    "Pump 2 runs only when enabled";
equation
  connect(uEna, accRun.u);
  connect(accRun.passed, prePas.u);
  connect(prePas.y, accRun.reset);
  connect(accRun.passed, togLea.u);
  connect(conFal.y, togLea.clr);

  connect(togLea.y, notLea2.u);
  connect(uFau1, hea1.u);
  connect(uFau2, hea2.u);

  connect(notLea2.y, sel1.u1);
  connect(uFau2, sel1.u2);
  connect(hea1.y, run1.u1);
  connect(sel1.y, run1.u2);
  connect(uEna, cmd1.u1);
  connect(run1.y, cmd1.u2);
  connect(cmd1.y, yPum1);

  connect(togLea.y, sel2.u1);
  connect(uFau1, sel2.u2);
  connect(hea2.y, run2.u1);
  connect(sel2.y, run2.u2);
  connect(uEna, cmd2.u1);
  connect(run2.y, cmd2.u2);
  connect(cmd2.y, yPum2);
end LeadLagPumps;
