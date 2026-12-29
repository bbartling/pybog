within AIBenchR2;
block EconomizerDamperEnable
  "Multi-zone VAV economizer enable with damper limit sequencing"
  final parameter Boolean use_enthalpy=false
    "Temperature-only high-limit mode";
  final parameter Real delTOutHis=1 "Outdoor temperature hysteresis (K)";
  final parameter Real retDamFulOpeTim=180
    "Time to keep the return damper fully open after disable (s)";
  final parameter Real disDel=15
    "Delay before closing the outdoor damper after disable (s)";
  final parameter Real holTim=600
    "Minimum enable/disable hold from outdoor conditions (s)";

  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut "Outdoor air temperature (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOutCut
    "Outdoor air temperature high-limit cutoff (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOutDam_min
    "Minimum outdoor damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOutDam_max
    "Maximum outdoor damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDam_min
    "Minimum return damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDam_max
    "Maximum return damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDamPhy_max
    "Physical maximum return damper position";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput u1SupFan
    "Supply fan proven on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput uFreProSta
    "Freeze protection stage (0 = disabled)";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yOutDam_max
    "Maximum outdoor damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yRetDam_min
    "Minimum return damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yRetDam_max
    "Maximum return damper position";

  Buildings.Controls.OBC.CDL.Reals.Subtract subT
    "Outdoor temperature minus cutoff";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysT(
    final uLow=-delTOutHis,
    final uHigh=0)
    "True when outdoor air is above the high limit";
  Buildings.Controls.OBC.CDL.Logical.Not notHot
    "True when outdoor conditions allow the economizer";
  Buildings.Controls.OBC.CDL.Logical.TrueFalseHold holOut(
    final trueHoldDuration=holTim,
    final falseHoldDuration=holTim)
    "Hold outdoor enable/disable for 10 minutes";
  Buildings.Controls.OBC.CDL.Integers.Sources.Constant conSta0(final k=0);
  Buildings.Controls.OBC.CDL.Integers.Equal freOff
    "True when freeze protection is stage 0";
  Buildings.Controls.OBC.CDL.Logical.And andFan
    "Outdoor enable and supply fan on";
  Buildings.Controls.OBC.CDL.Logical.And andEna
    "Economizer enabled";
  Buildings.Controls.OBC.CDL.Logical.Not notEna
    "Economizer disabled";

  Buildings.Controls.OBC.CDL.Logical.TrueDelay delOut(final delayTime=disDel)
    "Delay outdoor damper close after disable";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delRet(final delayTime=retDamFulOpeTim)
    "Hold return damper fully open after disable";
  Buildings.Controls.OBC.CDL.Logical.Not notRetHol
    "True after the return-damper hold expires";
  Buildings.Controls.OBC.CDL.Logical.And andRetHol
    "Disabled and still in the return-damper hold";

  Buildings.Controls.OBC.CDL.Reals.Switch swiOut
    "Outdoor damper max: min after disable delay, else max";
  Buildings.Controls.OBC.CDL.Reals.Switch swiRetMax
    "Return damper max: physical max during hold, else max";
  Buildings.Controls.OBC.CDL.Reals.Switch swiRetMinEna
    "Return damper min while enabled or after hold";
  Buildings.Controls.OBC.CDL.Reals.Switch swiRetMin
    "Return damper min: physical max during hold";
equation
  connect(TOut, subT.u1);
  connect(TOutCut, subT.u2);
  connect(subT.y, hysT.u);
  connect(hysT.y, notHot.u);
  connect(notHot.y, holOut.u);
  connect(uFreProSta, freOff.u1);
  connect(conSta0.y, freOff.u2);
  connect(holOut.y, andFan.u1);
  connect(u1SupFan, andFan.u2);
  connect(andFan.y, andEna.u1);
  connect(freOff.y, andEna.u2);
  connect(andEna.y, notEna.u);

  connect(notEna.y, delOut.u);
  connect(notEna.y, delRet.u);
  connect(delRet.y, notRetHol.u);
  connect(notEna.y, andRetHol.u1);
  connect(notRetHol.y, andRetHol.u2);

  connect(uOutDam_min, swiOut.u1);
  connect(delOut.y, swiOut.u2);
  connect(uOutDam_max, swiOut.u3);
  connect(swiOut.y, yOutDam_max);

  connect(uRetDamPhy_max, swiRetMax.u1);
  connect(andRetHol.y, swiRetMax.u2);
  connect(uRetDam_max, swiRetMax.u3);
  connect(swiRetMax.y, yRetDam_max);

  connect(uRetDam_min, swiRetMinEna.u1);
  connect(andEna.y, swiRetMinEna.u2);
  connect(uRetDam_max, swiRetMinEna.u3);
  connect(uRetDamPhy_max, swiRetMin.u1);
  connect(andRetHol.y, swiRetMin.u2);
  connect(swiRetMinEna.y, swiRetMin.u3);
  connect(swiRetMin.y, yRetDam_min);
end EconomizerDamperEnable;
