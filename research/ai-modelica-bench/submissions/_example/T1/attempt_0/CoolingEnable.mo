within AIBench;
block CoolingEnable
  "Dummy contestant: inverted hysteresis (intentionally wrong)."
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut;
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yEna;
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uHigh=289.15,
    final uLow=291.15)
    "WRONG thresholds for pipeline demo";
equation
  connect(TOut, hys.u);
  connect(hys.y, yEna);
end CoolingEnable;