within AIBenchR2;
block SetpointTimeSuppression
  "Reference: Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression"
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TSet(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "Active temperature setpoint";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TZon(
    unit="K",
    displayUnit="degC",
    quantity="ThermodynamicTemperature") "Zone temperature";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yAftSup
    "True when setpoint is stable or suppression time elapsed after a setpoint change";
  Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression g36(
    final chaRat=540,
    final maxTim=1800,
    final samplePeriod=120,
    final dTHys=0.25)
    "Official LBNL G36 setpoint-change suppression timer";
equation
  connect(TSet, g36.TSet);
  connect(TZon, g36.TZon);
  connect(g36.yAftSup, yAftSup);
end SetpointTimeSuppression;