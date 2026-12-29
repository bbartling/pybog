within AIBench;
block ChillerStaging2
  "Two-stage chiller staging from part-load ratio"
  parameter Real plrUp=0.9
    "Stage up when the part-load ratio stays above this value";
  parameter Real plrDn=0.4
    "Stage down when the part-load ratio stays below this value";
  parameter Real waitTime=900
    "Persistence and hold time for a stage change (s)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uPlr
    "Part-load ratio of the current stage capacity";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna
    "Plant enable";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerOutput ySta
    "Enabled chiller stage, 0 to 2";

  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold greUp(final t=plrUp)
    "Part-load ratio above the stage-up threshold";
  Buildings.Controls.OBC.CDL.Reals.LessThreshold lesDn(final t=plrDn)
    "Part-load ratio below the stage-down threshold";
  Buildings.Controls.OBC.CDL.Logical.Not notEna
    "Plant disabled";
  Buildings.Controls.OBC.CDL.Logical.Latch sta2
    "True while two chillers are staged on";
  Buildings.Controls.OBC.CDL.Logical.Pre preSta2
    "Break the stage-two feedback loop";
  Buildings.Controls.OBC.CDL.Logical.Not notSta2
    "Currently in stage 1 while enabled";

  Buildings.Controls.OBC.CDL.Logical.And enaHi
    "Enabled and above the stage-up threshold";
  Buildings.Controls.OBC.CDL.Logical.And upCon
    "Stage-up condition while only one chiller is on";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delUp(
    final delayTime=waitTime,
    delayOnInit=true)
    "Part-load ratio above 0.9 for 900 s";
  Buildings.Controls.OBC.CDL.Logical.And enaLo
    "Enabled and below the stage-down threshold";
  Buildings.Controls.OBC.CDL.Logical.And dnCon
    "Stage-down condition while two chillers are on";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delDn(
    final delayTime=waitTime,
    delayOnInit=true)
    "Part-load ratio below 0.4 for 900 s";

  Buildings.Controls.OBC.CDL.Integers.Change staCha
    "Pulse when the stage number changes";
  Buildings.Controls.OBC.CDL.Logical.Latch holLat
    "Hold after a stage change";
  Buildings.Controls.OBC.CDL.Logical.Timer holTim(final t=waitTime)
    "900 s hold timer";
  Buildings.Controls.OBC.CDL.Logical.Pre preHol
    "Break the hold-to-stage discrete loop";
  Buildings.Controls.OBC.CDL.Logical.Pre prePas
    "Break the hold-timer clear loop";
  Buildings.Controls.OBC.CDL.Logical.Not holExp
    "True when the post-change hold has expired";
  Buildings.Controls.OBC.CDL.Logical.And upHol
    "Stage-up delay complete and hold expired";
  Buildings.Controls.OBC.CDL.Logical.And upFir
    "Stage-up command";
  Buildings.Controls.OBC.CDL.Logical.And dnHol
    "Stage-down delay complete and hold expired";
  Buildings.Controls.OBC.CDL.Logical.And dnFir
    "Stage-down command";
  Buildings.Controls.OBC.CDL.Logical.Or clrSta2
    "Clear stage 2 on disable or stage down";

  Buildings.Controls.OBC.CDL.Integers.Sources.Constant n0(final k=0);
  Buildings.Controls.OBC.CDL.Integers.Sources.Constant n1(final k=1);
  Buildings.Controls.OBC.CDL.Integers.Sources.Constant n2(final k=2);
  Buildings.Controls.OBC.CDL.Integers.Switch swi12
    "Stage 2 or stage 1 while enabled";
  Buildings.Controls.OBC.CDL.Integers.Switch swiEna
    "Stage 0 when disabled";
equation
  connect(uPlr, greUp.u);
  connect(uPlr, lesDn.u);
  connect(uEna, notEna.u);
  connect(sta2.y, preSta2.u);
  connect(preSta2.y, notSta2.u);

  connect(uEna, enaHi.u1);
  connect(greUp.y, enaHi.u2);
  connect(enaHi.y, upCon.u1);
  connect(notSta2.y, upCon.u2);
  connect(upCon.y, delUp.u);

  connect(uEna, enaLo.u1);
  connect(lesDn.y, enaLo.u2);
  connect(enaLo.y, dnCon.u1);
  connect(preSta2.y, dnCon.u2);
  connect(dnCon.y, delDn.u);

  connect(swiEna.y, staCha.u);
  connect(staCha.y, holLat.u);
  connect(holTim.passed, prePas.u);
  connect(prePas.y, holLat.clr);
  connect(holLat.y, holTim.u);
  connect(holLat.y, preHol.u);
  connect(preHol.y, holExp.u);

  connect(delUp.y, upHol.u1);
  connect(holExp.y, upHol.u2);
  connect(upHol.y, upFir.u1);
  connect(uEna, upFir.u2);
  connect(delDn.y, dnHol.u1);
  connect(holExp.y, dnHol.u2);
  connect(dnHol.y, dnFir.u1);
  connect(uEna, dnFir.u2);

  connect(upFir.y, sta2.u);
  connect(notEna.y, clrSta2.u1);
  connect(dnFir.y, clrSta2.u2);
  connect(clrSta2.y, sta2.clr);

  connect(n2.y, swi12.u1);
  connect(sta2.y, swi12.u2);
  connect(n1.y, swi12.u3);
  connect(swi12.y, swiEna.u1);
  connect(uEna, swiEna.u2);
  connect(n0.y, swiEna.u3);
  connect(swiEna.y, ySta);
  annotation (Documentation(info="<html>
<p>
The stage is 0 when the plant is disabled and 1 when it is enabled.
The plant stages up after the part-load ratio stays above 0.9 for
900 s and stages down after it stays below 0.4 for 900 s, with a
minimum stage of 1 while enabled. Any stage change starts a 900 s hold.
</p>
</html>"));
end ChillerStaging2;
