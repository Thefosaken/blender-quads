"""
Reusable node-tree grouping, labeling, layout, and overlap-audit helpers for Blender 4.x / 5.x.

Import inside Blender Python:
    import sys
    sys.path.append("<path-to-skill>/scripts")
    import organize_node_tree as ont
"""

import bpy

# Cohesive muted dark frame tint palette by semantic stage
FRAME_COLORS = {
    "coords":   (0.14, 0.18, 0.24),
    "texture":  (0.14, 0.19, 0.26),
    "mask":     (0.14, 0.20, 0.26),
    "mod":      (0.20, 0.17, 0.13),
    "optics":   (0.20, 0.16, 0.24),
    "emission": (0.24, 0.19, 0.12),
    "shader":   (0.16, 0.22, 0.16),
    "output":   (0.16, 0.16, 0.18),
    "env":      (0.12, 0.12, 0.16),
}


def clear_frames(nt):
    for n in list(nt.nodes):
        if n.type == 'FRAME':
            nt.nodes.remove(n)


def add_frame(nt, name, label, color, nodes, label_size=18):
    """Wrap nodes inside a shrink-fitted, labeled, color-coded NodeFrame."""
    f = nt.nodes.new("NodeFrame")
    f.name = name
    f.label = label
    f.label_size = label_size
    f.use_custom_color = True
    f.color = color
    f.shrink = True
    for n in nodes:
        n.parent = f
    return f


def place(node, x, y, label=None):
    """Position a node explicitly and optionally set its human-readable label."""
    node.location = (x, y)
    if label:
        node.label = label
    return node


def _abs_loc(n):
    x, y = n.location.x, n.location.y
    p = n.parent
    while p is not None:
        x += p.location.x
        y += p.location.y
        p = p.parent
    return x, y


def _est_box(n):
    ax, ay = _abs_loc(n)
    w = max(140, n.width or 140)
    if n.type == 'BSDF_PRINCIPLED':
        h = 260
    elif n.type == 'TEX_IMAGE':
        h = 220
    else:
        h = 140
    return (ax, ay - h, ax + w, ay)


def check_no_overlaps(tree_name, nt, print_report=True):
    """Return list of overlapping node pairs (ignoring NodeFrames)."""
    items = [n for n in nt.nodes if n.type != 'FRAME']
    overlaps = []
    for i in range(len(items)):
        a = _est_box(items[i])
        for j in range(i + 1, len(items)):
            b = _est_box(items[j])
            if a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]:
                overlaps.append((items[i].label or items[i].name, items[j].label or items[j].name))
    unlabeled = [n.name for n in items if not n.label]
    if print_report:
        frames = sum(1 for n in nt.nodes if n.type == 'FRAME')
        print(
            f"  {tree_name:24s} | nodes={len(items):2d} frames={frames:2d} "
            f"| overlaps={len(overlaps)} unlabeled={len(unlabeled)}"
            + (f" -> {overlaps}" if overlaps else "")
        )
    return overlaps, unlabeled


def auto_organize_tree(nt, tree_name="NodeTree", x_step=320, y_step=240):
    """
    Topological left-to-right auto-layout + semantic NodeFrame grouping + fallback labels
    for ANY Shader / World / Geometry / Compositor node tree.
    """
    clear_frames(nt)
    nodes = [n for n in nt.nodes if n.type != 'FRAME']
    if not nodes:
        return [], []

    # Assign descriptive labels to any unlabeled nodes
    for n in nodes:
        if not n.label:
            n.label = n.name

    # Compute longest-path column depth from sources (inputs) to sinks (outputs)
    inputs_map = {n: [] for n in nodes}
    for lk in nt.links:
        if lk.from_node in inputs_map and lk.to_node in inputs_map:
            inputs_map[lk.to_node].append(lk.from_node)

    depth_cache = {}
    def get_depth(n, visiting=None):
        if n in depth_cache:
            return depth_cache[n]
        visiting = visiting or set()
        if n in visiting or not inputs_map[n]:
            return 0
        visiting.add(n)
        d = 1 + max(get_depth(src, visiting) for src in inputs_map[n])
        visiting.discard(n)
        depth_cache[n] = d
        return d

    cols = {}
    for n in nodes:
        d = get_depth(n)
        cols.setdefault(d, []).append(n)

    # Position columns cleanly left-to-right centered vertically
    max_d = max(cols.keys())
    for d, items in sorted(cols.items()):
        x = (d - max_d + 1) * x_step
        total_h = (len(items) - 1) * y_step
        for idx, n in enumerate(items):
            y = total_h * 0.5 - idx * y_step
            n.location = (x, y)

    # Group nodes into clean semantic NodeFrames
    buckets = {
        "Inputs & Coordinates": ("coords", []),
        "Textures & Patterns":  ("texture", []),
        "Masks & Modifiers":    ("mod", []),
        "Shaders & Optics":     ("shader", []),
        "Output":               ("output", []),
    }
    for n in nodes:
        t = n.type
        if t.startswith("OUTPUT"):
            buckets["Output"][1].append(n)
        elif t in {"TEX_COORD", "NEW_GEOMETRY", "LAYER_WEIGHT", "OBJECT_INFO", "ATTRIBUTE", "VALUE", "GROUP_INPUT"}:
            buckets["Inputs & Coordinates"][1].append(n)
        elif t.startswith("TEX_"):
            buckets["Textures & Patterns"][1].append(n)
        elif "BSDF" in t or t in {"MIX_SHADER", "ADD_SHADER", "EMISSION", "BACKGROUND"}:
            buckets["Shaders & Optics"][1].append(n)
        else:
            buckets["Masks & Modifiers"][1].append(n)

    for label, (color_key, group_nodes) in buckets.items():
        if group_nodes:
            safe = label.replace(" ", "_").replace("&", "and")
            add_frame(nt, f"Frame_{safe}", label, FRAME_COLORS[color_key], group_nodes)

    return check_no_overlaps(tree_name, nt)
