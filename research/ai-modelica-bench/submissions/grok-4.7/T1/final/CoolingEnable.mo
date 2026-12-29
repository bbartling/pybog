within AIBench;
block CoolingEnable
  "Enable cooling from outdoor-air temperature with hysteresis"
  parameter Real TEna=291.15
    "Enable cooling when outdoor-air temperature is above this value (K)";
  parameter Real TDis=289.15
    "Disable cooling when outdoor-air temperature is below this value (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut(unit="K")
    "Outdoor air temperature";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yEna
    "Cooling enable";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uLow=TDis,
    final uHigh=TEna)
    "On above 291.15 K, off below 289.15 K";
equation
  connect(TOut, hys.u);
  connect(hys.y, yEna);
  annotation (Documentation(info="<html>
<p>
Cooling is enabled when the outdoor-air temperature rises above
291.15 K and disabled when it falls below 289.15 K.
</p>
</html>"));
end CoolingEnable;
