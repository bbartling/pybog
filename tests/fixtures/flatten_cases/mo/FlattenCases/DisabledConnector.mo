within FlattenCases;
block DisabledConnector "Connections to a disabled child connector are removed"
  Buildings.Controls.OBC.CDL.Interfaces.RealInput a;
  Buildings.Controls.OBC.CDL.Interfaces.RealInput b;
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y;
  FlattenCases.Child chi(have_u=false);
equation
  connect(a, chi.u);
  connect(b, chi.u);
  connect(b, chi.v);
  connect(chi.y, y);
end DisabledConnector;
