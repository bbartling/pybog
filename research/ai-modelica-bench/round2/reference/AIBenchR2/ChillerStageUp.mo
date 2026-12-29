within AIBenchR2;
block ChillerStageUp
  "Reference: Buildings.Controls.OBC.ASHRAE.G36.Plants.Chillers.Staging.SetPoints.Subsequences.Up"
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uAvaCur "Current stage available";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput u "Operating chiller stage index";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOpe(unit="1") "Current stage part-load ratio";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uStaUp(unit="1") "Next stage staging PLR threshold";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput dpChiWatSet_local(unit="Pa") "Local CHW ΔP setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput dpChiWat_local(unit="Pa") "Local CHW ΔP measurement";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TChiWatSupSet(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "CHW supply temperature setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TChiWatSup(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "CHW supply temperature";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uPla "Plant enabled";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yStaUp "Pulse: stage up one chiller";
  Buildings.Controls.OBC.ASHRAE.G36.Plants.Chillers.Staging.SetPoints.Subsequences.Up g36(
    final have_WSE=false,
    final have_serChi=false,
    final have_senDpChiWatRemWir=false,
    final effConTruDelay=900,
    final faiSafTruDelay=900)
    "Official LBNL G36 chiller stage-up (parallel plant, local DP sensor)";
equation
  connect(uAvaCur, g36.uAvaCur);
  connect(u, g36.u);
  connect(uOpe, g36.uOpe);
  connect(uStaUp, g36.uStaUp);
  connect(dpChiWatSet_local, g36.dpChiWatSet_local);
  connect(dpChiWat_local, g36.dpChiWat_local);
  connect(TChiWatSupSet, g36.TChiWatSupSet);
  connect(TChiWatSup, g36.TChiWatSup);
  connect(uPla, g36.uPla);
  connect(g36.y, yStaUp);
end ChillerStageUp;