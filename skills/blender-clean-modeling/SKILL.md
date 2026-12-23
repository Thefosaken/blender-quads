---
name: blender-clean-modeling
description: >-
  Always use this skill whenever the user asks to create, model, rebuild, or
  shade any 3D model or scene in Blender. Enforces pure watertight all-quad
  Subdivision-ready topology (zero booleans, zero N-gons, zero tris, zero
  bowties/folds/crossing edges, zero pinching) and clean, color-coded,
  grouped and labeled non-overlapping node trees for every material, world,
  and geometry node setup.
---

# Blender Clean Modeling & Organized Nodes

Follow every requirement below whenever building, editing, or shading a 3D model in Blender. Do **not** skip validation.

## 1. Pure All-Quad, Pinch-Free Topology Rules

1. **No Booleans on hero meshes.** Build every cutout (recessed wells, slots, ports, speaker holes) natively with conformal all-quad topology.
2. **Uniform polygon density first.** Even all-quad meshes pinch if huge stretched quads sit next to tiny dense ones — raise base resolution uniformly rather than cutting localized `Ctrl+R` loops across the whole model.
3. **Quad spheres, never UV spheres.** Build spherical/curved hero bases from **Cube → Subsurf (3) → Cast (`Sphere`, Factor `1.0`)** to avoid polar pinching.
4. **All-quad watertight solids.** Every solid mesh must end with:
   - `Quads` only (`T = 0`, `N = 0`)
   - `non_manifold = 0`, `boundary = 0`
   - `bowties = 0`, `folds = 0`, `crossing_edges = 0`
   - A clean `SUBSURF` modifier (`levels = 2`, `render_levels = 2`) with smooth shading (`poly.use_smooth = True`) and **no** `WeightedNormal` or Boolean patches masking bad geometry.
5. **Never put poles on curves or bevels.** Surround every hole and perimeter chamfer with at least one flat buffer ring + one tight holding loop (or `Bevel Shape = 1.0`, `Segments = 2`) so all 3/5-valent poles stay strictly on flat planes.
6. **Circular & pill cutouts (zero twist / zero fold):**
   - For **circular holes on flat surfaces**, project the inner ring vertices **radially** (`atan2`) from the hole center onto the enclosing tile boundary (`radial_circle_pts`). Two radial rays from a star-convex loop center can never cross.
   - For **circular holes on curved surfaces**, conform a `12`-vert circle rotated `45°` via **Shrinkwrap (`Project`)**, join, delete the `4` matching quad faces (`12`-vert boundary), and `Bridge Edge Loops`.
   - For **pill slots** (horizontal or vertical), match vertex traversal order and semicircle `(cos, sin)` angles **monotonically** to the outer rectangle loop (`hpill_ccw` / `vpill_ccw`). Never swap `sin`/`cos` blindly.
   - Run `assert_no_crossings(label, outer_2d, inner_2d)` **before** bridging any two loops.
   - For holes near **rounded chassis corners**, make the enclosing strip corners **concentric** with the hole/chassis corner arcs so bridge quads never overhang or fold across corner tangents.
7. **All-quad caps only.** Cap cylinders, buttons, wells, and flat panels with Coons grid interpolation (`make_quad_cap`) — never N-gon caps or triangle fans.
8. **Attaching details to curved surfaces cleanly:** Use a **2D Lattice (`U = 1`) + Shrinkwrap** to wrap thick 3D detail without crushing thickness, or **Shrinkwrap + Vertex Group weight regression** + **Data Transfer (`Custom Normals`, `Nearest Face Interpolated`)** to erase seam shading completely.
9. **Split-housing seams.** Crease or add tight holding loops along flat split seams and outer seam corners (`crease_edge` ~ `0.96` on outer seam corners, `0.72` on horizontal lip edges; `0.50` for soft radii) so Subsurf keeps mating parts razor-flush.
10. **Engraved/printed text orientation.** Construct orientation matrices explicitly as right-handed orthonormal bases (`det = +1`) using `right_handed_basis(read_dir, up_dir, normal)` instead of eyeballed Euler angles. Set `extrude = 0.0` on glossy walls to prevent double-reflection artifacts.
11. **Animated attachments.** Re-parent indicator dots, caps, or decals directly onto the rotating part (preserving `matrix_world` via `matrix_parent_inverse`) so they travel cleanly with the pivot.

Use the tested helpers in [mesh_topology_helpers.py](./scripts/mesh_topology_helpers.py), and consult [blender-pro-tips.md](./references/blender-pro-tips.md) for the full *Blender Pro Tips 2.0* reference covering modifier stack order, LoopTools (`Circle`, `Relax`, `Space`, `Gstretch`), UV unwrapping, UV-grid checking, decal parking, and procedural baking.

## 2. Node Tree Grouping, Labeling & Layout Rules

Never leave nodes piled at `(0, 0)` or unlabeled. For **every** material, world shader, compositor, and geometry node tree you create or edit:

1. **Label every node** with a clear human-readable `.label` describing its exact role (e.g., `Micro-Grain Noise`, `Roughness Remap`, `Fresnel Mask`, `Brushed Rose-Copper BSDF`, `OLED Loop (120f)`, `Material Output`).
2. **Group every logical stage inside a labeled, color-coded `NodeFrame`** (`shrink = True`, `use_custom_color = True`, subtle muted dark tint, e.g., Coordinates/Pattern, Modifiers/Masks, Optics/Components, Surface Shader, Emission, Output).
3. **Lay nodes out left-to-right** in clean non-overlapping lanes (`300–360 px` horizontally, `180–260 px` vertically) from inputs → processing → shader/mix → output.
4. **Verify zero overlaps** programmatically using `check_no_overlaps()` from [organize_node_tree.py](./scripts/organize_node_tree.py) before saving.

If the user explicitly asks for reusable collapsible socket groups instead of frames, wrap them in `ShaderNodeGroup` / `GeometryNodeGroup` with properly named interface sockets in addition to framing the outer tree.

## 3. Blender 5.x Safe Conventions

- `Principled BSDF` socket names: `Specular IOR Level`, `Coat Weight`, `Coat Roughness`, `Emission Color`, `Emission Strength`.
- `use_persistent_data` is on `scene.render.use_persistent_data` (not `scene.cycles`).
- When looking straight down `-Z`, set camera rotation explicitly to `Euler((0, 0, 0))` to avoid `to_track_quat` 180° Z flips.
- For emissive screens behind glass, use a `Transparent BSDF` + `Glossy BSDF` Fresnel mix so reflections glide cleanly with zero emission dimming.
- For crisp 4K renders, generate display/pixel textures at `>= 2048 px` wide with `interpolation = 'Closest'` for LED/pixel matrices.

## 4. Mandatory Verification Workflow

Always execute all three checks before reporting completion:

1. **Programmatic topology audit:** Run `audit_mesh_topology()` from [mesh_topology_helpers.py](./scripts/mesh_topology_helpers.py) on every mesh in the scene. Confirm `T = 0`, `N = 0`, `bowties = 0`, `folds = 0`, `booleans = 0`, and `non_manifold = 0` on all solids (only intentionally flat single-quad display planes may have boundary edges).
2. **Node overlap audit:** Run `check_no_overlaps()` from [organize_node_tree.py](./scripts/organize_node_tree.py) on every material and world node tree. Confirm `overlaps = 0` and every node is framed and labeled.
3. **Visual close-up inspection:** Use `look` in **wireframe** mode closely aimed at **every cutout, slot, corner, and seam**, plus a **rendered** view through the hero camera. Fix any visible pinch, fold, mirror flip, or gap before saving the `.blend` file in Object Mode.
