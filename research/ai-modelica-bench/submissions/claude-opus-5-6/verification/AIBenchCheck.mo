package AIBenchCheck "Open-loop drivers for the AIBench submissions"

  model T1 "Rise, dip inside the deadband, fall, partial rise inside the deadband"
    AIBench.CoolingEnable dut;
  equation
    dut.TOut = if time < 1000 then 285.15 + 0.01*time
      elseif time < 1500 then 295.15 - 0.01*(time - 1000)
      elseif time < 1600 then 290.15 + 0.01*(time - 1500)
      elseif time < 2000 then 291.15 - 0.01*(time - 1600)
      elseif time < 2300 then 287.15 + 0.01*(time - 2000)
      else 290.15;
  end T1;

  model T2 "Short pulses, short gaps, chatter, and a start with the request on"
    AIBench.PumpMinOnOff dut;
    AIBench.PumpMinOnOff dutIni "Request is on at time zero";
  equation
    dut.uReq = (time >= 1000 and time < 1010) or (time >= 1310 and time < 3000)
      or (time >= 3050 and time < 3100) or (time >= 5000 and mod(time, 20) < 10 and time < 6000);
    dutIni.uReq = time < 50 or time >= 400;
  end T2;

  model T3 "Aligned start, unaligned start, start at time zero"
    AIBench.DuctStaticTrimRespond dut;
    AIBench.DuctStaticTrimRespond dutOff "Start between time steps";
    AIBench.DuctStaticTrimRespond dutIni "Fan proven on at time zero";
    Integer n;
  equation
    n = if time < 2460 then 0 elseif time < 2700 then 3 elseif time < 2940 then 4
      elseif time < 5820 then 7 elseif time < 6060 then 2 else 0;
    dut.nReq = n;
    dutOff.nReq = n;
    dutIni.nReq = n;
    dut.uDevSta = time >= 240 and time < 12030 or time >= 12600;
    dutOff.uDevSta = time >= 310 and time < 12030 or time >= 12070;
    dutIni.uDevSta = true;
  end T3;

  model T4 "Sweep of temperature and demand, including demand outside 0 to 1"
    AIBench.SupplyAirTempReset dut;
    Real TMax = min(291.15, max(285.95, 291.15 - 5.2*(dut.TOut - 289.15)/5));
    Real ref = min(291.15, max(285.95, TMax - dut.uCooDem*(TMax - 285.95)));
    Real err = abs(dut.TSupSet - ref);
  equation
    dut.TOut = 285.15 + 0.013*time;
    dut.uCooDem = 0.5 + 0.7*sin(time/17);
  end T4;

  model T5 "High load before enable, interrupted conditions, disable in stage 2"
    AIBench.ChillerStaging2 dut;
    AIBench.ChillerStaging2 dutIni "Enabled with high load at time zero";
  equation
    dut.uEna = time >= 1000 and time < 9000 or time >= 9100 and time < 13000;
    dut.uPlr = if time < 2500 then 0.95
      elseif time < 3300 then 0.30
      elseif time < 3310 then 0.50
      elseif time < 4500 then 0.30
      elseif time < 5300 then 0.95
      elseif time < 5301 then 0.89
      elseif time < 11000 then 0.95
      else 0.30;
    dutIni.uEna = true;
    dutIni.uPlr = 0.95;
  end T5;

  model T6 "Alternation, disabled time, single faults and a double fault"
    AIBench.LeadLagPumps dut;
    constant Real d=86400;
  equation
    dut.uEna = time >= 1*d and time < 4*d or time >= 6*d;
    dut.uFau1 = time >= 2*d and time < 2.5*d or time >= 11*d and time < 13*d;
    dut.uFau2 = time >= 12*d and time < 14*d or time >= 30*d and time < 32*d;
  end T6;
end AIBenchCheck;
