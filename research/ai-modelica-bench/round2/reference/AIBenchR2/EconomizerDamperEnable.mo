within AIBenchR2;
block EconomizerDamperEnable
  "Reference: Buildings.Controls.OBC.ASHRAE.G36.AHUs.MultiZone.VAV.Economizers.Subsequences.Enable"
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "Outdoor air temperature";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOutCut(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "Economizer high-limit dry-bulb cutoff";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOutDam_min(min=0, max=1, unit="1")
    "Outdoor damper minimum command";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uOutDam_max(min=0, max=1, unit="1")
    "Outdoor damper maximum command";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDam_max(min=0, max=1, unit="1")
    "Return damper maximum command";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDam_min(min=0, max=1, unit="1")
    "Return damper minimum command";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uRetDamPhy_max(min=0, max=1, unit="1")
    "Return damper physical maximum";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput u1SupFan "Supply fan proved on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput uFreProSta
    "Freeze-protection stage status (0 = disabled)";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yOutDam_max(min=0, max=1, unit="1")
    "Outdoor damper maximum after enable logic";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yRetDam_min(min=0, max=1, unit="1")
    "Return damper minimum after enable logic";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput yRetDam_max(min=0, max=1, unit="1")
    "Return damper maximum after enable logic";
  Buildings.Controls.OBC.ASHRAE.G36.AHUs.MultiZone.VAV.Economizers.Subsequences.Enable g36(
    final use_enthalpy=false,
    final delTOutHis=1,
    final retDamFulOpeTim=180,
    final disDel=15)
    "Official LBNL G36 multi-zone economizer enable";
equation
  connect(TOut, g36.TOut);
  connect(TOutCut, g36.TOutCut);
  connect(uOutDam_min, g36.uOutDam_min);
  connect(uOutDam_max, g36.uOutDam_max);
  connect(uRetDam_max, g36.uRetDam_max);
  connect(uRetDam_min, g36.uRetDam_min);
  connect(uRetDamPhy_max, g36.uRetDamPhy_max);
  connect(u1SupFan, g36.u1SupFan);
  connect(uFreProSta, g36.uFreProSta);
  connect(g36.yOutDam_max, yOutDam_max);
  connect(g36.yRetDam_min, yRetDam_min);
  connect(g36.yRetDam_max, yRetDam_max);
end EconomizerDamperEnable;