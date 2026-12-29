within AIBenchR2;
block EconomizerOutdoorAirCutoff
  "ASHRAE 90.1 fixed dry-bulb economizer cutoff for climate zone 4A"
  final parameter Real TCut_K=291.15
    "18 degC high-limit cutoff for climate zone 4A (K)";

  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TCut
    "Outdoor-air dry-bulb economizer cutoff (K)";

  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conCut(final k=TCut_K)
    "Fixed dry-bulb cutoff";
equation
  connect(conCut.y, TCut);
end EconomizerOutdoorAirCutoff;
