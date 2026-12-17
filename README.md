# Parametric 3D CAD & Structural Verification: Ergonomic VESA Workstation Arm

Programmatic 3D mechanical CAD assembly built in Python using **CadQuery (Open CASCADE OCCT geometric kernel)**. Compiles lossless `STEP` part and assembly files compatible with Autodesk Inventor Pro, AutoCAD Mechanical, Rhino 3D, and SolidWorks, generates an isometric `.svg` technical projection, outputs an ISO/ASME-aligned Bill of Materials (`.csv`), and performs Euler-Bernoulli cantilever stress and deflection verification.

![Isometric Technical Projection](exports/KC-100_Isometric_Drawing.svg)

## Quick Start
```bash
pip install -r requirements.txt
python build_workstation_assembly.py
