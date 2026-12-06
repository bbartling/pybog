within FlattenCases;
block Collision "gai_1 and gai[1] would both export as gai_1"
  Buildings.Controls.OBC.CDL.Interfaces.RealInput u;
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y1;
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y2;
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gai_1(k=1);
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gai[1](each k=2);
equation
  connect(u, gai_1.u);
  connect(u, gai[1].u);
  connect(gai_1.y, y1);
  connect(gai[1].y, y2);
end Collision;
