within AIBenchR2;
block ZoneSupplyTemperature
  "Single-zone VAV supply air temperature reset"
  final parameter Real TSup_max=303.15
    "Maximum supply air temperature for heating";
  final parameter Real TSup_min=289.15
    "Minimum supply air temperature for cooling";
  final parameter Real TSupDea_min=294.15
    "Minimum supply temperature in deadband";
  final parameter Real TSupDea_max=297.15
    "Maximum supply temperature in deadband";
  final parameter Real temPoiOne=0.5
    "Heating-loop breakpoint";
  final parameter Real temPoiTwo=0.25
    "First cooling-loop breakpoint";
  final parameter Real temPoiThr=0.5
    "Second cooling-loop breakpoint";
  final parameter Real temPoiFou=0.75
    "Third cooling-loop breakpoint";
  final parameter Real dTEco=1
    "Offset below TSup_min for the heating/economizer setpoint in cooling";

  Buildings.Controls.OBC.CDL.Interfaces.RealInput uHea
    "Heating loop signal";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uCoo
    "Cooling loop signal";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput THeaSet
    "Zone heating setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TCooSet
    "Zone cooling setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupHeaEcoSet
    "Supply setpoint for heating coil and economizer";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupCooSet
    "Supply setpoint for cooling coil";

  Buildings.Controls.OBC.CDL.Reals.Average aveSet
    "Average of the zone heating and cooling setpoints";
  Buildings.Controls.OBC.CDL.Reals.Limiter limDea(
    final uMax=TSupDea_max,
    final uMin=TSupDea_min)
    "Deadband supply temperature";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conZer(
    final k=0)
    "Zero";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conPoiOne(
    final k=temPoiOne)
    "Heating breakpoint";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conPoiTwo(
    final k=temPoiTwo)
    "Cooling breakpoint two";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conPoiThr(
    final k=temPoiThr)
    "Cooling breakpoint three";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conPoiFou(
    final k=temPoiFou)
    "Cooling breakpoint four";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTSupMax(
    final k=TSup_max)
    "Maximum supply temperature";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTSupMin(
    final k=TSup_min)
    "Minimum supply temperature";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTSupMinOff(
    final k=TSup_min - dTEco)
    "Heating/economizer supply temperature once cooling is active";
  Buildings.Controls.OBC.CDL.Reals.Line linHea
    "Heating map from deadband at 0% to TSup_max at temPoiOne";
  Buildings.Controls.OBC.CDL.Reals.Line linHeaEcoCoo
    "Heating/economizer map from deadband at 0% cooling to TSup_min-dTEco at temPoiTwo";
  Buildings.Controls.OBC.CDL.Reals.Line linCoo
    "Cooling-coil map from deadband at temPoiThr to TSup_min at temPoiFou";
  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold greHea(
    final t=0)
    "Heating loop is active";
  Buildings.Controls.OBC.CDL.Reals.Switch swiHeaEco
    "Use the heating map when the heating loop is above zero";

equation
  connect(THeaSet, aveSet.u1);
  connect(TCooSet, aveSet.u2);
  connect(aveSet.y, limDea.u);
  connect(conZer.y, linHea.x1);
  connect(limDea.y, linHea.f1);
  connect(conPoiOne.y, linHea.x2);
  connect(conTSupMax.y, linHea.f2);
  connect(uHea, linHea.u);
  connect(conZer.y, linHeaEcoCoo.x1);
  connect(limDea.y, linHeaEcoCoo.f1);
  connect(conPoiTwo.y, linHeaEcoCoo.x2);
  connect(conTSupMinOff.y, linHeaEcoCoo.f2);
  connect(uCoo, linHeaEcoCoo.u);
  connect(conPoiThr.y, linCoo.x1);
  connect(limDea.y, linCoo.f1);
  connect(conPoiFou.y, linCoo.x2);
  connect(conTSupMin.y, linCoo.f2);
  connect(uCoo, linCoo.u);
  connect(uHea, greHea.u);
  connect(linHea.y, swiHeaEco.u1);
  connect(greHea.y, swiHeaEco.u2);
  connect(linHeaEcoCoo.y, swiHeaEco.u3);
  connect(swiHeaEco.y, TSupHeaEcoSet);
  connect(linCoo.y, TSupCooSet);
end ZoneSupplyTemperature;
