within AIBench;
block DuctStaticTrimRespond "T3 duct static pressure trim and respond (G36 Generic.TrimAndRespond)"
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uDevSta "Fan proven on";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerInput nReq "Zone pressure requests";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput ySet(unit="Pa") "Duct static setpoint (Pa)";
  Buildings.Controls.OBC.ASHRAE.G36.Generic.TrimAndRespond tr(
    final iniSet=125,
    final minSet=25,
    final maxSet=375,
    final delTim=600,
    final samplePeriod=120,
    final numIgnReq=2,
    final triAmo=-12,
    final resAmo=15,
    final maxRes=32,
    final have_hol=false)
    "ASHRAE G36 Generic.TrimAndRespond composed from CDL elementary blocks";
equation
  connect(nReq, tr.numOfReq);
  connect(uDevSta, tr.uDevSta);
  connect(tr.y, ySet);
end DuctStaticTrimRespond;