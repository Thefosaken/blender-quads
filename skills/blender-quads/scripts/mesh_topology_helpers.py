"""
Reusable all-quad, pinch-free BMesh topology helpers for Blender 4.x / 5.x.

Import inside Blender Python:
    import sys
    sys.path.append("<path-to-skill>/scripts")
    import mesh_topology_helpers as mth
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix


def lin_stops(a, b, n):
    """Return n evenly spaced stops from a (inclusive) to b (exclusive)."""
    return [a + (b - a) * (i / n) for i in range(n)]


def segs_cross(a, b, c, d):
    """Return True if 2D line segments AB and CD strictly intersect."""
    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) > (q[1] - p[1]) * (r[0] - p[0])
    return ccw(a, c, d) != ccw(b, c, d) and ccw(a, b, c) != ccw(a, b, d)


def assert_no_crossings(label, outer_pts, inner_pts):
    """Assert that NO bridge edges between outer_pts and inner_pts cross in 2D."""
    n = len(outer_pts)
    assert len(inner_pts) == n, f"{label}: loop length mismatch ({n} vs {len(inner_pts)})"
    crosses = 0
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if segs_cross(outer_pts[i], inner_pts[i], outer_pts[j], inner_pts[j]):
                crosses += 1
    assert crosses == 0, f"{label}: found {crosses} crossing bridge edges!"


def radial_circle_pts(cx, cy, r, outer_pts):
    """
    Project every outer loop vertex radially (same polar angle atan2) onto circle (cx, cy, r).
    Mathematically guarantees zero crossing edges for any star-convex outer loop.
    """
    return [
        (
            cx + r * math.cos(math.atan2(py - cy, px - cx)),
            cy + r * math.sin(math.atan2(py - cy, px - cx)),
        )
        for (px, py) in outer_pts
    ]


def hpill_ccw(cx, cy, w, h, nx, ny):
    """
    Monotonic CCW horizontal pill matching rectangle loop order:
      bottom (left->right, nx), right semicircle (-pi/2->+pi/2, ny),
      top (right->left, nx), left semicircle (+pi/2->3pi/2, ny).
    """
    r = h * 0.5
    off = max(0.0, (w - h) * 0.5)
    pts = []
    for i in range(nx):
        pts.append((cx - off + 2 * off * (i / nx), cy - r))
    for i in range(ny):
        a = -0.5 * math.pi + math.pi * (i / ny)
        pts.append((cx + off + r * math.cos(a), cy + r * math.sin(a)))
    for i in range(nx):
        pts.append((cx + off - 2 * off * (i / nx), cy + r))
    for i in range(ny):
        a = 0.5 * math.pi + math.pi * (i / ny)
        pts.append((cx - off + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def vpill_ccw(cy, cz, height_y, width_z, ny, nz):
    """
    Monotonic vertical pill in (Y, Z) matching rectangle loop order:
      z=cz-r (y low->high, ny), top semicircle (-pi/2->+pi/2, nz),
      z=cz+r (y high->low, ny), bottom semicircle (+pi/2->3pi/2, nz).
    """
    r = width_z * 0.5
    off = max(0.0, (height_y - width_z) * 0.5)
    pts = []
    for i in range(ny):
        pts.append((cy - off + 2 * off * (i / ny), cz - r))
    for i in range(nz):
        a = -0.5 * math.pi + math.pi * (i / nz)
        pts.append((cy + off + r * math.cos(a), cz + r * math.sin(a)))
    for i in range(ny):
        pts.append((cy + off - 2 * off * (i / ny), cz + r))
    for i in range(nz):
        a = 0.5 * math.pi + math.pi * (i / nz)
        pts.append((cy - off + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def bridge_loops(bm, loop_a, loop_b, mat_index=0):
    """Bridge two equal-length closed vertex loops with quad faces."""
    n = len(loop_a)
    assert len(loop_b) == n
    faces = []
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((loop_a[i], loop_a[j], loop_b[j], loop_b[i]))
        f.material_index = mat_index
        faces.append(f)
    return faces


def make_quad_cap(bm, loop_verts, nx, ny, plane_pos_fn, mat_index=0):
    """Fill a closed loop of length 2*(nx+ny) with an all-quad Coons interpolation grid."""
    assert len(loop_verts) == 2 * (nx + ny)
    bot = [loop_verts[i] for i in range(nx + 1)]
    rgt = [loop_verts[nx + j] for j in range(ny + 1)]
    top = [loop_verts[nx + ny + (nx - i)] for i in range(nx + 1)]
    lft = [loop_verts[(2 * nx + ny + (ny - j)) % len(loop_verts)] for j in range(ny + 1)]

    grid = [[None] * (nx + 1) for _ in range(ny + 1)]
    for i in range(nx + 1):
        grid[0][i] = bot[i]
        grid[ny][i] = top[i]
    for j in range(ny + 1):
        grid[j][0] = lft[j]
        grid[j][nx] = rgt[j]

    for j in range(1, ny):
        v = j / ny
        for i in range(1, nx):
            u = i / nx
            p = (
                (1 - v) * grid[0][i].co
                + v * grid[ny][i].co
                + (1 - u) * grid[j][0].co
                + u * grid[j][nx].co
                - (1 - u) * (1 - v) * grid[0][0].co
                - u * (1 - v) * grid[0][nx].co
                - (1 - u) * v * grid[ny][0].co
                - u * v * grid[ny][nx].co
            )
            grid[j][i] = bm.verts.new(plane_pos_fn(p))

    faces = []
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            f.material_index = mat_index
            faces.append(f)
    return faces


def build_allquad_cylinder_mesh(name, radius, height, segs=32, bevel_r=0.00045, bevel_h=0.00045):
    """Build a watertight, chamfered, all-quad cylinder mesh centered along local Z."""
    assert segs % 4 == 0
    side_n = segs // 4
    hh = height * 0.5
    bm = bmesh.new()

    def ring(r, z):
        return [
            bm.verts.new((
                r * math.cos(-0.75 * math.pi + 2.0 * math.pi * (i / segs)),
                r * math.sin(-0.75 * math.pi + 2.0 * math.pi * (i / segs)),
                z,
            ))
            for i in range(segs)
        ]

    br = min(bevel_r, radius * 0.25)
    bh = min(bevel_h, height * 0.16)
    profile = [
        (radius - br * 1.45, -hh),
        (radius - br * 0.90, -hh),
        (radius - br * 0.30, -hh + bh * 0.25),
        (radius,             -hh + bh * 0.95),
        (radius,             -hh + bh * 2.10),
        (radius,              0.0),
        (radius,              hh - bh * 2.10),
        (radius,              hh - bh * 0.95),
        (radius - br * 0.30,  hh - bh * 0.25),
        (radius - br * 0.90,  hh),
        (radius - br * 1.45,  hh),
    ]
    rings = [ring(r, z) for (r, z) in profile]
    for i in range(len(rings) - 1):
        bridge_loops(bm, rings[i], rings[i + 1])
    make_quad_cap(bm, rings[0], side_n, side_n, lambda p: Vector((p.x, p.y, -hh)))
    make_quad_cap(bm, rings[-1], side_n, side_n, lambda p: Vector((p.x, p.y, hh)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def right_handed_basis(read_dir, up_dir, normal_dir):
    """
    Build and verify a right-handed (det = +1) 3x3 rotation matrix Euler for flat/side text
    so labels are NEVER accidentally mirrored.
    """
    x = Vector(read_dir).normalized()
    y = Vector(up_dir).normalized()
    z = Vector(normal_dir).normalized()
    assert x.cross(y).dot(z) > 0.999, f"Basis is left-handed or non-orthogonal! x×y={x.cross(y)} vs z={z}"
    mat = Matrix((
        (x.x, y.x, z.x),
        (x.y, y.y, z.y),
        (x.z, y.z, z.z),
    ))
    assert abs(mat.determinant() - 1.0) < 1e-4, f"det={mat.determinant()} != +1"
    return mat.to_euler()


def audit_mesh_topology(objects=None, print_report=True):
    """
    Audit all mesh objects for quads, tris, N-gons, bowties/concave quads, folded edges,
    non-manifold edges, boundary edges, and Boolean modifiers.
    Returns dict[name] -> stats.
    """
    if objects is None:
        objects = sorted((o for o in bpy.context.scene.objects if o.type == 'MESH'), key=lambda o: o.name)
    report = {}
    for obj in objects:
        m = obj.data
        bm = bmesh.new()
        bm.from_mesh(m)
        quads = sum(1 for f in bm.faces if len(f.verts) == 4)
        tris = sum(1 for f in bm.faces if len(f.verts) == 3)
        ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
        bowties = 0
        for f in bm.faces:
            n = len(f.verts)
            nrm = f.normal
            if nrm.length == 0:
                continue
            if min(
                (f.verts[(i + 1) % n].co - f.verts[i].co)
                .cross(f.verts[(i + 2) % n].co - f.verts[(i + 1) % n].co)
                .dot(nrm)
                for i in range(n)
            ) < -1e-12:
                bowties += 1
        folds = sum(
            1 for e in bm.edges
            if len(e.link_faces) == 2
            and e.link_faces[0].normal.length > 0
            and e.link_faces[1].normal.length > 0
            and e.link_faces[0].normal.dot(e.link_faces[1].normal) < -0.5
        )
        nm = sum(1 for e in bm.edges if not e.is_manifold)
        bd = sum(1 for e in bm.edges if e.is_boundary)
        bm.free()
        bools = sum(1 for md in obj.modifiers if md.type == 'BOOLEAN')
        stats = {
            "quads": quads, "tris": tris, "ngons": ngons,
            "bowties": bowties, "folds": folds,
            "non_manifold": nm, "boundary": bd, "booleans": bools,
        }
        report[obj.name] = stats
        if print_report:
            print(
                f"{obj.name:24s} | Q={quads:4d} T={tris} N={ngons} "
                f"| bowties={bowties} folds={folds} nm={nm} bd={bd} bools={bools}"
            )
    return report
