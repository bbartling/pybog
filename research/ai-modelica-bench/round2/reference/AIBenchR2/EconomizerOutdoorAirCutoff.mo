within AIBenchR2;
block EconomizerOutdoorAirCutoff
  "Reference: Buildings.Controls.OBC.ASHRAE.G36.Generic.AirEconomizerHighLimits (fixed dry bulb)"
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TCut(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "Outdoor air dry-bulb economizer cutoff";
  Buildings.Controls.OBC.ASHRAE.G36.Generic.AirEconomizerHighLimits g36(
    final eneStd=Buildings.Controls.OBC.ASHRAE.G36.Types.EnergyStandard.ASHRAE90_1,
    final ecoHigLimCon=Buildings.Controls.OBC.ASHRAE.G36.Types.ControlEconomizer.FixedDryBulb,
    final ashCliZon=Buildings.Controls.OBC.ASHRAE.G36.Types.ASHRAEClimateZone.Zone_4A)
    "Official LBNL G36 economizer high limit (ASHRAE 90.1, climate 4A, fixed dry bulb)";
equation
  connect(g36.TCut, TCut);
end EconomizerOutdoorAirCutoff;