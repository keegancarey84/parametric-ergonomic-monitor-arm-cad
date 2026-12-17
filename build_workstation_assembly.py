"""
Parametric 3D CAD Assembly & Structural Verification: Ergonomic VESA Workstation Arm
Author: Keegan Carey

Builds lossless 3D STEP geometry, orthographic SVG projection, ASME-style BOM CSV,
and 6061-T6 aluminum cantilever deflection/stress check using CadQuery (Open CASCADE kernel).
"""

import csv
from pathlib import Path
import cadquery as cq

# Parametric Dimensions (millimeters, ISO/ASME metric standard)
MAST_OD = 36.0
MAST_WALL = 4.0
MAST_HEIGHT = 340.0

ARM_LENGTH = 260.0       # Center-to-center reach
ARM_WIDTH = 44.0
ARM_HEIGHT = 28.0
PIVOT_PIN_DIA = 12.0     # ISO H7/g6 pivot pin nominal diameter

VESA_PLATE_SIZE = 120.0
VESA_PLATE_THICK = 6.0
M4_CLEARANCE = 4.5       # ASME B18.2.8 / ISO 273 medium clearance for VESA M4 screws


def make_desk_base() -> cq.Workplane:
    """Machined 6061-T6 Aluminum desk mount flange with mast collar and 4x M6 mounting holes."""
    base = (
        cq.Workplane("XY")
        .box(110.0, 110.0, 12.0, centered=(True, True, False))
        .edges("|Z")
        .fillet(10.0)
        .faces(">Z")
        .workplane()
        .rect(82.0, 82.0, forConstruction=True)
        .vertices()
        .cboreHole(6.6, 11.0, 6.5)
        .faces(">Z")
        .workplane()
        .circle(MAST_OD / 2.0 + 6.0)
        .extrude(38.0)
        .faces(">Z")
        .workplane()
        .hole(MAST_OD + 0.15, 42.0)
    )
    return base


def make_vertical_mast() -> cq.Workplane:
    """ Tubular steel structural mast column."""
    return (
        cq.Workplane("XY")
        .circle(MAST_OD / 2.0)
        .circle((MAST_OD / 2.0) - MAST_WALL)
        .extrude(MAST_HEIGHT)
    )


def make_cantilever_arm() -> cq.Workplane:
    """Articulating aluminum cantilever link with weight-relief pocket and dual pivot bores."""
    arm = (
        cq.Workplane("XY")
        .slot2D(ARM_LENGTH + ARM_WIDTH, ARM_WIDTH)
        .extrude(ARM_HEIGHT)
        .faces(">Z")
        .workplane()
        .pushPoints([(-ARM_LENGTH / 2.0, 0), (ARM_LENGTH / 2.0, 0)])
        .hole(PIVOT_PIN_DIA)
        # Weight-reduction CNC pocket on top face
        .faces(">Z")
        .workplane()
        .rect(ARM_LENGTH - 56.0, ARM_WIDTH - 16.0)
        .cutBlind(-8.0)
    )
    return arm


def make_vesa_plate() -> cq.Workplane:
    """Standard VESA MIS-D 75x75 and 100x100 mm mounting interface plate with rear clevis."""
    vesa_pts = []
    for pitch in (75.0, 100.0):
        half = pitch / 2.0
        vesa_pts.extend([(-half, -half), (-half, half), (half, -half), (half, half)])

    plate = (
        cq.Workplane("YZ")
        .box(VESA_PLATE_SIZE, VESA_PLATE_SIZE, VESA_PLATE_THICK, centered=(True, True, False))
        .edges("|X")
        .fillet(8.0)
        .faces(">X")
        .workplane()
        .pushPoints(vesa_pts)
        .hole(M4_CLEARANCE)
    )
    # Rear pivot lug
    lug = (
        cq.Workplane("XY")
        .workplane(offset=-ARM_HEIGHT / 2.0)
        .center(-18.0, 0)
        .box(36.0, 22.0, ARM_HEIGHT, centered=(True, True, False))
        .faces(">Z")
        .workplane()
        .center(-6.0, 0)
        .hole(PIVOT_PIN_DIA)
    )
    return plate.union(lug)


def check_cantilever_mechanics(payload_kg: float = 12.0) -> dict:
    """Analytical beam deflection & bending stress check for 6061-T6 Aluminum arm link."""
    g = 9.80665
    force_n = payload_kg * g
    L_m = ARM_LENGTH / 1000.0
    b_m = ARM_WIDTH / 1000.0
    h_m = ARM_HEIGHT / 1000.0
    E_al6061 = 68.9e9         # Pa (68.9 GPa)
    yield_al6061 = 276.0e6    # Pa (276 MPa)

    I_xx = (b_m * (h_m ** 3)) / 12.0
    max_moment = force_n * L_m
    bending_stress_mpa = (max_moment * (h_m / 2.0) / I_xx) / 1e6
    tip_deflection_mm = ((force_n * (L_m ** 3)) / (3.0 * E_al6061 * I_xx)) * 1000.0
    safety_factor = (yield_al6061 / 1e6) / bending_stress_mpa

    return {
        "Design_Payload_kg": payload_kg,
        "Max_Bending_Stress_MPa": round(bending_stress_mpa, 2),
        "Tip_Deflection_mm": round(tip_deflection_mm, 4),
        "Yield_Safety_Factor": round(safety_factor, 1),
    }


def main():
    out_dir = Path("exports")
    out_dir.mkdir(exist_ok=True)

    base = make_desk_base()
    mast = make_vertical_mast()
    arm = make_cantilever_arm()
    vesa = make_vesa_plate()

    # Export individual manufacturing part STEP files
    cq.exporters.export(base, str(out_dir / "KC-101_Desk_Mount_Base.step"))
    cq.exporters.export(mast, str(out_dir / "KC-102_Vertical_Mast.step"))
    cq.exporters.export(arm, str(out_dir / "KC-103_Cantilever_Arm.step"))
    cq.exporters.export(vesa, str(out_dir / "KC-104_VESA_100_75_Plate.step"))

    # Assemble with color metadata & export full STEP assembly
    assy = cq.Assembly(name="KC-100_Ergonomic_Workstation_Arm")
    assy.add(base, name="KC-101_Base", color=cq.Color(0.22, 0.24, 0.27, 1.0))
    assy.add(mast, name="KC-102_Mast", loc=cq.Location((0, 0, 10.0)), color=cq.Color(0.72, 0.74, 0.76, 1.0))
    assy.add(
        arm,
        name="KC-103_Arm",
        loc=cq.Location((ARM_LENGTH / 2.0, 0, 250.0)),
        color=cq.Color(0.18, 0.38, 0.62, 1.0),
    )
    assy.add(
        vesa,
        name="KC-104_VESA_Plate",
        loc=cq.Location((ARM_LENGTH + 24.0, 0, 250.0 + ARM_HEIGHT / 2.0)),
        color=cq.Color(0.15, 0.15, 0.16, 1.0),
    )
    assy.save(str(out_dir / "KC-100_Full_Assembly.step"))

    # Export SVG technical isometric wireframe preview (renders directly on GitHub!)
    compound = assy.toCompound()
    cq.exporters.export(
        compound,
        str(out_dir / "KC-100_Isometric_Drawing.svg"),
        opt={"width": 900, "height": 650, "marginLeft": 40, "marginTop": 40, "projectionDir": (1.0, -1.2, 0.8)},
    )

    # Write structured Engineering Bill of Materials (BOM)
    bom_rows = [
        ["KC-101", "Desk Mount Flange Base", "Al 6061-T6", 1, "CNC Mill", "ISO 2768-mK; Ø36.15 H8 bore"],
        ["KC-102", "Vertical Structural Mast", "AISI 1020 DOM Tube", 1, "Cut & Deburr", "Ø36x4mm wall, L=340mm"],
        ["KC-103", "Articulating Cantilever Arm", "Al 6061-T6", 1, "CNC Mill", "Ø12 H7 pivot bores, 260mm C-C"],
        ["KC-104", "VESA 75/100 Interface Plate", "Al 6061-T6", 1, "Laser/CNC", "8x Ø4.5mm ISO 273 M4 clearance"],
    ]
    with open(out_dir / "KC-100_Bill_Of_Materials.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Part_Number", "Description", "Material", "Qty", "Process", "GD&T_Spec_Notes"])
        writer.writerows(bom_rows)

    mech = check_cantilever_mechanics(payload_kg=12.0)
    print("=== Parametric CAD Build Complete ===")
    print("Exported STEP files, Isometric SVG drawing, and BOM CSV to ./exports/")
    print("Structural Verification (12 kg Monitor Load):", mech)


if __name__ == "__main__":
    main()
