within AIBench;
block SupplyAirTempReset "T4 supply air temperature reset from OAT and cooling demand"
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOut "Outdoor air temperature (K)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uCooDem "Normalized zone cooling demand 0..1";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSupSet "Supply air setpoint (K)";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant xLo(final k=289.15)
    "Reset low outdoor temperature (K)";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant xHi(final k=294.15)
    "Reset high outdoor temperature (K)";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant fLo(final k=291.15)
    "Warm supply setpoint at cold OAT (K)";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant fHi(final k=285.95)
    "Cool supply floor at warm OAT (K)";
  Buildings.Controls.OBC.CDL.Reals.Line oatReset "OAT-based TMax";
  Buildings.Controls.OBC.CDL.Reals.Subtract span "TMax - floor";
  Buildings.Controls.OBC.CDL.Reals.Multiply trimDem "Demand-based offset";
  Buildings.Controls.OBC.CDL.Reals.Subtract setDem "Demand-trimmed setpoint";
  Buildings.Controls.OBC.CDL.Reals.Limiter clip(
    final uMax=291.15,
    final uMin=285.95)
    "Clip to [285.95, 291.15] K";
equation
  connect(TOut, oatReset.u);
  connect(xLo.y, oatReset.x1);
  connect(fLo.y, oatReset.f1);
  connect(xHi.y, oatReset.x2);
  connect(fHi.y, oatReset.f2);
  connect(oatReset.y, span.u1);
  connect(fHi.y, span.u2);
  connect(span.y, trimDem.u1);
  connect(uCooDem, trimDem.u2);
  connect(oatReset.y, setDem.u1);
  connect(trimDem.y, setDem.u2);
  connect(setDem.y, clip.u);
  connect(clip.y, TSupSet);
end SupplyAirTempReset;