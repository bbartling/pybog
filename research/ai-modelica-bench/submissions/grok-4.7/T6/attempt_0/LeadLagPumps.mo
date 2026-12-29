within AIBench;
block LeadLagPumps
  "Lead/lag pump selection with weekly alternation and fault switchover"
  parameter Real rotateTime=604800
    "Enabled runtime between lead-pump alternations (s)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna
    "Pump plant enable";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau1
    "Pump 1 fault";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau2
    "Pump 2 fault";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum1
    "Pump 1 command";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum2
    "Pump 2 command";

  Buildings.Controls.OBC.CDL.Logical.Sources.Constant fal(final k=false)
    "Unused clear input held false";
  Buildings.Controls.OBC.CDL.Logical.TimerAccumulating runTim(final t=rotateTime)
    "Enabled runtime since the last lead change";
  Buildings.Controls.OBC.CDL.Logical.Edge altEdg
    "Pulse when the rotation interval has elapsed";
  Buildings.Controls.OBC.CDL.Logical.Pre preAlt
    "Break the timer-reset loop";
  Buildings.Controls.OBC.CDL.Logical.Toggle leaTog
    "False selects pump 1 as lead, true selects pump 2";
  Buildings.Controls.OBC.CDL.Logical.Not lea1
    "Pump 1 is the lead pump";
  Buildings.Controls.OBC.CDL.Logical.Not hea1
    "Pump 1 is healthy";
  Buildings.Controls.OBC.CDL.Logical.Not hea2
    "Pump 2 is healthy";
  Buildings.Controls.OBC.CDL.Logical.Or lea1OrFau2
    "Pump 1 may run as lead, or as lag if pump 2 is faulted";
  Buildings.Controls.OBC.CDL.Logical.Or lea2OrFau1
    "Pump 2 may run as lead, or as lag if pump 1 is faulted";
  Buildings.Controls.OBC.CDL.Logical.And enaHea1
    "Enabled and pump 1 healthy";
  Buildings.Controls.OBC.CDL.Logical.And enaHea2
    "Enabled and pump 2 healthy";
  Buildings.Controls.OBC.CDL.Logical.And run1
    "Pump 1 command";
  Buildings.Controls.OBC.CDL.Logical.And run2
    "Pump 2 command";
equation
  connect(uEna, runTim.u);
  connect(runTim.passed, altEdg.u);
  connect(altEdg.y, preAlt.u);
  connect(preAlt.y, runTim.reset);
  connect(altEdg.y, leaTog.u);
  connect(fal.y, leaTog.clr);
  connect(leaTog.y, lea1.u);
  connect(uFau1, hea1.u);
  connect(uFau2, hea2.u);

  connect(lea1.y, lea1OrFau2.u1);
  connect(uFau2, lea1OrFau2.u2);
  connect(leaTog.y, lea2OrFau1.u1);
  connect(uFau1, lea2OrFau1.u2);

  connect(uEna, enaHea1.u1);
  connect(hea1.y, enaHea1.u2);
  connect(uEna, enaHea2.u1);
  connect(hea2.y, enaHea2.u2);
  connect(enaHea1.y, run1.u1);
  connect(lea1OrFau2.y, run1.u2);
  connect(enaHea2.y, run2.u1);
  connect(lea2OrFau1.y, run2.u2);
  connect(run1.y, yPum1);
  connect(run2.y, yPum2);
  annotation (Documentation(info="<html>
<p>
When enabled, exactly one healthy pump runs. Pump 1 is the initial
lead. The lead alternates after 604800 s of enabled runtime. If the
lead pump faults, the other healthy pump starts immediately. If both
pumps are faulted, both commands are false.
</p>
</html>"));
end LeadLagPumps;
