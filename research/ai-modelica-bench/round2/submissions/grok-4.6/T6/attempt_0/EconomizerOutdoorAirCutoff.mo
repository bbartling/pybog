within AIBenchR2;
block EconomizerOutdoorAirCutoff
  "ASHRAE 90.1 fixed dry-bulb economizer high limit for climate zone 4A"
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TCut
    "Outdoor air temperature high-limit cutoff";

  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTCut(
    final k=273.15 + 18)
    "18 degC cutoff for ASHRAE 90.1 fixed dry bulb in climate zone 4A";

equation
  connect(conTCut.y, TCut);
end EconomizerOutdoorAirCutoff;
