# blender-clean-modeling

An AI agent skill for **Blender 4.x / 5.x** that enforces pure, watertight, Subdivision-ready **all-quad topology** and **grouped, labeled, non-overlapping node trees** every time you create, rebuild, or shade a 3D model.

## Install

Install via [skills.sh](https://skills.sh):

```bash
npx skills add Thefosaken/blender-clean-modeling
```

## What it enforces

### 1. Pure all-quad, pinch-free topology
- **Zero Booleans on hero meshes** — native conformal cutouts for recessed wells, pill slots, ports, and vents
- **Zero N-gons, zero triangles, zero bowties, zero folded/crossing edges**
- **Uniform polygon density** and **quad spheres** (`Cube → Subsurf 3 → Cast Sphere`)
- **Mathematically crossing-free hole helpers** — radial (`atan2`) circular hole projection, monotonic CCW `(cos, sin)` pill cutouts, concentric rounded corner strips, and Coons all-quad grid caps
- **Curved-surface attachment workflows** — `Shrinkwrap` + weight regression + `Data Transfer` custom normals, and the 2D Lattice (`U = 1`) + `Shrinkwrap` trick for thick 3D details
- **Explicit right-handed (`det = +1`) orientation matrices** for engraved/printed text so labels never mirror

### 2. Organized, labeled node trees
- Every node across **Shader**, **World**, **Geometry**, and **Compositor** trees gets a clear human-readable `.label`
- Logical stages grouped inside shrink-fitted, color-coded **`NodeFrame`** blocks
- Clean left-to-right non-overlapping layout verified with absolute canvas coordinates (`overlaps = 0`)

### 3. Mandatory verification gate
1. `audit_mesh_topology()` — verifies `tris = 0`, `ngons = 0`, `bowties = 0`, `folds = 0`, `booleans = 0`, `non_manifold = 0` on solids
2. `check_no_overlaps()` — verifies `overlaps = 0` and `unlabeled = 0` across every node tree
3. Visual close-up wireframe + rendered inspection across cutouts, corners, and seams

## Structure

```text
skills/blender-clean-modeling/
├── SKILL.md                           # Core rules, Blender 5.x notes & verification gate
├── references/
│   └── blender-pro-tips.md            # Modifier stack, LoopTools, UVs, decals & baking reference
└── scripts/
    ├── mesh_topology_helpers.py       # Reusable BMesh topology & audit helpers
    └── organize_node_tree.py          # NodeFrame grouping, layout & overlap-audit helpers
```

## Credits

Hard-surface modeling, curved-surface attachment, LoopTools, and UV/texturing workflow notes in `references/blender-pro-tips.md` synthesize concepts credited to *Blender Pro Tips 2.0* by Aryan3D.

## License

MIT
