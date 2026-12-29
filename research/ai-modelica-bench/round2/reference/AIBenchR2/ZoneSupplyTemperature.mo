within AIBenchR2;
block ZoneSupplyTemperature
  "Reference: Buildings.Controls.OBC.ASHRAE.G36.AHUs.SingleZone.VAV.SetPoints.SupplyTemperature"
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uHea(min=0, max=1, unit="1") "Heating loop command";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uCoo(min=0, max=1, unit="1") "Cooling loop command";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TCooSet(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "Zone cooling setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput THeaSet(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "Zone heating setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupHeaEcoSet(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "Heating economizer supply air setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupCooSet(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "Cooling supply air setpoint";
  Buildings.Controls.OBC.ASHRAE.G36.AHUs.SingleZone.VAV.SetPoints.SupplyTemperature g36(
    final TSup_max=303.15,
    final TSup_min=289.15)
    "Official LBNL G36 single-zone SAT reset";
equation
  connect(uHea, g36.uHea);
  connect(uCoo, g36.uCoo);
  connect(TCooSet, g36.TCooSet);
  connect(THeaSet, g36.THeaSet);
  connect(g36.TSupHeaEcoSet, TSupHeaEcoSet);
  connect(g36.TSupCooSet, TSupCooSet);
end ZoneSupplyTemperature;