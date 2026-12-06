within FlattenCases;
block ArrayMods "each, element-wise and summed array modifications"
  parameter Real a[2]={1,2}+{3,4};
  Buildings.Controls.OBC.CDL.Interfaces.RealInput u[2];
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y1[2];
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y2[2];
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y3[2];
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y4[2];
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter eacGai[2](each k=5);
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter eleGai[2](k={1,2});
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter sumGai[2](k=a);
  Buildings.Controls.OBC.CDL.Reals.MultiSum mulSum[2](each nin=2, each k={10,20});
equation
  connect(u, eacGai.u);
  connect(u, eleGai.u);
  connect(u, sumGai.u);
  connect(eacGai.y, y1);
  connect(eleGai.y, y2);
  connect(sumGai.y, y3);
  connect(u, mulSum[1].u);
  connect(u, mulSum[2].u);
  connect(mulSum.y, y4);
end ArrayMods;
