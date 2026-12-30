---
title: kitControl block reference
nav_order: 7
has_children: true
---

# kitControl block reference

Each elementary CDL block class in Buildings v14.0.0 maps to stock Niagara kitControl blocks, an approximate composition, a simulation-only stand-in, or is refused. Pages are generated; do not edit by hand.

Definitions: see [Fidelity glossary](glossary.html).

| Fidelity | Classes |
| --- | ---: |
| exact | 39 |
| approximate | 65 |
| simulation-only | 23 |
| unsupported | 5 |
| total v14 classes | 132 |

## Mapped classes

| CDL class | Fidelity | Page |
| --- | --- | --- |
| Conversions.BooleanToInteger | approximate | [detail](blocks/Conversions-BooleanToInteger.html) |
| Conversions.BooleanToReal | approximate | [detail](blocks/Conversions-BooleanToReal.html) |
| Conversions.IntegerToReal | approximate | [detail](blocks/Conversions-IntegerToReal.html) |
| Conversions.RealToInteger | approximate | [detail](blocks/Conversions-RealToInteger.html) |
| Discrete.FirstOrderHold | approximate | [detail](blocks/Discrete-FirstOrderHold.html) |
| Discrete.Sampler | approximate | [detail](blocks/Discrete-Sampler.html) |
| Discrete.TriggeredMax | simulation-only | [detail](blocks/Discrete-TriggeredMax.html) |
| Discrete.TriggeredMovingMean | simulation-only | [detail](blocks/Discrete-TriggeredMovingMean.html) |
| Discrete.TriggeredSampler | approximate | [detail](blocks/Discrete-TriggeredSampler.html) |
| Discrete.UnitDelay | approximate | [detail](blocks/Discrete-UnitDelay.html) |
| Discrete.ZeroOrderHold | approximate | [detail](blocks/Discrete-ZeroOrderHold.html) |
| Integers.Abs | approximate | [detail](blocks/Integers-Abs.html) |
| Integers.Add | approximate | [detail](blocks/Integers-Add.html) |
| Integers.AddParameter | approximate | [detail](blocks/Integers-AddParameter.html) |
| Integers.Change | simulation-only | [detail](blocks/Integers-Change.html) |
| Integers.Equal | approximate | [detail](blocks/Integers-Equal.html) |
| Integers.Greater | approximate | [detail](blocks/Integers-Greater.html) |
| Integers.GreaterEqual | approximate | [detail](blocks/Integers-GreaterEqual.html) |
| Integers.GreaterEqualThreshold | approximate | [detail](blocks/Integers-GreaterEqualThreshold.html) |
| Integers.GreaterThreshold | approximate | [detail](blocks/Integers-GreaterThreshold.html) |
| Integers.Less | approximate | [detail](blocks/Integers-Less.html) |
| Integers.LessEqual | approximate | [detail](blocks/Integers-LessEqual.html) |
| Integers.LessEqualThreshold | approximate | [detail](blocks/Integers-LessEqualThreshold.html) |
| Integers.LessThreshold | approximate | [detail](blocks/Integers-LessThreshold.html) |
| Integers.Max | approximate | [detail](blocks/Integers-Max.html) |
| Integers.Min | approximate | [detail](blocks/Integers-Min.html) |
| Integers.MultiSum | approximate | [detail](blocks/Integers-MultiSum.html) |
| Integers.Multiply | approximate | [detail](blocks/Integers-Multiply.html) |
| Integers.OnCounter | simulation-only | [detail](blocks/Integers-OnCounter.html) |
| Integers.Sources.Constant | approximate | [detail](blocks/Integers-Sources-Constant.html) |
| Integers.Sources.Pulse | simulation-only | [detail](blocks/Integers-Sources-Pulse.html) |
| Integers.Sources.TimeTable | simulation-only | [detail](blocks/Integers-Sources-TimeTable.html) |
| Integers.Stage | simulation-only | [detail](blocks/Integers-Stage.html) |
| Integers.Subtract | approximate | [detail](blocks/Integers-Subtract.html) |
| Integers.Switch | approximate | [detail](blocks/Integers-Switch.html) |
| Logical.And | exact | [detail](blocks/Logical-And.html) |
| Logical.Change | approximate | [detail](blocks/Logical-Change.html) |
| Logical.Edge | approximate | [detail](blocks/Logical-Edge.html) |
| Logical.FallingEdge | approximate | [detail](blocks/Logical-FallingEdge.html) |
| Logical.Latch | approximate | [detail](blocks/Logical-Latch.html) |
| Logical.MultiAnd | approximate | [detail](blocks/Logical-MultiAnd.html) |
| Logical.MultiOr | approximate | [detail](blocks/Logical-MultiOr.html) |
| Logical.Nand | approximate | [detail](blocks/Logical-Nand.html) |
| Logical.Nor | approximate | [detail](blocks/Logical-Nor.html) |
| Logical.Not | exact | [detail](blocks/Logical-Not.html) |
| Logical.Or | exact | [detail](blocks/Logical-Or.html) |
| Logical.Pre | approximate | [detail](blocks/Logical-Pre.html) |
| Logical.Proof | simulation-only | [detail](blocks/Logical-Proof.html) |
| Logical.Sources.Constant | exact | [detail](blocks/Logical-Sources-Constant.html) |
| Logical.Sources.Pulse | simulation-only | [detail](blocks/Logical-Sources-Pulse.html) |
| Logical.Sources.SampleTrigger | approximate | [detail](blocks/Logical-Sources-SampleTrigger.html) |
| Logical.Sources.TimeTable | simulation-only | [detail](blocks/Logical-Sources-TimeTable.html) |
| Logical.Switch | exact | [detail](blocks/Logical-Switch.html) |
| Logical.Timer | approximate | [detail](blocks/Logical-Timer.html) |
| Logical.TimerAccumulating | simulation-only | [detail](blocks/Logical-TimerAccumulating.html) |
| Logical.Toggle | simulation-only | [detail](blocks/Logical-Toggle.html) |
| Logical.TrueDelay | approximate | [detail](blocks/Logical-TrueDelay.html) |
| Logical.TrueFalseHold | approximate | [detail](blocks/Logical-TrueFalseHold.html) |
| Logical.VariablePulse | simulation-only | [detail](blocks/Logical-VariablePulse.html) |
| Logical.Xor | exact | [detail](blocks/Logical-Xor.html) |
| Psychrometrics.DewPoint_TDryBulPhi | approximate | [detail](blocks/Psychrometrics-DewPoint_TDryBulPhi.html) |
| Psychrometrics.SpecificEnthalpy_TDryBulPhi | approximate | [detail](blocks/Psychrometrics-SpecificEnthalpy_TDryBulPhi.html) |
| Psychrometrics.WetBulb_TDryBulPhi | approximate | [detail](blocks/Psychrometrics-WetBulb_TDryBulPhi.html) |
| Reals.Abs | exact | [detail](blocks/Reals-Abs.html) |
| Reals.Acos | exact | [detail](blocks/Reals-Acos.html) |
| Reals.Add | exact | [detail](blocks/Reals-Add.html) |
| Reals.AddParameter | approximate | [detail](blocks/Reals-AddParameter.html) |
| Reals.Asin | exact | [detail](blocks/Reals-Asin.html) |
| Reals.Atan | exact | [detail](blocks/Reals-Atan.html) |
| Reals.Atan2 | exact | [detail](blocks/Reals-Atan2.html) |
| Reals.Average | exact | [detail](blocks/Reals-Average.html) |
| Reals.Cos | exact | [detail](blocks/Reals-Cos.html) |
| Reals.Derivative | approximate | [detail](blocks/Reals-Derivative.html) |
| Reals.Divide | exact | [detail](blocks/Reals-Divide.html) |
| Reals.Exp | exact | [detail](blocks/Reals-Exp.html) |
| Reals.Greater | exact | [detail](blocks/Reals-Greater.html) |
| Reals.GreaterThreshold | approximate | [detail](blocks/Reals-GreaterThreshold.html) |
| Reals.Hysteresis | approximate | [detail](blocks/Reals-Hysteresis.html) |
| Reals.IntegratorWithReset | simulation-only | [detail](blocks/Reals-IntegratorWithReset.html) |
| Reals.Less | exact | [detail](blocks/Reals-Less.html) |
| Reals.LessThreshold | approximate | [detail](blocks/Reals-LessThreshold.html) |
| Reals.LimitSlewRate | approximate | [detail](blocks/Reals-LimitSlewRate.html) |
| Reals.Limiter | approximate | [detail](blocks/Reals-Limiter.html) |
| Reals.Line | approximate | [detail](blocks/Reals-Line.html) |
| Reals.Log | exact | [detail](blocks/Reals-Log.html) |
| Reals.Log10 | exact | [detail](blocks/Reals-Log10.html) |
| Reals.MatrixGain | exact | [detail](blocks/Reals-MatrixGain.html) |
| Reals.Max | exact | [detail](blocks/Reals-Max.html) |
| Reals.Min | exact | [detail](blocks/Reals-Min.html) |
| Reals.Modulo | approximate | [detail](blocks/Reals-Modulo.html) |
| Reals.MovingAverage | simulation-only | [detail](blocks/Reals-MovingAverage.html) |
| Reals.MultiMax | approximate | [detail](blocks/Reals-MultiMax.html) |
| Reals.MultiMin | approximate | [detail](blocks/Reals-MultiMin.html) |
| Reals.MultiSum | exact | [detail](blocks/Reals-MultiSum.html) |
| Reals.Multiply | exact | [detail](blocks/Reals-Multiply.html) |
| Reals.MultiplyByParameter | approximate | [detail](blocks/Reals-MultiplyByParameter.html) |
| Reals.PID | approximate | [detail](blocks/Reals-PID.html) |
| Reals.PIDWithReset | approximate | [detail](blocks/Reals-PIDWithReset.html) |
| Reals.Ramp | approximate | [detail](blocks/Reals-Ramp.html) |
| Reals.Round | approximate | [detail](blocks/Reals-Round.html) |
| Reals.Sin | exact | [detail](blocks/Reals-Sin.html) |
| Reals.Sort | simulation-only | [detail](blocks/Reals-Sort.html) |
| Reals.Sources.CalendarTime | simulation-only | [detail](blocks/Reals-Sources-CalendarTime.html) |
| Reals.Sources.CivilTime | simulation-only | [detail](blocks/Reals-Sources-CivilTime.html) |
| Reals.Sources.Constant | exact | [detail](blocks/Reals-Sources-Constant.html) |
| Reals.Sources.Pulse | simulation-only | [detail](blocks/Reals-Sources-Pulse.html) |
| Reals.Sources.Ramp | simulation-only | [detail](blocks/Reals-Sources-Ramp.html) |
| Reals.Sources.Sin | simulation-only | [detail](blocks/Reals-Sources-Sin.html) |
| Reals.Sources.TimeTable | simulation-only | [detail](blocks/Reals-Sources-TimeTable.html) |
| Reals.Sqrt | exact | [detail](blocks/Reals-Sqrt.html) |
| Reals.Subtract | exact | [detail](blocks/Reals-Subtract.html) |
| Reals.Switch | approximate | [detail](blocks/Reals-Switch.html) |
| Reals.Tan | exact | [detail](blocks/Reals-Tan.html) |
| Routing.BooleanExtractSignal | exact | [detail](blocks/Routing-BooleanExtractSignal.html) |
| Routing.BooleanExtractor | approximate | [detail](blocks/Routing-BooleanExtractor.html) |
| Routing.BooleanScalarReplicator | exact | [detail](blocks/Routing-BooleanScalarReplicator.html) |
| Routing.BooleanVectorFilter | exact | [detail](blocks/Routing-BooleanVectorFilter.html) |
| Routing.IntegerExtractSignal | exact | [detail](blocks/Routing-IntegerExtractSignal.html) |
| Routing.IntegerExtractor | approximate | [detail](blocks/Routing-IntegerExtractor.html) |
| Routing.IntegerScalarReplicator | exact | [detail](blocks/Routing-IntegerScalarReplicator.html) |
| Routing.IntegerVectorFilter | exact | [detail](blocks/Routing-IntegerVectorFilter.html) |
| Routing.RealExtractSignal | exact | [detail](blocks/Routing-RealExtractSignal.html) |
| Routing.RealExtractor | approximate | [detail](blocks/Routing-RealExtractor.html) |
| Routing.RealScalarReplicator | exact | [detail](blocks/Routing-RealScalarReplicator.html) |
| Routing.RealVectorFilter | exact | [detail](blocks/Routing-RealVectorFilter.html) |
| Utilities.Assert | approximate | [detail](blocks/Utilities-Assert.html) |
| Utilities.SunRiseSet | simulation-only | [detail](blocks/Utilities-SunRiseSet.html) |

Unsupported classes are listed on the [unsupported](unsupported.html) page.
