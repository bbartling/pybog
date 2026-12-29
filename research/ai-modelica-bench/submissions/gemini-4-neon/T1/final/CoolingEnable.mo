within AIBench;
block CoolingEnable
  "Enable cooling when outdoor temperature exceeds 291.15 K and disable below 289.15 K"
  parameter Real TLow(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=289.15
    "Outdoor air temperature below which cooling is disabled";
  parameter Real THigh(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")=291.15
    "Outdoor air temperature above which cooling is enabled";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut(
    final quantity="ThermodynamicTemperature",
    final unit="K",
    displayUnit="degC")
    "Outdoor air temperature";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yEna
    "Cooling enable command";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uLow=TLow,
    final uHigh=THigh,
    final pre_y_start=false)
    "Hysteresis block for cooling enable";
equation
  connect(TOut, hys.u);
  connect(hys.y, yEna);
end CoolingEnable;
