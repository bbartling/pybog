within AIBenchR2;
block DuctStaticTrimRespond
  "Reference: Buildings.Controls.OBC.ASHRAE.G36.Generic.TrimAndRespond (validation trimRespondLogic)"
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uDevSta "Associated device proved on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput nReq "Count of active pressure requests";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput ySet(unit="Pa") "Reset duct static setpoint";
  Buildings.Controls.OBC.ASHRAE.G36.Generic.TrimAndRespond g36(
    final iniSet=120,
    final minSet=37,
    final maxSet=370,
    final delTim=300,
    final samplePeriod=120,
    final numIgnReq=2,
    final triAmo=-10,
    final resAmo=15,
    final maxRes=37,
    final have_hol=false)
    "Official LBNL G36 trim-and-respond (ASHRAE Guideline 36 §5.1.13 style)";
equation
  connect(nReq, g36.numOfReq);
  connect(uDevSta, g36.uDevSta);
  connect(g36.y, ySet);
end DuctStaticTrimRespond;