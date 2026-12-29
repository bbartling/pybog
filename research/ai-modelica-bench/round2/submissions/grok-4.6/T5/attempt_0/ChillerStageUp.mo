within AIBenchR2;
block ChillerStageUp
  "Stage-up pulse for a parallel chiller plant without WSE"
  final parameter Boolean have_WSE=false
    "Plant has no waterside economizer";
  final parameter Boolean have_serChi=false
    "Parallel chillers";
  final parameter Boolean have_senDpChiWatRemWir=false
    "Use the local chilled-water differential pressure";
  final parameter Real effConTruDelay=900
    "Efficiency-condition true delay";
  final parameter Real faiSafTruDelay=900
    "Failsafe-condition true delay";
  final parameter Real faiSafTDif=1
    "Chilled water supply temperature offset for failsafe";
  final parameter Real TDifHys=1
    "Temperature hysteresis";
  final parameter Real faiSafDpDif=2*6895
    "Differential pressure offset for failsafe";
  final parameter Real dpDifHys=0.5*6895
    "Differential pressure hysteresis";
  final parameter Real effConSigDif=0.05
    "Efficiency signal hysteresis";

  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uAvaCur
    "Current stage availability";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput u
    "Active stage";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOpe
    "Current stage operating part load ratio";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uStaUp
    "Next-stage staging part load ratio";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput dpChiWatSet_local
    "Local chilled water differential pressure setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput dpChiWat_local
    "Local chilled water differential pressure";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TChiWatSupSet
    "Chilled water supply temperature setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TChiWatSup
    "Chilled water supply temperature";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uPla
    "Plant enabled";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yStaUp
    "Stage up";

  Buildings.Controls.OBC.CDL.Reals.Subtract subOpe
    "Operating minus staging part load ratio";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysOpe(
    final uLow=0,
    final uHigh=effConSigDif)
    "Efficiency condition";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delEff(
    final delayTime=effConTruDelay,
    final delayOnInit=true)
    "Efficiency true delay";
  Buildings.Controls.OBC.CDL.Reals.Subtract subT
    "Supply temperature minus setpoint";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysT(
    final uLow=faiSafTDif - TDifHys,
    final uHigh=faiSafTDif)
    "Supply temperature failsafe";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delT(
    final delayTime=faiSafTruDelay,
    final delayOnInit=false)
    "Temperature failsafe delay";
  Buildings.Controls.OBC.CDL.Reals.Subtract subDp
    "Local differential pressure setpoint minus measurement";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysDp(
    final uLow=faiSafDpDif - dpDifHys,
    final uHigh=faiSafDpDif)
    "Differential pressure failsafe";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delDp(
    final delayTime=faiSafTruDelay,
    final delayOnInit=false)
    "Differential pressure failsafe delay";
  Buildings.Controls.OBC.CDL.Logical.Or orFai
    "Either failsafe condition";
  Buildings.Controls.OBC.CDL.Logical.Or orEffFai
    "Efficiency or failsafe";
  Buildings.Controls.OBC.CDL.Logical.Not notAva
    "Current stage is unavailable";
  Buildings.Controls.OBC.CDL.Logical.Or orStaUp
    "Stage-up request";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant noUp(
    final k=false)
    "No stage up while the plant-enable latch is set";
  Buildings.Controls.OBC.CDL.Logical.Latch lat
    "Hold false at plant enable until a stage-up condition clears the latch";
  Buildings.Controls.OBC.CDL.Logical.Switch logSwi
    "Suppress stage up while the enable latch is set";

equation
  connect(uOpe, subOpe.u1);
  connect(uStaUp, subOpe.u2);
  connect(subOpe.y, hysOpe.u);
  connect(hysOpe.y, delEff.u);
  connect(TChiWatSup, subT.u1);
  connect(TChiWatSupSet, subT.u2);
  connect(subT.y, hysT.u);
  connect(hysT.y, delT.u);
  connect(dpChiWatSet_local, subDp.u1);
  connect(dpChiWat_local, subDp.u2);
  connect(subDp.y, hysDp.u);
  connect(hysDp.y, delDp.u);
  connect(delT.y, orFai.u1);
  connect(delDp.y, orFai.u2);
  connect(delEff.y, orEffFai.u1);
  connect(orFai.y, orEffFai.u2);
  connect(uAvaCur, notAva.u);
  connect(orEffFai.y, orStaUp.u1);
  connect(notAva.y, orStaUp.u2);
  connect(uPla, lat.u);
  connect(orStaUp.y, lat.clr);
  connect(noUp.y, logSwi.u1);
  connect(lat.y, logSwi.u2);
  connect(orStaUp.y, logSwi.u3);
  connect(logSwi.y, yStaUp);
end ChillerStageUp;
