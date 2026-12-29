within AIBench;
block LeadLagPumps
  "Lead/lag pump control with weekly runtime alternation and immediate fault failover"
  parameter Real rotTim(
    final quantity="Time",
    final unit="s")=604800
    "Enabled runtime interval between lead pump alternations";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna
    "Pump system enable command";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau1
    "Pump 1 fault status (true if faulted)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau2
    "Pump 2 fault status (true if faulted)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum1
    "Pump 1 run command";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum2
    "Pump 2 run command";

  Buildings.Controls.OBC.CDL.Logical.TimerAccumulating accTim(
    final t=rotTim)
    "Accumulates enabled runtime up to rotation interval";
  Buildings.Controls.OBC.CDL.Logical.Pre prePas(
    final pre_u_start=false)
    "Breaks algebraic loop to self-reset accumulating timer";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant conFal(
    final k=false)
    "Constant false for toggle clear input";
  Buildings.Controls.OBC.CDL.Logical.Toggle togLea
    "Selects lead pump (false = pump 1 lead, true = pump 2 lead)";
  Buildings.Controls.OBC.CDL.Logical.Not notLea2
    "True when pump 1 is selected as lead";
  Buildings.Controls.OBC.CDL.Logical.Not notFau1
    "True when pump 1 is healthy";
  Buildings.Controls.OBC.CDL.Logical.Not notFau2
    "True when pump 2 is healthy";

  Buildings.Controls.OBC.CDL.Logical.Or orSel1
    "Pump 1 selected as lead or taking over from faulted pump 2";
  Buildings.Controls.OBC.CDL.Logical.And andRun1
    "Pump 1 healthy and selected to run";
  Buildings.Controls.OBC.CDL.Logical.And andPum1
    "Final pump 1 run command";

  Buildings.Controls.OBC.CDL.Logical.Or orSel2
    "Pump 2 selected as lead or taking over from faulted pump 1";
  Buildings.Controls.OBC.CDL.Logical.And andRun2
    "Pump 2 healthy and selected to run";
  Buildings.Controls.OBC.CDL.Logical.And andPum2
    "Final pump 2 run command";
equation
  connect(uEna, accTim.u);
  connect(accTim.passed, prePas.u);
  connect(prePas.y, accTim.reset);
  connect(accTim.passed, togLea.u);
  connect(conFal.y, togLea.clr);

  connect(togLea.y, notLea2.u);
  connect(uFau1, notFau1.u);
  connect(uFau2, notFau2.u);

  connect(notLea2.y, orSel1.u1);
  connect(uFau2, orSel1.u2);
  connect(notFau1.y, andRun1.u1);
  connect(orSel1.y, andRun1.u2);
  connect(uEna, andPum1.u1);
  connect(andRun1.y, andPum1.u2);
  connect(andPum1.y, yPum1);

  connect(togLea.y, orSel2.u1);
  connect(uFau1, orSel2.u2);
  connect(notFau2.y, andRun2.u1);
  connect(orSel2.y, andRun2.u2);
  connect(uEna, andPum2.u1);
  connect(andRun2.y, andPum2.u2);
  connect(andPum2.y, yPum2);
end LeadLagPumps;
