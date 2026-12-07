within FlattenCases;
block Child "Composite with a conditional input"
  parameter Boolean have_u=false;
  Buildings.Controls.OBC.CDL.Interfaces.RealInput u if have_u;
  Buildings.Controls.OBC.CDL.Interfaces.RealInput v;
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y;
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter gai(k=1);
equation
  connect(v, gai.u);
  connect(gai.y, y);
end Child;
