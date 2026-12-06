within FlattenCases;
block Base "Gain set by a parameter"
  parameter Real k=1 "Gain";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput u;
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y;
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gai(final k=k);
equation
  connect(u, gai.u);
  connect(gai.y, y);
end Base;
