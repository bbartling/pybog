within AIBenchR2;
block EconomizerDamperEnable
  "Multi-zone VAV economizer enable with damper limit sequencing"
  parameter Boolean use_enthalpy=false
    "Evaluate outdoor air enthalpy in addition to temperature";
  parameter Real delTOutHis(
    final quantity="TemperatureDifference",
    final unit="K")=1
    "Outdoor air temperature hysteresis width";
  parameter Real retDamFulOpeTim(
    final quantity="Time",
    final unit="s")=180
    "Time to hold return damper fully open after disable";
  parameter Real disDel(
    final quantity="Time",
    final unit="s")=15
    "Delay before closing outdoor damper after disable";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Outdoor air temperature";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOutCut(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Outdoor air high-limit cutoff";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOutDam_min(
    final unit="1")
    "Minimum outdoor damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOutDam_max(
    final unit="1")
    "Maximum outdoor damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDam_min(
    final unit="1")
    "Minimum return damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDam_max(
    final unit="1")
    "Maximum return damper position";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDamPhy_max(
    final unit="1")
    "Physical maximum return damper position";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput u1SupFan
    "Supply fan proven on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput uFreProSta
    "Freeze protection stage (0 = disabled)";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yOutDam_max(
    final unit="1")
    "Maximum outdoor damper command";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yRetDam_min(
    final unit="1")
    "Minimum return damper command";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yRetDam_max(
    final unit="1")
    "Maximum return damper command";

protected
  final parameter Real TOutHigLimCutHig=0
    "Hysteresis high limit";
  final parameter Real TOutHigLimCutLow=TOutHigLimCutHig - delTOutHis
    "Hysteresis low limit";
  Buildings.Controls.OBC.CDL.Reals.Subtract sub1
    "TOut minus cutoff";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysOutTem(
    final uLow=TOutHigLimCutLow,
    final uHigh=TOutHigLimCutHig)
    "True when outdoor air exceeds cutoff";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant entSubst1(
    final k=false)
    "No enthalpy condition when use_enthalpy is false";
  Buildings.Controls.OBC.CDL.Logical.Nor nor1
    "True when OA conditions allow economizer";
  Buildings.Controls.OBC.CDL.Logical.TrueFalseHold truFalHol(
    final trueHoldDuration=600,
    final falseHoldDuration=600)
    "Minimum 10 min between enable and disable";
  Buildings.Controls.OBC.CDL.Logical.And and1
    "Fan on and OA conditions OK";
  Buildings.Controls.OBC.CDL.Integers.Sources.Constant conInt(
    final k=0)
    "Freeze protection stage 0";
  Buildings.Controls.OBC.CDL.Integers.Equal intEqu
    "Freeze protection inactive";
  Buildings.Controls.OBC.CDL.Logical.And andEnaDis
    "Economizer enabled";
  Buildings.Controls.OBC.CDL.Logical.Not not2
    "Economizer disabled";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delOutDamOsc(
    final delayTime=disDel)
    "Delay before closing OA damper";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delRetDam(
    final delayTime=retDamFulOpeTim)
    "Hold return damper open after disable";
  Buildings.Controls.OBC.CDL.Logical.Not not1
    "Return-damper hold still active";
  Buildings.Controls.OBC.CDL.Logical.And and2
    "Disabled and within return-damper hold";
  Buildings.Controls.OBC.CDL.Logical.And and3
    "Disabled and OA close delay elapsed";
  Buildings.Controls.OBC.CDL.Reals.Switch outDamSwitch
    "OA max: min after disable delay, else max";
  Buildings.Controls.OBC.CDL.Reals.Switch retDamSwitch
    "RA min when disabled vs enabled";
  Buildings.Controls.OBC.CDL.Reals.Switch maxRetDamSwitch
    "RA max during hold vs released";
  Buildings.Controls.OBC.CDL.Reals.Switch minRetDamSwitch
    "RA min during hold vs released";

equation
  connect(TOut, sub1.u1);
  connect(TOutCut, sub1.u2);
  connect(sub1.y, hysOutTem.u);
  connect(hysOutTem.y, nor1.u1);
  connect(entSubst1.y, nor1.u2);
  connect(nor1.y, truFalHol.u);
  connect(truFalHol.y, and1.u1);
  connect(u1SupFan, and1.u2);
  connect(uFreProSta, intEqu.u1);
  connect(conInt.y, intEqu.u2);
  connect(and1.y, andEnaDis.u1);
  connect(intEqu.y, andEnaDis.u2);
  connect(andEnaDis.y, not2.u);
  connect(not2.y, delOutDamOsc.u);
  connect(not2.y, delRetDam.u);
  connect(not2.y, and3.u1);
  connect(delOutDamOsc.y, and3.u2);
  connect(delRetDam.y, not1.u);
  connect(not2.y, and2.u1);
  connect(not1.y, and2.u2);
  connect(uOutDam_min, outDamSwitch.u1);
  connect(and3.y, outDamSwitch.u2);
  connect(uOutDam_max, outDamSwitch.u3);
  connect(uRetDam_max, retDamSwitch.u1);
  connect(not2.y, retDamSwitch.u2);
  connect(uRetDam_min, retDamSwitch.u3);
  connect(uRetDamPhy_max, maxRetDamSwitch.u1);
  connect(and2.y, maxRetDamSwitch.u2);
  connect(uRetDam_max, maxRetDamSwitch.u3);
  connect(uRetDamPhy_max, minRetDamSwitch.u1);
  connect(and2.y, minRetDamSwitch.u2);
  connect(retDamSwitch.y, minRetDamSwitch.u3);
  connect(outDamSwitch.y, yOutDam_max);
  connect(minRetDamSwitch.y, yRetDam_min);
  connect(maxRetDamSwitch.y, yRetDam_max);
end EconomizerDamperEnable;
