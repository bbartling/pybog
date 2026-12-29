within AIBenchR2;
block ZoneSupplyTemperature
  "Single-zone VAV supply air temperature setpoints"
  final parameter Real TSup_max=303.15 "Maximum supply air temperature (K)";
  final parameter Real TSup_min=289.15 "Minimum supply air temperature (K)";
  final parameter Real TSupDea_min=294.15 "Deadband minimum (K)";
  final parameter Real TSupDea_max=297.15 "Deadband maximum (K)";
  final parameter Real temPoiOne=0.5 "Heating map breakpoint";
  final parameter Real temPoiTwo=0.25 "Cooling map breakpoint for heating/economizer";
  final parameter Real temPoiThr=0.5 "Cooling map start for cooling setpoint";
  final parameter Real temPoiFou=0.75 "Cooling map end for cooling setpoint";
  final parameter Real dTHeaEco=1.0 "Heating/economizer offset below TSup_min (K)";

  Buildings.Controls.OBC.CDL.Interfaces.RealInput uHea "Heating demand (0-1)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uCoo "Cooling demand (0-1)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput THeaSet "Zone heating setpoint (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TCooSet "Zone cooling setpoint (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupHeaEcoSet
    "Supply temperature setpoint for heating and economizer (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupCooSet
    "Supply temperature setpoint for cooling (K)";

  Buildings.Controls.OBC.CDL.Reals.Average aveSet
    "Average of zone heating and cooling setpoints";
  Buildings.Controls.OBC.CDL.Reals.Limiter limDea(
    final uMin=TSupDea_min,
    final uMax=TSupDea_max)
    "Deadband supply temperature";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conZer(final k=0);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conOne(final k=temPoiOne);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conTwo(final k=temPoiTwo);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conThr(final k=temPoiThr);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conFou(final k=temPoiFou);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conMax(final k=TSup_max);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant conMin(final k=TSup_min);
  Buildings.Controls.OBC.CDL.Reals.AddParameter minMinus(final p=-dTHeaEco)
    "TSup_min minus 1 K";

  Buildings.Controls.OBC.CDL.Reals.Line linHea
    "Heating: deadband at uHea=0 to TSup_max at temPoiOne";
  Buildings.Controls.OBC.CDL.Reals.Line linCooHea
    "Cooling: deadband at uCoo=0 to TSup_min-1 K at temPoiTwo";
  Buildings.Controls.OBC.CDL.Reals.Line linCoo
    "Cooling coil: deadband at temPoiThr to TSup_min at temPoiFou";

  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold heaOn(final t=0)
    "Heating demand present";
  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold cooOn(final t=0)
    "Cooling demand present";
  Buildings.Controls.OBC.CDL.Reals.GreaterThreshold cooMap(final t=temPoiThr)
    "Cooling demand above the cooling-setpoint breakpoint";

  Buildings.Controls.OBC.CDL.Reals.Switch swiHeaEco
    "Heating map, else cooling/deadband map";
  Buildings.Controls.OBC.CDL.Reals.Switch swiHeaEco2
    "Cooling heating/economizer map, else deadband";
  Buildings.Controls.OBC.CDL.Reals.Switch swiCooMap
    "Cooling coil map after temPoiThr, else deadband";
  Buildings.Controls.OBC.CDL.Reals.Switch swiCoo
    "Cooling coil setpoint while cooling, else deadband";
equation
  connect(THeaSet, aveSet.u1);
  connect(TCooSet, aveSet.u2);
  connect(aveSet.y, limDea.u);
  connect(conMin.y, minMinus.u);

  connect(conZer.y, linHea.x1);
  connect(limDea.y, linHea.f1);
  connect(conOne.y, linHea.x2);
  connect(conMax.y, linHea.f2);
  connect(uHea, linHea.u);

  connect(conZer.y, linCooHea.x1);
  connect(limDea.y, linCooHea.f1);
  connect(conTwo.y, linCooHea.x2);
  connect(minMinus.y, linCooHea.f2);
  connect(uCoo, linCooHea.u);

  connect(conThr.y, linCoo.x1);
  connect(limDea.y, linCoo.f1);
  connect(conFou.y, linCoo.x2);
  connect(conMin.y, linCoo.f2);
  connect(uCoo, linCoo.u);

  connect(uHea, heaOn.u);
  connect(uCoo, cooOn.u);
  connect(uCoo, cooMap.u);

  connect(linHea.y, swiHeaEco.u1);
  connect(heaOn.y, swiHeaEco.u2);
  connect(swiHeaEco2.y, swiHeaEco.u3);
  connect(linCooHea.y, swiHeaEco2.u1);
  connect(cooOn.y, swiHeaEco2.u2);
  connect(limDea.y, swiHeaEco2.u3);
  connect(swiHeaEco.y, TSupHeaEcoSet);

  connect(linCoo.y, swiCooMap.u1);
  connect(cooMap.y, swiCooMap.u2);
  connect(limDea.y, swiCooMap.u3);
  connect(swiCooMap.y, swiCoo.u1);
  connect(cooOn.y, swiCoo.u2);
  connect(limDea.y, swiCoo.u3);
  connect(swiCoo.y, TSupCooSet);
end ZoneSupplyTemperature;
