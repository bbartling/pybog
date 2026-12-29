within PyBogExamples;
model NotCdl
  "Valid Modelica that is outside the CDL subset"
  Real x(start=0);
equation
  der(x) = 1;
end NotCdl;
