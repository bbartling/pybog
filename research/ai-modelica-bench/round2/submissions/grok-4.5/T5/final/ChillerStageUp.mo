within AIBenchR2;
block ChillerStageUp
  "Chiller plant stage-up pulse from availability, efficiency, and failsafe"
  parameter Boolean have_WSE=false
    "Plant has a waterside economizer";
  parameter Boolean have_serChi=false
    "Series chillers plant";
  parameter Boolean have_senDpChiWatRemWir=false
    "Remote DP sensors hardwired";
  parameter Real effConTruDelay(
    final quantity="Time",
    final unit="s")=900
    "Efficiency condition delay";
  parameter Real faiSafTruDelay(
    final quantity="Time",
    final unit="s")=900
    "Failsafe condition delay";
  parameter Real faiSafTDif(
    final quantity="TemperatureDifference",
    final unit="K")=1
    "CHW supply temperature failsafe offset";
  parameter Real TDifHys(
    final quantity="TemperatureDifference",
    final unit="K")=1
    "Temperature hysteresis";
  parameter Real faiSafDpDif(
    final quantity="PressureDifference",
    final unit="Pa")=2*6895
    "CHW differential pressure failsafe offset";
  parameter Real dpDifHys(
    final quantity="PressureDifference",
    final unit="Pa")=0.5*6895
    "Pressure hysteresis";
  parameter Real effConSigDif(
    final unit="1")=0.05
    "Efficiency hysteresis";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uAvaCur
    "Current stage available";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput u
    "Active stage";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOpe(
    final unit="1")
    "Operating part-load ratio";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uStaUp(
    final unit="1")
    "Next-stage staging PLR threshold";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput dpChiWatSet_local(
    final quantity="PressureDifference",
    final unit="Pa")
    "Local CHW DP setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput dpChiWat_local(
    final quantity="PressureDifference",
    final unit="Pa")
    "Local CHW DP";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TChiWatSupSet(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "CHW supply temperature setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TChiWatSup(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "CHW supply temperature";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uPla
    "Plant enabled";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yStaUp
    "Stage-up command";

protected
  Buildings.Controls.OBC.CDL.Reals.Subtract subEff
    "uOpe minus uStaUp";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysOpe(
    final uLow=0,
    final uHigh=effConSigDif)
    "Efficiency condition";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay truDelEff(
    final delayTime=effConTruDelay,
    final delayOnInit=true)
    "Efficiency delay";
  Buildings.Controls.OBC.CDL.Reals.Subtract subT
    "CHW supply minus setpoint";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysTSup(
    final uLow=faiSafTDif - TDifHys,
    final uHigh=faiSafTDif)
    "Supply temperature failsafe";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay truDelT(
    final delayTime=faiSafTruDelay,
    final delayOnInit=false)
    "Temperature failsafe delay";
  Buildings.Controls.OBC.CDL.Reals.Subtract subDp
    "DP setpoint minus measured";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hysDp(
    final uLow=faiSafDpDif - dpDifHys,
    final uHigh=faiSafDpDif)
    "Differential pressure failsafe";
  Buildings.Controls.OBC.CDL.Logical.TrueDelay truDelDp(
    final delayTime=faiSafTruDelay,
    final delayOnInit=false)
    "DP failsafe delay";
  Buildings.Controls.OBC.CDL.Logical.Or orFai
    "Any failsafe";
  Buildings.Controls.OBC.CDL.Logical.Or or2
    "Efficiency or failsafe";
  Buildings.Controls.OBC.CDL.Logical.Not notAva
    "Current stage unavailable";
  Buildings.Controls.OBC.CDL.Logical.Or orStaUp
    "Stage-up conditions";
  Buildings.Controls.OBC.CDL.Logical.Sources.Constant noUp(
    final k=false)
    "Suppress while latch holds after plant enable";
  Buildings.Controls.OBC.CDL.Logical.Latch lat
    "Hold false stage-up after plant enable until first condition";
  Buildings.Controls.OBC.CDL.Logical.Switch logSwi1
    "Gate stage-up with plant-enable latch";

equation
  connect(uOpe, subEff.u1);
  connect(uStaUp, subEff.u2);
  connect(subEff.y, hysOpe.u);
  connect(hysOpe.y, truDelEff.u);
  connect(TChiWatSup, subT.u1);
  connect(TChiWatSupSet, subT.u2);
  connect(subT.y, hysTSup.u);
  connect(hysTSup.y, truDelT.u);
  connect(dpChiWatSet_local, subDp.u1);
  connect(dpChiWat_local, subDp.u2);
  connect(subDp.y, hysDp.u);
  connect(hysDp.y, truDelDp.u);
  connect(truDelT.y, orFai.u1);
  connect(truDelDp.y, orFai.u2);
  connect(truDelEff.y, or2.u1);
  connect(orFai.y, or2.u2);
  connect(uAvaCur, notAva.u);
  connect(or2.y, orStaUp.u1);
  connect(notAva.y, orStaUp.u2);
  connect(uPla, lat.u);
  connect(orStaUp.y, lat.clr);
  connect(noUp.y, logSwi1.u1);
  connect(lat.y, logSwi1.u2);
  connect(orStaUp.y, logSwi1.u3);
  connect(logSwi1.y, yStaUp);
end ChillerStageUp;
