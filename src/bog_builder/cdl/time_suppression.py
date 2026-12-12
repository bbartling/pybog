"""Official ASHRAE G36 Generic.TimeSuppression algorithm.

Ported from normalframework/obc (ISC per that package's package.json),
the TimeSuppression JS factory under Buildings/Controls/OBC/ASHRAE/G36.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


def _round_sample(time: float, period: float) -> float:
    return round(time / period) * period


@dataclass
class TimeSuppressionState:
    """One CDL TimeSuppression instance, stepped once per simulation evaluate()."""

    cha_rat: float = 540.0
    dt_hys: float = 0.25
    max_tim: float = 1800.0
    sample_period: float = 120.0
    initialized: bool = False
    sam_y: float = 0.0
    sam_next: float = 0.0
    udel_y: float = 0.0
    udel_prev: float = 0.0
    udel_next: float = 0.0
    trudel_y: bool = False
    trudel_prev: bool = False
    trudel_tnext: float = 0.0
    trudel_tpast: float = 0.0
    gre_y: bool = False
    lat_y: bool = False
    edg_prev: bool = False
    tim_entry: float = 0.0
    tim_prev_u: bool = False
    tri0_y: float = 0.0
    tri1_y: float = 0.0
    tri0_prev_trig: bool = False
    tri1_prev_trig: bool = False
    lat1_y: bool = False
    y: bool = True

    def step(self, t_set: float, t_zon: float, time: float, dt: float) -> bool:
        period = self.sample_period
        if period <= 0:
            raise ValueError("TimeSuppression samplePeriod must be positive")
        dt_step = max(dt, 1e-15)
        initial = not self.initialized

        # Discrete.Sampler
        if initial:
            self.sam_y = t_set
            self.sam_next = _round_sample(time, period) + period
        elif time >= self.sam_next:
            self.sam_next += period
            self.sam_y = t_set
        sam_y = self.sam_y

        # Discrete.UnitDelay (y_start = 0)
        if initial or time >= self.udel_next:
            if initial:
                self.udel_next = _round_sample(time, period)
                self.udel_prev = 0.0
            self.udel_y = self.udel_prev
            self.udel_prev = sam_y
            self.udel_next += period
        uni_del = self.udel_y

        sub1 = sam_y - uni_del

        # Logical.TrueDelay(delayOnInit=True, delayTime=samplePeriod), u=True
        u_true = True
        t_past = time - 1000.0
        if initial:
            self.trudel_tpast = t_past
            self.trudel_tnext = time + period
            self.trudel_y = False
        else:
            if u_true and not self.trudel_prev:
                self.trudel_tnext = time + period
                self.trudel_y = period <= 0
            elif (not u_true) and self.trudel_prev:
                self.trudel_tnext = self.trudel_tpast
                self.trudel_y = False
            elif time >= self.trudel_tnext:
                self.trudel_tnext = self.trudel_tpast
                self.trudel_y = u_true
        self.trudel_prev = u_true
        tru_del = self.trudel_y

        # Reals.Switch: y = u2 ? u1 : u3
        swi = sub1 if tru_del else 0.0
        abs1 = abs(swi)

        # Reals.GreaterThreshold(h=0.5*dTHys, t=dTHys)
        thr_t = self.dt_hys
        thr_h = 0.5 * self.dt_hys
        if thr_h >= 1e-10:
            rising = (not self.gre_y) and abs1 > thr_t
            falling = self.gre_y and abs1 <= thr_t - thr_h
            self.gre_y = rising or ((not falling) and self.gre_y)
        else:
            self.gre_y = abs1 > thr_t
        gre = self.gre_y

        # Logical.Latch (clr default false)
        self.lat_y = bool(self.lat_y or gre)
        lat = self.lat_y

        # Logical.Edge
        edg = lat and not self.edg_prev
        self.edg_prev = lat

        # Logical.Timer (t default 0); y is elapsed time while u is true
        if initial:
            self.tim_entry = time
            self.tim_prev_u = lat
        elif lat and not self.tim_prev_u:
            self.tim_entry = time
        self.tim_prev_u = lat
        tim_y = (time - self.tim_entry) if lat else 0.0

        # Discrete.TriggeredSampler (y_start = 0)
        if edg and not self.tri0_prev_trig:
            self.tri0_y = t_set
        if edg and not self.tri1_prev_trig:
            self.tri1_y = t_zon
        self.tri0_prev_trig = edg
        self.tri1_prev_trig = edg
        tem_dif = self.tri0_y - self.tri1_y
        abs2 = abs(tem_dif)
        gai = self.cha_rat * abs2
        sup_tim = min(gai, self.max_tim)
        pas_sup = tim_y > sup_tim

        # Logical.Latch with clr=edg, u=pas_sup
        if edg:
            self.lat1_y = False
        else:
            self.lat1_y = bool(self.lat1_y or pas_sup)

        # Logical.Switch: u1=lat1, u2=lat, u3=True
        y = self.lat1_y if lat else True
        self.initialized = True
        self.y = y
        del dt_step  # TrueDelay uses scheduled times, not dt, matching the official JS.
        return y


def state_from_props(props: dict[str, Any]) -> TimeSuppressionState:
    return TimeSuppressionState(
        cha_rat=float(props.get("chaRat", 540.0)),
        dt_hys=float(props.get("dTHys", 0.25)),
        max_tim=float(props.get("maxTim", 1800.0)),
        sample_period=float(props.get("samplePeriod", 120.0)),
    )
