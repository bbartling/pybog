within AIBenchR2;
block ChillerStageUp
  "Parallel chiller plant stage-up request"
  final parameter Boolean have_WSE=false "No waterside economizer";
  final parameter Boolean have_serChi=false "Parallel chillers";
  final parameter Boolean have_senDpChiWatRemWir=false
    "Use the local differential pressure sensor";
  final parameter Real effConTruDelay=900 "Efficiency condition delay (s)";
  final parameter Real faiSafTruDelay=900 "Failsafe condition delay (s)";
  final parameter Real faiSafTDif=1 "Failsafe temperature offset (K)";
  final parameter Real TDifHys=1 "Temperature hysteresis (K)";
  final parameter Real faiSafDpDif=2*6895 "Failsafe DP offset (Pa)";
  final parameter Real dpDifHys=0.5*6895 "DP hysteresis (Pa)";
  final parameter Real effConSigDif=0.05 "PLR hysteresis";

  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uAvaCur
    "Current stage available";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput u "Active stage";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOpe "Current PLR";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uStaUp
    "Next-stage threshold";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput dpChiWatSet_local
    "Local CHW DP setpoint (Pa)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput dpChiWat_local
    "Local CHW DP (Pa)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TChiWatSupSet
    "CHW supply temperature setpoint (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TChiWatSup
    "CHW supply temperature (K)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uPla "Plant enabled";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yStaUp "Stage-up request";

  Buildings.Controls.OBC.CDL.Reals.Subtract subPlr
    "Operating PLR minus next-stage threshold";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysPlr(
    final uLow=0,
    final uHigh=effConSigDif)
    "True when operating PLR exceeds the stage-up threshold";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delEff(
    final delayTime=effConTruDelay,
    final delayOnInit=true)
    "Efficiency condition delay";

  Buildings.Controls.OBC.CDL.Reals.Subtract subT
    "CHW supply temperature minus setpoint";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysT(
    final uLow=faiSafTDif - TDifHys,
    final uHigh=faiSafTDif)
    "True when CHW supply is too warm";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delT(
    final delayTime=faiSafTruDelay,
    final delayOnInit=false)
    "Temperature failsafe delay";

  Buildings.Controls.OBC.CDL.Reals.Subtract subDp
    "DP setpoint minus measured DP";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysDp(
    final uLow=faiSafDpDif - dpDifHys,
    final uHigh=faiSafDpDif)
    "True when DP is too far below setpoint";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay delDp(
    final delayTime=faiSafTruDelay,
    final delayOnInit=false)
    "DP failsafe delay";

  Buildings.Controls.OBC.CDL.Logical.Or orFai
    "Temperature or DP failsafe";
  Buildings.Controls.OBC.CDL.Logical.Or orEffFai
    "Efficiency or failsafe";
  Buildings.Controls.OBC.CDL.Logical.Not notAva
    "Current stage unavailable";
  Buildings.Controls.OBC.CDL.Logical.Or orSta
    "Stage-up condition";
  Buildings.Controls.OBC.CDL.Logical.Latch latIni
    "Suppress stage-up at plant enable until a condition appears";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant conFal(final k=false);
  Buildings.Controls.OBC.CDL.Logical.Switch swiOut
    "No stage-up while the enable latch is set";
equation
  connect(uOpe, subPlr.u1);
  connect(uStaUp, subPlr.u2);
  connect(subPlr.y, hysPlr.u);
  connect(hysPlr.y, delEff.u);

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
  connect(orEffFai.y, orSta.u1);
  connect(notAva.y, orSta.u2);

  connect(uPla, latIni.u);
  connect(orSta.y, latIni.clr);
  connect(conFal.y, swiOut.u1);
  connect(latIni.y, swiOut.u2);
  connect(orSta.y, swiOut.u3);
  connect(swiOut.y, yStaUp);
  annotation (Documentation(info="<html><p>have_WSE, have_serChi and have_senDpChiWatRemWir are false, so WSE staging and remote DP sensors are omitted. Input u is unused because this block only issues the stage-up request.</p></html>"));
end ChillerStageUp;
