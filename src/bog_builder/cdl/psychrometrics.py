"""Official CDL psychrometric formulae (Buildings.Controls.OBC.CDL.Psychrometrics)."""

from __future__ import annotations

import math

# Dew-point coefficients from CDL.Psychrometrics.DewPoint_TDryBulPhi.
_C14 = 6.54
_C15 = 14.526
_C16 = 0.7389
_C17 = 0.09486
_C18 = 0.4569
_P_ATM = 101325.0
_K_DRY = 0.6219647130774989


def saturation_pressure(t_sat: float) -> float:
    """Saturation pressure in Pa for moist air (official liquid / ice branches)."""
    tc = t_sat - 273.16
    if tc >= 0:
        return 611.657 * math.exp(17.2799 - 4102.99 / (t_sat - 35.719))
    p_sat = -5674.5359 + tc * (
        6394.6665
        + tc
        * (
            -3337.46045967
            + tc * (247.4965224 + tc * (0.02588405 + tc / 1.61116815e-5))
        )
    )
    return math.exp(p_sat)


def wet_bulb_tdrybul_phi(t_dry_bul: float, phi: float, *, uni_con: float = 1.0) -> float:
    """CDL WetBulb_TDryBulPhi. T in Kelvin, phi in 0..1, result in Kelvin."""
    t_dry_c = t_dry_bul - 273.15
    rh_per = 100.0 * phi
    return (
        273.15
        + t_dry_c * uni_con * math.atan(0.151977 * math.sqrt(rh_per + 8.313659))
        + uni_con
        * (
            math.atan(t_dry_c + rh_per)
            - math.atan(rh_per - 1.676331)
            + 0.00391838 * (rh_per ** 1.5) * math.atan(0.023101 * rh_per)
        )
        - 4.686035
    )


def dew_point_tdrybul_phi(t_dry_bul: float, phi: float) -> float:
    """CDL DewPoint_TDryBulPhi. T in Kelvin, phi in 0..1, result in Kelvin."""
    p_w = max(phi * saturation_pressure(t_dry_bul), 1e-12)
    alpha = math.log(p_w / 1000.0)
    return (
        _C14
        + _C15 * alpha
        + _C16 * alpha**2
        + _C17 * alpha**3
        + _C18 * (p_w / 1000.0) ** 0.1984
        + 273.15
    )


def specific_enthalpy_tdrybul_phi(t_dry_bul: float, phi: float) -> float:
    """CDL SpecificEnthalpy_TDryBulPhi. T in Kelvin, phi in 0..1, h in J/kg."""
    t_dry_c = t_dry_bul - 273.15
    p_w = phi * saturation_pressure(t_dry_bul)
    w = (_K_DRY * p_w) / (_P_ATM - p_w)
    return 1006.0 * t_dry_c + w * (2_501_014.5 + 1860.0 * t_dry_c)
