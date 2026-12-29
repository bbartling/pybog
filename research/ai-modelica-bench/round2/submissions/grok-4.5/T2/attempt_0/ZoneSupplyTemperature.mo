within AIBenchR2;
block ZoneSupplyTemperature
  "Single-zone VAV supply temperature setpoints from heating/cooling loops"
  parameter Real TSup_max(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=303.15
    "Maximum supply air temperature for heating";
  parameter Real TSup_min(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=289.15
    "Minimum supply air temperature for cooling";
  parameter Real TSupDea_min(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=294.15
    "Minimum supply temperature in deadband";
  parameter Real TSupDea_max(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=297.15
    "Maximum supply temperature in deadband";
  parameter Real temPoiOne(
    final unit="1")=0.5
    "Heating map breakpoint";
  parameter Real temPoiTwo(
    final unit="1")=0.25
    "Cooling map breakpoint 2";
  parameter Real temPoiThr(
    final unit="1")=0.5
    "Cooling map breakpoint 3";
  parameter Real temPoiFou(
    final unit="1")=0.75
    "Cooling map breakpoint 4";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uHea(
    final unit="1")
    "Heating control signal";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uCoo(
    final unit="1")
    "Cooling control signal";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput THeaSet(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Zone heating setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TCooSet(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Zone cooling setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupHeaEcoSet(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Heating coil and economizer supply setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupCooSet(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Cooling supply setpoint";

protected
  Buildings.Controls.OBC.CDL.Reals.Average aveZonSet
    "Average zone heating and cooling setpoints";
  Buildings.Controls.OBC.CDL.Reals.Limiter lim(
    final uMax=TSupDea_max,
    final uMin=TSupDea_min)
    "Deadband supply temperature";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant zer(
    final k=0)
    "Zero";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant temOnePoi(
    final k=temPoiOne)
    "Heating breakpoint";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant temTwoPoi(
    final k=temPoiTwo)
    "Cooling breakpoint 2";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant temThrPoi(
    final k=temPoiThr)
    "Cooling breakpoint 3";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant temFouPoi(
    final k=temPoiFou)
    "Cooling breakpoint 4";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant maxSupTem(
    final k=TSup_max)
    "Maximum heating supply";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant supCooTem(
    final k=TSup_min)
    "Minimum cooling supply";
  Buildings.Controls.OBC.CDL.Reals.Subtract sub
    "TSup_max minus deadband";
  Buildings.Controls.OBC.CDL.Reals.Line heaSupTemDif(
    final limitBelow=true,
    final limitAbove=true)
    "Heating offset above the cooling/economizer base";
  Buildings.Controls.OBC.CDL.Reals.AddParameter addPar3(
    final p=-1)
    "TSup_min minus 1 K";
  Buildings.Controls.OBC.CDL.Reals.Line cooSupTem(
    final limitBelow=true,
    final limitAbove=true)
    "Early cooling map for economizer/heating path";
  Buildings.Controls.OBC.CDL.Reals.Line cooSupTem1(
    final limitBelow=true,
    final limitAbove=true)
    "Late cooling map for cooling coil";
  Buildings.Controls.OBC.CDL.Reals.Max cooSet
    "Cooling supply setpoint";
  Buildings.Controls.OBC.CDL.Reals.Add heaEcoSet
    "Heating/economizer supply setpoint";

equation
  connect(TCooSet, aveZonSet.u1);
  connect(THeaSet, aveZonSet.u2);
  connect(aveZonSet.y, lim.u);
  connect(uHea, heaSupTemDif.u);
  connect(zer.y, heaSupTemDif.x1);
  connect(zer.y, heaSupTemDif.f1);
  connect(temOnePoi.y, heaSupTemDif.x2);
  connect(maxSupTem.y, sub.u1);
  connect(lim.y, sub.u2);
  connect(sub.y, heaSupTemDif.f2);
  connect(uCoo, cooSupTem.u);
  connect(zer.y, cooSupTem.x1);
  connect(lim.y, cooSupTem.f1);
  connect(temTwoPoi.y, cooSupTem.x2);
  connect(supCooTem.y, addPar3.u);
  connect(addPar3.y, cooSupTem.f2);
  connect(uCoo, cooSupTem1.u);
  connect(temThrPoi.y, cooSupTem1.x1);
  connect(lim.y, cooSupTem1.f1);
  connect(temFouPoi.y, cooSupTem1.x2);
  connect(supCooTem.y, cooSupTem1.f2);
  connect(cooSupTem.y, cooSet.u1);
  connect(cooSupTem1.y, cooSet.u2);
  connect(cooSet.y, TSupCooSet);
  connect(heaSupTemDif.y, heaEcoSet.u1);
  connect(cooSupTem.y, heaEcoSet.u2);
  connect(heaEcoSet.y, TSupHeaEcoSet);
end ZoneSupplyTemperature;
