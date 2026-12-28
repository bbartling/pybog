within PyBogExamples;
model OccupiedCoolingSetpointCheck
  "Drive OccupiedCoolingSetpoint through occupied and unoccupied periods"
  OccupiedCoolingSetpoint seq;
  Buildings.Controls.OBC.CDL.Logical.Sources.TimeTable uOcc(
    table=[0,0; 1,1; 3,0; 4,0],
    period=4)
    "Occupancy";
equation
  connect(uOcc.y[1], seq.uOcc);
end OccupiedCoolingSetpointCheck;
