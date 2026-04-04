"""
thermal_model.py

Public example implementation of a segmented wind-turbine-tower thermal model.

Confidentiality notice
----------------------
This public version provides the computational framework used in the study.
For confidentiality reasons, the actual project-specific wind turbine tower
geometry and design parameters are NOT disclosed here.

The geometric, segment-wise, and material-related values included in this file
are illustrative placeholder values only. They are provided solely to
demonstrate the modeling workflow and must be replaced with user-specific
real data before applying the model to a real wind turbine tower (WTT) case.

Main outputs
------------
This module computes:
1. Internal convective thermal resistance, Rin
2. External convective thermal resistance, Rout
3. Wall conduction resistance, Rwall

Notes
-----
- Temperatures are treated in degrees Celsius for interpolation purposes.
- Length inputs are defined in mm and converted internally to SI units.
- The current implementation uses placeholder geometry and segment properties.
- This file is suitable for public repository release as a sanitized example.

Author: Mehdi Ahmadi
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from matplotlib import cm


# ============================================================================
# 1. AIR PROPERTY DATA
# ============================================================================

AIR_DATA = {
    -23: {"rho": 1.4230, "nu": 1.320e-5, "Pr": 0.7400, "k": 0.0223},
    -13: {"rho": 1.3590, "nu": 1.394e-5, "Pr": 0.7350, "k": 0.0235},
    -3:  {"rho": 1.2980, "nu": 1.470e-5, "Pr": 0.7285, "k": 0.0248},
    7:   {"rho": 1.2770, "nu": 1.495e-5, "Pr": 0.7260, "k": 0.0252},
    17:  {"rho": 1.2380, "nu": 1.512e-5, "Pr": 0.7230, "k": 0.0255},
    27:  {"rho": 1.2070, "nu": 1.542e-5, "Pr": 0.7150, "k": 0.0259},
    37:  {"rho": 1.1770, "nu": 1.570e-5, "Pr": 0.7070, "k": 0.0262},
    47:  {"rho": 1.1190, "nu": 1.606e-5, "Pr": 0.7050, "k": 0.0273},
    57:  {"rho": 1.0650, "nu": 1.642e-5, "Pr": 0.7030, "k": 0.0285},
    67:  {"rho": 1.0290, "nu": 1.732e-5, "Pr": 0.7030, "k": 0.0295},
    77:  {"rho": 1.0100, "nu": 1.776e-5, "Pr": 0.7020, "k": 0.0300},
    87:  {"rho": 0.9950, "nu": 1.820e-5, "Pr": 0.7020, "k": 0.0305},
    127: {"rho": 0.8711, "nu": 2.080e-5, "Pr": 0.6920, "k": 0.0385},
}


def interpolate_air_property(T: float, air_data: dict[int, dict[str, float]] = AIR_DATA) -> dict[str, float]:
    """
    Linearly interpolate air properties at temperature T.

    Parameters
    ----------
    T : float
        Temperature in °C.
    air_data : dict
        Dictionary of tabulated air properties keyed by temperature.

    Returns
    -------
    dict
        Interpolated air properties with keys: rho, nu, Pr, k.
    """
    known_temps = sorted(air_data.keys())

    if T <= known_temps[0]:
        return air_data[known_temps[0]]
    if T >= known_temps[-1]:
        return air_data[known_temps[-1]]

    T_low, T_high = known_temps[0], known_temps[-1]
    for i in range(len(known_temps) - 1):
        low = known_temps[i]
        high = known_temps[i + 1]
        if low <= T <= high:
            T_low, T_high = low, high
            break

    frac = (T - T_low) / (T_high - T_low)
    return {
        prop: air_data[T_low][prop] + frac * (air_data[T_high][prop] - air_data[T_low][prop])
        for prop in air_data[T_low]
    }


# ============================================================================
# 2. PUBLIC PLACEHOLDER GEOMETRY AND MATERIAL DATA
# ============================================================================

# Segment numbering example: [27, 26, ..., 3]
SEGMENT_IDS = np.arange(27, 2, -1)
N_SEGMENTS = len(SEGMENT_IDS)

# --------------------------------------------------------------------------
# IMPORTANT:
# These are PLACEHOLDER values only.
# Replace them with your real WTT geometry in private/internal use.
# --------------------------------------------------------------------------

# Example segment heights in mm
SEGMENT_HEIGHTS_MM = np.full(N_SEGMENTS, 4000.0)
SEGMENT_HEIGHTS_MM[-1] = 12000.0  # example larger lower/base segment

# Example overall tower diameter variation (placeholder)
D_TOP_MM = 4200.0
D_BOTTOM_MM = 9000.0

# Example special base segment geometry (placeholder)
BASE_SEGMENT_ID = 3
BASE_SEGMENT_FIXED_DIAMETER_MM = 3200.0

# Total tower height
H_TOTAL_MM = SEGMENT_HEIGHTS_MM.sum()

# Example material assignment
SEGMENT_MATERIAL = np.empty(N_SEGMENTS, dtype=object)
SEGMENT_MATERIAL[SEGMENT_IDS >= 24] = "Concrete_A"
SEGMENT_MATERIAL[(SEGMENT_IDS <= 23) & (SEGMENT_IDS >= 18)] = "Concrete_B"
SEGMENT_MATERIAL[(SEGMENT_IDS <= 17) & (SEGMENT_IDS >= 10)] = "Concrete_C"
SEGMENT_MATERIAL[(SEGMENT_IDS <= 9) & (SEGMENT_IDS >= 4)] = "Concrete_D"
SEGMENT_MATERIAL[SEGMENT_IDS == 3] = "Steel"

# Example wall thicknesses in mm
SEGMENT_THICKNESS_MM = np.zeros(N_SEGMENTS)
SEGMENT_THICKNESS_MM[SEGMENT_IDS >= 18] = 30.0
SEGMENT_THICKNESS_MM[(SEGMENT_IDS <= 17) & (SEGMENT_IDS >= 9)] = 35.0
SEGMENT_THICKNESS_MM[(SEGMENT_IDS <= 8) & (SEGMENT_IDS >= 5)] = 40.0
SEGMENT_THICKNESS_MM[SEGMENT_IDS == 4] = 45.0
SEGMENT_THICKNESS_MM[SEGMENT_IDS == 3] = 50.0

# Example thermal conductivities in W/(m·K)
MATERIAL_K_MAP = {
    "Concrete_A": 1.7,
    "Concrete_B": 1.7,
    "Concrete_C": 1.7,
    "Concrete_D": 2.0,
    "Steel": 50.0,
}


def interpolate_diameter(
    z_mm: float,
    z_top_mm: float,
    z_bottom_mm: float,
    d_top_mm: float,
    d_bottom_mm: float,
    seg_id: int | None = None,
) -> float:
    """
    Interpolate tower diameter along tower height.

    A placeholder special case is used for the base segment.

    Parameters
    ----------
    z_mm : float
        Axial position along tower height in mm.
    z_top_mm : float
        Top reference axial coordinate in mm.
    z_bottom_mm : float
        Bottom reference axial coordinate in mm.
    d_top_mm : float
        Tower diameter at the top in mm.
    d_bottom_mm : float
        Tower diameter at the bottom in mm.
    seg_id : int or None
        Segment ID.

    Returns
    -------
    float
        Interpolated segment diameter in mm.
    """
    if seg_id == BASE_SEGMENT_ID:
        return BASE_SEGMENT_FIXED_DIAMETER_MM

    frac = (z_mm - z_top_mm) / (z_bottom_mm - z_top_mm)
    return d_top_mm + frac * (d_bottom_mm - d_top_mm)


# Reynolds correlation ranges: (Re_min, Re_max, C, m)
RE_RANGES = [
    (0.4, 4.0, 0.989, 0.330),
    (4.0, 40.0, 0.911, 0.385),
    (40.0, 4000.0, 0.683, 0.466),
    (4000.0, 40000.0, 0.193, 0.618),
    (40000.0, np.inf, 0.027, 0.805),
]


def get_re_correlation_constants(reynolds_number: float) -> tuple[float, float]:
    """
    Return the correlation constants C and m based on Reynolds number.
    """
    for re_min, re_max, c_val, m_val in RE_RANGES:
        if re_min <= reynolds_number < re_max:
            return c_val, m_val
    return 0.027, 0.805


# ============================================================================
# 3. INTERNAL CONVECTION: RIN
# ============================================================================

T_IN_RANGE = range(-23, 127)   # °C
MASS_FLOW_RANGE = range(1, 140)  # kg/s

RIN = {}  # RIN[(T, m_flow, seg_id)] = R_in


def compute_rin_lookup() -> dict[tuple[int, int, int], float]:
    """
    Precompute internal convective resistance lookup table.

    Returns
    -------
    dict
        Dictionary with keys (T, m_flow, seg_id) and values R_in [K/W].
    """
    rin = {}

    for T in T_IN_RANGE:
        props = interpolate_air_property(T)
        rho = props["rho"]
        nu = props["nu"]
        pr = props["Pr"]
        k_air = props["k"]

        for m_flow in MASS_FLOW_RANGE:
            z_top = 0.0

            for i, seg_id in enumerate(SEGMENT_IDS):
                seg_h_mm = SEGMENT_HEIGHTS_MM[i]
                z_mid_mm = z_top + 0.5 * seg_h_mm
                d_mid_mm = interpolate_diameter(
                    z_mm=z_mid_mm,
                    z_top_mm=0.0,
                    z_bottom_mm=H_TOTAL_MM,
                    d_top_mm=D_TOP_MM,
                    d_bottom_mm=D_BOTTOM_MM,
                    seg_id=seg_id,
                )

                seg_h_m = seg_h_mm / 1000.0
                d_mid_m = d_mid_mm / 1000.0

                flow_area = np.pi * d_mid_m**2 / 4.0
                velocity = m_flow / (rho * flow_area)
                reynolds = velocity * d_mid_m / nu

                c_val, m_val = get_re_correlation_constants(reynolds)
                nusselt = c_val * (reynolds**m_val) * (pr ** (1.0 / 3.0))
                h_in = nusselt * k_air / d_mid_m

                lateral_area = np.pi * d_mid_m * seg_h_m
                r_in = 1.0 / (h_in * lateral_area)

                rin[(T, m_flow, seg_id)] = r_in
                z_top += seg_h_mm

    return rin


def get_rin_safe(
    T: float,
    m_flow: float,
    seg_id: int,
    rin_lookup: dict[tuple[int, int, int], float],
) -> float:
    """
    Safely retrieve internal convective resistance from lookup table
    using rounded and bounded inputs.
    """
    T_rounded = int(round(T))
    m_rounded = int(round(m_flow))

    T_rounded = max(min(T_IN_RANGE), min(max(T_IN_RANGE), T_rounded))
    m_rounded = max(min(MASS_FLOW_RANGE), min(max(MASS_FLOW_RANGE), m_rounded))

    key = (T_rounded, m_rounded, seg_id)
    if key not in rin_lookup:
        raise KeyError(f"No Rin found for T={T_rounded}, m={m_rounded}, segment={seg_id}")

    return rin_lookup[key]


# ============================================================================
# 4. EXTERNAL CONVECTION: ROUT
# ============================================================================

T_OUT_RANGE = range(-20, 50)  # °C
V_OUT_RANGE = np.round(np.arange(0.1, 30.1, 0.1), 1)  # m/s

ALPHA_WIND_PROFILE = 0.14  # example wind profile exponent

ROUT = {}  # ROUT[(T, V_ref, seg_id)] = R_out


def get_reference_height_of_segment(seg_target_id: int) -> float:
    """
    Return the center height of the reference segment in meters.
    """
    indices = np.where(SEGMENT_IDS == seg_target_id)[0]
    if len(indices) == 0:
        raise ValueError(f"Segment ID {seg_target_id} not found.")

    seg_index = indices[0]
    z_top = 0.0
    for i in range(seg_index):
        z_top += SEGMENT_HEIGHTS_MM[i]

    seg_center_mm = z_top + 0.5 * SEGMENT_HEIGHTS_MM[seg_index]
    return seg_center_mm / 1000.0


def compute_rout_lookup(reference_segment_id: int = 3) -> dict[tuple[int, float, int], float]:
    """
    Precompute external convective resistance lookup table.

    Parameters
    ----------
    reference_segment_id : int
        Segment ID at which the reference wind speed is defined.

    Returns
    -------
    dict
        Dictionary with keys (T, V_ref, seg_id) and values R_out [K/W].
    """
    rout = {}
    z_ref_m = get_reference_height_of_segment(reference_segment_id)

    for T in T_OUT_RANGE:
        props = interpolate_air_property(T)
        nu = props["nu"]
        pr = props["Pr"]
        k_air = props["k"]

        for v_ref in V_OUT_RANGE:
            z_top = 0.0

            for i, seg_id in enumerate(SEGMENT_IDS):
                seg_h_mm = SEGMENT_HEIGHTS_MM[i]
                z_mid_mm = z_top + 0.5 * seg_h_mm
                z_mid_m = z_mid_mm / 1000.0

                d_mid_mm = interpolate_diameter(
                    z_mm=z_mid_mm,
                    z_top_mm=0.0,
                    z_bottom_mm=H_TOTAL_MM,
                    d_top_mm=D_TOP_MM,
                    d_bottom_mm=D_BOTTOM_MM,
                    seg_id=seg_id,
                )

                t_wall_mm = SEGMENT_THICKNESS_MM[i]
                d_outer_mm = d_mid_mm + 2.0 * t_wall_mm

                d_outer_m = d_outer_mm / 1000.0
                seg_h_m = seg_h_mm / 1000.0

                v_seg = v_ref * (z_mid_m / z_ref_m) ** ALPHA_WIND_PROFILE
                reynolds = v_seg * d_outer_m / nu

                c_val, m_val = get_re_correlation_constants(reynolds)
                nusselt = c_val * (reynolds**m_val) * (pr ** (1.0 / 3.0))
                h_out = nusselt * k_air / d_outer_m

                lateral_area = np.pi * d_outer_m * seg_h_m
                r_out = 1.0 / (h_out * lateral_area)

                rout[(T, float(v_ref), seg_id)] = r_out
                z_top += seg_h_mm

    return rout


def get_rout_safe(
    T: float,
    v_ref: float,
    seg_id: int,
    rout_lookup: dict[tuple[int, float, int], float],
) -> float:
    """
    Safely retrieve external convective resistance from lookup table
    using rounded and bounded inputs.
    """
    T_rounded = int(round(T))
    V_rounded = round(v_ref * 10.0) / 10.0

    T_rounded = max(min(T_OUT_RANGE), min(max(T_OUT_RANGE), T_rounded))
    V_rounded = max(float(min(V_OUT_RANGE)), min(float(max(V_OUT_RANGE)), V_rounded))

    key = (T_rounded, V_rounded, seg_id)
    if key not in rout_lookup:
        raise KeyError(f"No Rout found for T={T_rounded}, V={V_rounded}, segment={seg_id}")

    return rout_lookup[key]


# ============================================================================
# 5. WALL CONDUCTION RESISTANCE
# ============================================================================

def compute_wall_resistance() -> dict[int, float]:
    """
    Compute conduction resistance for each segment wall.

    Returns
    -------
    dict
        Dictionary with key=segment ID and value=R_wall [K/W].
    """
    segment_r_wall = {}
    z_top_segment = 0.0

    for i, seg_id in enumerate(SEGMENT_IDS):
        seg_h_mm = SEGMENT_HEIGHTS_MM[i]
        material = SEGMENT_MATERIAL[i]
        k_seg = MATERIAL_K_MAP[material]

        z_mid_segment = z_top_segment + 0.5 * seg_h_mm
        d_mid_mm = interpolate_diameter(
            z_mm=z_mid_segment,
            z_top_mm=0.0,
            z_bottom_mm=H_TOTAL_MM,
            d_top_mm=D_TOP_MM,
            d_bottom_mm=D_BOTTOM_MM,
            seg_id=seg_id,
        )

        seg_h_m = seg_h_mm / 1000.0
        d_mid_m = d_mid_mm / 1000.0
        thickness_m = SEGMENT_THICKNESS_MM[i] / 1000.0

        r_in = 0.5 * d_mid_m
        r_out = r_in + thickness_m

        r_segment = np.log(r_out / r_in) / (2.0 * np.pi * k_seg * seg_h_m)
        segment_r_wall[seg_id] = r_segment

        z_top_segment += seg_h_mm

    return segment_r_wall


# ============================================================================
# 6. OPTIONAL PLOTTING UTILITIES
# ============================================================================

def plot_rin_surfaces(rin_lookup: dict[tuple[int, int, int], float], segments_to_plot: list[int] | None = None) -> None:
    """
    Plot 3D surfaces of Rin versus temperature and mass flow for selected segments.
    """
    if segments_to_plot is None:
        segments_to_plot = [27, 15, 3]

    T_vals = np.array(list(T_IN_RANGE))
    m_vals = np.array(list(MASS_FLOW_RANGE))
    T_grid, m_grid = np.meshgrid(T_vals, m_vals, indexing="ij")

    for seg_id in segments_to_plot:
        r_grid = np.zeros_like(T_grid, dtype=float)

        for i, T in enumerate(T_IN_RANGE):
            for j, m in enumerate(MASS_FLOW_RANGE):
                r_grid[i, j] = rin_lookup[(T, m, seg_id)]

        fig = plt.figure(figsize=(10, 6))
        ax = fig.add_subplot(111, projection="3d")
        surf = ax.plot_surface(T_grid, m_grid, r_grid, cmap=cm.viridis, edgecolor="none")

        ax.set_title(f"Rin vs Temperature and Mass Flow (Segment {seg_id})")
        ax.set_xlabel("Temperature (°C)")
        ax.set_ylabel("Mass Flow Rate (kg/s)")
        ax.set_zlabel("Rin (K/W)")
        fig.colorbar(surf, ax=ax, shrink=0.5, aspect=10)
        plt.tight_layout()
        plt.show()


def plot_rout_surfaces(rout_lookup: dict[tuple[int, float, int], float], segments_to_plot: list[int] | None = None) -> None:
    """
    Plot 3D surfaces of Rout versus temperature and wind speed for selected segments.
    """
    if segments_to_plot is None:
        segments_to_plot = [27, 15, 3]

    T_vals = np.array(list(T_OUT_RANGE))
    V_vals = np.array(list(V_OUT_RANGE))
    T_grid, V_grid = np.meshgrid(T_vals, V_vals, indexing="ij")

    for seg_id in segments_to_plot:
        r_grid = np.zeros_like(T_grid, dtype=float)

        for i, T in enumerate(T_OUT_RANGE):
            for j, V in enumerate(V_OUT_RANGE):
                r_grid[i, j] = rout_lookup[(T, float(V), seg_id)]

        fig = plt.figure(figsize=(10, 6))
        ax = fig.add_subplot(111, projection="3d")
        surf = ax.plot_surface(T_grid, V_grid, r_grid, cmap=cm.viridis, edgecolor="none")

        ax.set_title(f"Rout vs Temperature and Wind Speed (Segment {seg_id})")
        ax.set_xlabel("Ambient Temperature (°C)")
        ax.set_ylabel("Reference Wind Speed (m/s)")
        ax.set_zlabel("Rout (K/W)")
        fig.colorbar(surf, ax=ax, shrink=0.5, aspect=10)
        plt.tight_layout()
        plt.show()


# ============================================================================
# 7. MAIN EXECUTION
# ============================================================================

def main() -> None:
    """
    Example execution for public repository use.
    """
    print("Computing internal convection resistance lookup table...")
    rin_lookup = compute_rin_lookup()
    print("Rin lookup completed.")

    print("Computing external convection resistance lookup table...")
    rout_lookup = compute_rout_lookup(reference_segment_id=3)
    print("Rout lookup completed.")

    print("Computing wall conduction resistance per segment...")
    segment_r_wall = compute_wall_resistance()
    total_r_wall = np.sum(list(segment_r_wall.values()))
    print("Rwall computation completed.")

    print("\nExample outputs:")
    example_seg = 10
    example_rin = get_rin_safe(T=25.0, m_flow=20.0, seg_id=example_seg, rin_lookup=rin_lookup)
    example_rout = get_rout_safe(T=15.0, v_ref=8.0, seg_id=example_seg, rout_lookup=rout_lookup)

    print(f"Example Rin for segment {example_seg}: {example_rin:.6e} K/W")
    print(f"Example Rout for segment {example_seg}: {example_rout:.6e} K/W")
    print(f"Total wall resistance (sum of segment resistances): {total_r_wall:.6e} K/W")

    print("\nGenerating plots...")
    plot_rin_surfaces(rin_lookup, segments_to_plot=[27, 15, 3])
    plot_rout_surfaces(rout_lookup, segments_to_plot=[27, 15, 3])

    print("\nConfidentiality reminder:")
    print("The geometry and segment values in this public script are illustrative placeholders only.")
    print("Replace them with your real private data for actual project use.")

if __name__ == "__main__":
    main()