within AIBench;
block ChillerStaging2 "T5 two-stage chiller staging (CDL timers)"
  parameter Real tDelay=900 "Hold and sustain time (s)";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput uPlr "Plant part-load ratio";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uEna "Plant enabled";
  Buildings.Controls.OBC.CDL.Interfaces.IntegerOutput ySta "Stages enabled 0..2";
  Buildings.Controls.OBC.CDL.Integers.Stage st(
    final n=2,
    final holdDuration=tDelay,
    final pre_y_start=1)
    "Two stages with hold (thresholds at PLR 0.5 and 1.0)";
  Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter scale(
    final k=1/0.9)
    "Map PLR>0.9 to stage-up band";
  Buildings.Controls.OBC.CDL.Integers.Switch pick "Zero when disabled";
  Buildings.Controls.OBC.CDL.Integers.Sources.Constant zero(final k=0);
  Buildings.Controls.OBC.CDL.Logical.Not dis;
equation
  connect(uEna, dis.u);
  connect(uPlr, scale.u);
  connect(scale.y, st.u);
  connect(dis.y, pick.u2);
  connect(zero.y, pick.u1);
  connect(st.y, pick.u3);
  connect(pick.y, ySta);
end ChillerStaging2;