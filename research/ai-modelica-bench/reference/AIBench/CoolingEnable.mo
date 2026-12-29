within AIBench;
block CoolingEnable "T1 outdoor cooling enable with hysteresis"
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut "Outdoor air temperature (K)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yEna "Cooling enable";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uHigh=291.15,
    final uLow=289.15,
    final pre_y_start=false)
    "Enable above 291.15 K, disable below 289.15 K (G36-style hysteresis)";
equation
  connect(TOut, hys.u);
  connect(hys.y, yEna);
end CoolingEnable;