within AIBench;
block ChillerStaging2
  "Two-stage chiller staging with part-load timers and minimum hold duration"
  parameter Real plrUp(
    final unit="1")=0.9
    "Part-load ratio threshold above which plant stages up";
  parameter Real plrDn(
    final unit="1")=0.4
    "Part-load ratio threshold below which plant stages down";
  parameter Real tUp(
    final quantity="Time",
    final unit="s")=900
    "Duration uPlr must exceed plrUp to stage up";
  parameter Real tDn(
    final quantity="Time",
    final unit="s")=900
    "Duration uPlr must stay below plrDn to stage down";
  parameter Real tHol(
    final quantity="Time",
    final unit="s")=900
    "Minimum hold time after any stage change";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uPlr(
    final unit="1")
    "Part-load ratio of current stage capacity";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna
    "Chiller plant enable command";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerOutput ySta
    "Active chiller stage (0, 1, or 2)";

  Buildings.Controls.OBC.CDL.Logical.Latch latSta2
    "Latches stage 2 active while enabled";
  Buildings.Controls.OBC.CDL.Logical.Pre preSta2(
    final pre_u_start=false)
    "Breaks algebraic loop for stage 2 state feedback";
  Buildings.Controls.OBC.CDL.Logical.Not notSta2
    "True when not in stage 2";
  Buildings.Controls.OBC.CDL.Logical.And andSta1
    "True when enabled and in stage 1";
  Buildings.Controls.OBC.CDL.Logical.And andSta2
    "True when enabled and in stage 2";

  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold greUp(
    final t=plrUp)
    "True when uPlr exceeds stage-up threshold";
  Buildings.Controls.OBC.CDL.Reals.LessThreshold lesDn(
    final t=plrDn)
    "True when uPlr is below stage-down threshold";
  Buildings.Controls.OBC.CDL.Logical.And andUpCon
    "Stage-up condition active in stage 1";
  Buildings.Controls.OBC.CDL.Logical.And andDnCon
    "Stage-down condition active in stage 2";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay timUp(
    final delayTime=tUp,
    final delayOnInit=true)
    "Stage-up persistence timer";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay timDn(
    final delayTime=tDn,
    final delayOnInit=true)
    "Stage-down persistence timer";

  Buildings.Controls.OBC.CDL.Logical.Change chaSta2(
    final pre_u_start=false)
    "Detects transition between stage 1 and stage 2";
  Buildings.Controls.OBC.CDL.Logical.Edge edgEna(
    final pre_u_start=false)
    "Detects enable rising edge (stage 0 to 1)";
  Buildings.Controls.OBC.CDL.Logical.Or orChg
    "Pulses true on any stage change";
  Buildings.Controls.OBC.CDL.Logical.Not notChg
    "False for one event iteration on stage change to reset hold timer";
  Buildings.Controls.OBC.CDL.Logical.And andHol
    "Hold timer input while enabled and not changing stage";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay timHol(
    final delayTime=tHol,
    final delayOnInit=true)
    "Minimum hold duration after any stage change";

  Buildings.Controls.OBC.CDL.Logical.And andUpTri
    "Stage-up trigger gated by hold timer";
  Buildings.Controls.OBC.CDL.Logical.And andDnTri
    "Stage-down trigger gated by hold timer";
  Buildings.Controls.OBC.CDL.Logical.Not notEna
    "True when plant is disabled";
  Buildings.Controls.OBC.CDL.Logical.Or orClr
    "Clear stage 2 latch when disabled or staging down";

  Buildings.Controls.OBC.CDL.Conversions.BooleanToInteger booToInt(
    final integerTrue=2,
    final integerFalse=1)
    "Map stage 2 latch to integer stage 1 or 2";
  Buildings.Controls.OBC.CDL.Integers.Sources.Constant conOff(
    final k=0)
    "Stage 0 constant when disabled";
  Buildings.Controls.OBC.CDL.Integers.Switch swiSta
    "Select active stage when enabled or 0 when disabled";
equation
  connect(latSta2.y, preSta2.u);
  connect(preSta2.y, notSta2.u);
  connect(uEna, andSta1.u1);
  connect(notSta2.y, andSta1.u2);
  connect(uEna, andSta2.u1);
  connect(preSta2.y, andSta2.u2);

  connect(uPlr, greUp.u);
  connect(uPlr, lesDn.u);
  connect(andSta1.y, andUpCon.u1);
  connect(greUp.y, andUpCon.u2);
  connect(andSta2.y, andDnCon.u1);
  connect(lesDn.y, andDnCon.u2);
  connect(andUpCon.y, timUp.u);
  connect(andDnCon.y, timDn.u);

  connect(preSta2.y, chaSta2.u);
  connect(uEna, edgEna.u);
  connect(chaSta2.y, orChg.u1);
  connect(edgEna.y, orChg.u2);
  connect(orChg.y, notChg.u);
  connect(uEna, andHol.u1);
  connect(notChg.y, andHol.u2);
  connect(andHol.y, timHol.u);

  connect(timUp.y, andUpTri.u1);
  connect(timHol.y, andUpTri.u2);
  connect(andUpTri.y, latSta2.u);

  connect(timDn.y, andDnTri.u1);
  connect(timHol.y, andDnTri.u2);
  connect(uEna, notEna.u);
  connect(notEna.y, orClr.u1);
  connect(andDnTri.y, orClr.u2);
  connect(orClr.y, latSta2.clr);

  connect(latSta2.y, booToInt.u);
  connect(booToInt.y, swiSta.u1);
  connect(uEna, swiSta.u2);
  connect(conOff.y, swiSta.u3);
  connect(swiSta.y, ySta);
end ChillerStaging2;
