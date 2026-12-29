within AIBenchR2;
block EconomizerDamperEnable
  "Multi-zone VAV economizer enable/disable, temperature-only"
  final parameter Boolean use_enthalpy=false
    "Outdoor air enthalpy is not evaluated";
  final parameter Real delTOutHis=1
    "Temperature hysteresis width";
  final parameter Real retDamFulOpeTim=180
    "Time to hold the return damper fully open after disable";
  final parameter Real disDel=15
    "Delay before closing the outdoor air damper after disable";
  final parameter Real truFalHolTim=600
    "Minimum time between outdoor-air enable and disable changes";

  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut
    "Outdoor air temperature";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOutCut
    "Outdoor air high-limit cutoff";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOutDam_min
    "Minimum outdoor air damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOutDam_max
    "Maximum outdoor air damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDam_min
    "Minimum return air damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDam_max
    "Maximum return air damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDamPhy_max
    "Physical maximum return air damper position";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput u1SupFan
    "Supply fan proved on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput uFreProSta
    "Freeze protection stage";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yOutDam_max
    "Maximum outdoor air damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yRetDam_min
    "Minimum return air damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yRetDam_max
    "Maximum return air damper position";

  Buildings.Controls.OBC.CDL.Reals.Subtract subT
    "Outdoor air temperature minus cutoff";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysT(
    final uLow=-delTOutHis,
    final uHigh=0)
    "True when outdoor air is above the high limit";
  Buildings.Controls.OBC.CDL.Logical.Not notHig
    "Outdoor air is below the high limit";
  Buildings.Controls.OBC.CDL.Logical.TrueFalseHold truFalHol(
    final trueHoldDuration=truFalHolTim)
    "Do not enable or disable on outdoor air within 10 minutes of a change";
  Buildings.Controls.OBC.CDL.Integers.Sources.Constant conSta0(
    final k=0)
    "Freeze protection stage 0";
  Buildings.Controls.OBC.CDL.Integers.Equal intEqu
    "Freeze protection is disabled";
  Buildings.Controls.OBC.CDL.Logical.And andFan
    "Outdoor-air enable and supply fan on";
  Buildings.Controls.OBC.CDL.Logical.And andEna
    "Economizer enable";
  Buildings.Controls.OBC.CDL.Logical.Not notEna
    "Economizer is disabled";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delOutDam(
    final delayTime=disDel)
    "Delay before closing the outdoor air damper";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delRetDam(
    final delayTime=retDamFulOpeTim)
    "Time the return damper stays fully open after disable";
  Buildings.Controls.OBC.CDL.Logical.Not notRetDel
    "Return-damper full-open delay has not elapsed";
  Buildings.Controls.OBC.CDL.Logical.And andRetHol
    "Hold the return damper fully open";
  Buildings.Controls.OBC.CDL.Reals.Switch swiOutDam
    "Close the outdoor air damper to minimum after the disable delay";
  Buildings.Controls.OBC.CDL.Reals.Switch swiRetMin
    "Return damper min: physical maximum while held open, else enabled or locked";
  Buildings.Controls.OBC.CDL.Reals.Switch swiRetMax
    "Return damper max: physical maximum while held open, else modulation max";
  Buildings.Controls.OBC.CDL.Reals.Switch swiRetMinDis
    "When disabled after the hold, lock the return damper at uRetDam_max";

equation
  connect(TOut, subT.u1);
  connect(TOutCut, subT.u2);
  connect(subT.y, hysT.u);
  connect(hysT.y, notHig.u);
  connect(notHig.y, truFalHol.u);
  connect(truFalHol.y, andFan.u1);
  connect(u1SupFan, andFan.u2);
  connect(uFreProSta, intEqu.u1);
  connect(conSta0.y, intEqu.u2);
  connect(andFan.y, andEna.u1);
  connect(intEqu.y, andEna.u2);
  connect(andEna.y, notEna.u);
  connect(notEna.y, delOutDam.u);
  connect(notEna.y, delRetDam.u);
  connect(delRetDam.y, notRetDel.u);
  connect(notEna.y, andRetHol.u1);
  connect(notRetDel.y, andRetHol.u2);
  connect(uOutDam_min, swiOutDam.u1);
  connect(delOutDam.y, swiOutDam.u2);
  connect(uOutDam_max, swiOutDam.u3);
  connect(swiOutDam.y, yOutDam_max);
  connect(uRetDam_max, swiRetMinDis.u1);
  connect(notEna.y, swiRetMinDis.u2);
  connect(uRetDam_min, swiRetMinDis.u3);
  connect(uRetDamPhy_max, swiRetMin.u1);
  connect(andRetHol.y, swiRetMin.u2);
  connect(swiRetMinDis.y, swiRetMin.u3);
  connect(swiRetMin.y, yRetDam_min);
  connect(uRetDamPhy_max, swiRetMax.u1);
  connect(andRetHol.y, swiRetMax.u2);
  connect(uRetDam_max, swiRetMax.u3);
  connect(swiRetMax.y, yRetDam_max);
end EconomizerDamperEnable;
