# Blender Pro Tips 2.0 — Distilled Reference

Key hard-surface modeling, topology, shading, modifier, LoopTools, and UV/texturing techniques distilled from *Blender Pro Tips 2.0* (Aryan3D).

---

## 1. Topology & Pinch-Free SubD Rules

- **Uniform polygon consistency first.** Even 100% all-quad meshes pinch and shade poorly if huge stretched quads sit beside dense tiny quads. Increase base mesh resolution uniformly to match the finest detail instead of slicing localized `Ctrl+R` loop cuts across the entire model for one hole.
- **Avoid UV spheres for hard-surface/curved modeling.** Their top/bottom triangle fans cause severe polar pinching under Subsurf. Always build quad spheres from **Cube → Subdivision Surface (level 3) → Cast (`Sphere`, Factor `1.0`)**.
- **Cutting circular holes on flat surfaces:**
  1. Ensure clean uniform surrounding quads.
  2. Inset the target quad zone (`I`) to establish a flat buffer loop isolating poles.
  3. Convert the inner loop to a circle (`LoopTools > Circle` or radial `atan2` projection).
  4. Extrude inward with crisp mouth/floor holding loops and cap with an all-quad grid (`make_quad_cap`).
- **Cutting circular holes on curved surfaces:**
  1. Place a `12`-vertex circle rotated `45°` directly over the target curved zone.
  2. Apply **Shrinkwrap (`Project`)** so it conforms cleanly to the curvature.
  3. Join to the main mesh (`Ctrl+J`), delete the `4` enclosed quad faces (giving a `12`-vertex boundary matching the circle `1:1`), and **Bridge Edge Loops**.
  4. Extrude inward cleanly and add perimeter support loops.
- **Sharp vs soft SubD edges:**
  - Use **Bevel with `Shape = 1.0`, `Segments = 2`** to generate clean physical holding loops that hold crisp edges without warping curvature.
  - Or use **`Mean Crease`** (`0.50` for soft machined radii, `0.90–1.00` for razor-sharp seam lips/corners) — keeps quad count low while preventing Subsurf rounding pull.
  - Keep 3-valent and 5-valent poles **off curved bevels and silhouettes**; isolate them onto flat interior faces via at least one buffer ring.

---

## 2. Attaching Details to Curved Surfaces (Zero Shading Artifacts)

- **Method A — Non-destructive Shrinkwrap Constraint:** Use an object constraint targeting the curved parent mesh (aligning rotation to surface normal) when details need to slide/reposition freely without modifying base topology.
- **Method B — Seamless merged blend (Shrinkwrap + Weight Regression + Data Transfer):**
  1. Create a vertex group on the detail mesh with stepped weights fading from base to tip (e.g. `1.000 → 0.750 → 0.500 → 0.250`).
  2. Add **Shrinkwrap** limited to that vertex group to hug the curved parent smoothly.
  3. Add **Data Transfer** targeting the parent mesh → enable **Face Corner Data → `Custom Normals`** with **`Nearest Face Interpolated`** so the seam shading vanishes completely into the parent surface.
- **Method C — Wrapping thick 3D detail without crushing thickness (2D Lattice Trick):**
  1. Create a **Lattice** flattened to 2D along its thickness axis (`U = 1`), subdivided generously across the wrap axes.
  2. Add a **Lattice** modifier on the thick 3D detail object pointing to that lattice.
  3. Add a **Shrinkwrap** modifier on the **Lattice** targeting the curved parent surface. Because only the 2D lattice conforms, the 3D detail bends smoothly around the curve while preserving full thickness.

---

## 3. Normals, Shading & Modifier Discipline

- **Face Orientation & Recalc Normals:** Always verify outward-facing normals (`bmesh.ops.recalc_face_normals`). Dark blotches or twisted shadows usually indicate inverted faces, duplicate overlapping geometry, or non-planar stretched quads.
- **Edge-split / Smooth shading hygiene:** Pair smooth shading (`use_smooth = True`) with clean holding loops or calibrated creases — never cover pinched geometry with arbitrary shading hacks.
- **Preferred hard-surface modifier stack order (top → bottom):**
  1. `MIRROR` (with Clipping enabled)
  2. `ARRAY`
  3. `SOLIDIFY` (for sheet shells)
  4. `BEVEL` (`Limit Method: Angle`, `Shape: 1.0` for holding loops if procedural)
  5. `SUBSURF` (`levels = 2, render_levels = 2`)
  6. `SHRINKWRAP` / `LATTICE` (conforming to curved targets)
  7. `DATA_TRANSFER` (custom normals from curved parent)
  8. `WEIGHTED_NORMAL` (only if flat-face shading bias is needed on non-SubD CAD imports — skip on clean all-quad SubD meshes)

---

## 4. LoopTools Quick Reference

- **`Circle`:** Turns an even quad boundary into a perfect circle (scale down slightly afterward if corner quads compress too tightly).
- **`Relax`:** Smooths bumpy vertex spacing — use `Linear` for crisp edges or `Cubic` for organic curves; enable `Parallel (all)` to smooth multiple parallel loops simultaneously.
- **`Space`:** Distributes vertices evenly along a loop without flattening its curve.
- **`Gstretch` (`Project` mode):** Straightens jagged edge loops onto a drawn line **without** equalizing vertex spacing.
- **`Flatten`:** Aligns selected vertices cleanly onto a best-fit or view plane.
- **`Bridge` / `Loft`:** Connects matching-count loops cleanly with pure quads.
- **`Curve`:** Interpolates intermediate edge loops smoothly between boundary control loops.

---

## 5. UV Unwrapping, Decals & Procedural Baking

- **Always test with a UV Grid first.** Attach a generated UV Grid image texture while unwrapping to immediately spot stretching, skewing, or uneven texel density.
- **Sharp-edge seam shortcut:** Select one sharp edge → `Shift + G` (Similar Face Angles) → `Ctrl + E` → `Mark Seam`. Reliable baseline, though it splits surfaces into many islands.
- **Flow vs Resolution trade-off:**
  - **Minimize seams** (keep continuous face loops as single islands with one hidden seam on the back) when you need seamless flowing textures.
  - **Split into more islands** (pack tightly across `0–1` UV space) to maximize texel resolution and minimize wasted pixels.
- **Smart UV Project:** Good fast baseline (`Angle Limit = 66°`, adjust `Island Margin` to prevent bleed; note `Scale to Bounds` maximizes coverage but may distort aspect ratios).
- **Decal/Logo on a flat solid material (fast single-mesh method):**
  1. Match canvas background to the exact material Base Color hex code and center the logo away from canvas edges.
  2. Unwrap only the target decal faces (`U`) and position/scale them over the logo.
  3. Invert selection (`Ctrl + I`), scale the remaining UV islands down, and park them over an empty solid-color corner so the logo never repeats elsewhere.
- **Decal/Logo on a procedural multi-color material:**
  1. Add a blank `Image Texture` node (`1024×1024` or `2048×2048+`) to the material.
  2. Switch to **Cycles** and **Bake (`Diffuse`, Color only)** to capture the procedural pattern into the UV layout.
  3. Composite logos/markings directly on top of the baked map, reconnect to `Base Color`, and derive matching `Roughness` / `Normal` / `Bump` variants (always set data maps like Roughness, Metallic, Normal, and Bump to **`Non-Color`** color space).
