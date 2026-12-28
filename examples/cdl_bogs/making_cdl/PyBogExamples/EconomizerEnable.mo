within PyBogExamples;
block EconomizerEnable
  "Enable the economizer when the fan is on and outdoor air is cooler than return air"
  parameter Real dTOn=2
    "Enable when return air minus outdoor air rises above this difference (degF)";
  parameter Real dTOff=1
    "Disable when return air minus outdoor air falls below this difference (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uFan
    "True when the supply fan is on";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TOa
    "Outdoor air temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput TRet
    "Return air temperature (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput yEco
    "Economizer enable";
  Buildings.Controls.OBC.CDL.Reals.Subtract dif
    "Return air minus outdoor air";
  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(
    final uLow=dTOff,
    final uHigh=dTOn)
    "Deadband on the temperature difference";
  Buildings.Controls.OBC.CDL.Logical.And and2
    "Fan on and outdoor air cool enough";
equation
  connect(TRet, dif.u1);
  connect(TOa, dif.u2);
  connect(dif.y, hys.u);
  connect(hys.y, and2.u1);
  connect(uFan, and2.u2);
  connect(and2.y, yEco);
end EconomizerEnable;
