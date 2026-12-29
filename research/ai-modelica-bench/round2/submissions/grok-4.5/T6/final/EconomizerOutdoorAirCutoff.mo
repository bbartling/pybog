within AIBenchR2;
block EconomizerOutdoorAirCutoff
  "Fixed dry-bulb economizer high-limit cutoff for ASHRAE 90.1 climate zone 4A"
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TCut(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Outdoor air temperature high-limit cutoff";

protected
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTCut(
    final k=291.15)
    "18 degC fixed dry-bulb cutoff for ASHRAE climate zone 4A";

equation
  connect(conTCut.y, TCut);
end EconomizerOutdoorAirCutoff;
