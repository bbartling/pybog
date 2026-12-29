within PyBogExamples;
block OccupiedCoolingSetpoint
  "Select the occupied or unoccupied cooling setpoint"
  parameter Real TOccupied=74
    "Occupied cooling setpoint (degF)";
  parameter Real TUnoccupied=82
    "Unoccupied cooling setpoint (degF)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput uOcc
    "True when the space is occupied";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput TSp
    "Cooling setpoint (degF)";
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant occupied(final k=TOccupied);
  Buildings.Controls.OBC.CDL.Reals.Sources.Constant unoccupied(final k=TUnoccupied);
  Buildings.Controls.OBC.CDL.Reals.Switch swi
    "Occupied setpoint when uOcc is true";
equation
  connect(occupied.y, swi.u1);
  connect(uOcc, swi.u2);
  connect(unoccupied.y, swi.u3);
  connect(swi.y, TSp);
end OccupiedCoolingSetpoint;
