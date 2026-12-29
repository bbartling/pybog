within AIBenchR2;
block LeadLagPumps
  "Novel task: hand-checked CDL reference (not an ASHRAE G36 library block)"
  parameter Real leadInterval(
    min=1,
    final unit="s")=604800 "Enabled-time cadence before alternating lead (7 d)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna "Run pumps";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau1 "Pump 1 faulted";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFau2 "Pump 2 faulted";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum1 "Pump 1 command";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yPum2 "Pump 2 command";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant noReset(final k=false);
  Buildings.Controls.OBC.CDL.Logical.TimerAccumulating runTim;
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant kInterval(final k=leadInterval);
  Buildings.Controls.OBC.CDL.Reals.Divide phase;
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant kTwo(final k=2);
  Buildings.Controls.OBC.CDL.Reals.Modulo mod2;
  Buildings.Controls.OBC.CDL.Reals.LessThreshold lessOne(final t=1);
  Buildings.Controls.OBC.CDL.Logical.Not nf1;
  Buildings.Controls.OBC.CDL.Logical.Not nf2;
  Buildings.Controls.OBC.CDL.Logical.And onlyPum1;
  Buildings.Controls.OBC.CDL.Logical.And bothHealthy;
  Buildings.Controls.OBC.CDL.Logical.And wantLead1;
  Buildings.Controls.OBC.CDL.Logical.Or selectPum1;
  Buildings.Controls.OBC.CDL.Logical.MultiAnd runPum1(final nin=3);
  Buildings.Controls.OBC.CDL.Logical.MultiAnd runPum2(final nin=3);
  Buildings.Controls.OBC.CDL.Logical.Not notSel;
equation
  connect(uEna, runTim.u);
  connect(noReset.y, runTim.reset);
  connect(runTim.y, phase.u1);
  connect(kInterval.y, phase.u2);
  connect(phase.y, mod2.u1);
  connect(kTwo.y, mod2.u2);
  connect(mod2.y, lessOne.u);
  connect(uFau1, nf1.u);
  connect(uFau2, nf2.u);
  connect(nf1.y, onlyPum1.u1);
  connect(uFau2, onlyPum1.u2);
  connect(nf1.y, bothHealthy.u1);
  connect(nf2.y, bothHealthy.u2);
  connect(bothHealthy.y, wantLead1.u1);
  connect(lessOne.y, wantLead1.u2);
  connect(onlyPum1.y, selectPum1.u1);
  connect(wantLead1.y, selectPum1.u2);
  connect(uEna, runPum1.u[1]);
  connect(nf1.y, runPum1.u[2]);
  connect(selectPum1.y, runPum1.u[3]);
  connect(selectPum1.y, notSel.u);
  connect(uEna, runPum2.u[1]);
  connect(nf2.y, runPum2.u[2]);
  connect(notSel.y, runPum2.u[3]);
  connect(runPum1.y, yPum1);
  connect(runPum2.y, yPum2);
end LeadLagPumps;