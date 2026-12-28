"""Procedural geometry kernel for the Greek Queen Project.

All character geometry is generated here from parametric definitions rather
than primitives: cross-sections are lofted into quad meshes, limbs are swept
along anatomical paths using parallel-transport frames, and organic forms are
displaced with anatomy-driven falloff fields.

Conventions
-----------
* Units are metres. The character is ~1.72 m tall and stands on Z = 0.
* The character faces -Y (Blender "Front" view). +X is the character's LEFT
  and -X is the character's RIGHT (screen right in front view).
* Every builder returns (verts, faces) tuples so geometry can be inspected,
  unit-tested and re-used before it becomes a Blender object.
"""

from __future__ import annotations

import math
from typing import Callable, Iterable, Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector

TAU = math.pi * 2.0

# ---------------------------------------------------------------------------
# Collection / object helpers
# ---------------------------------------------------------------------------


def ensure_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    """Get or create a scene collection, optionally nested under `parent`."""
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(coll)
    return coll


def _fix_winding(me: bpy.types.Mesh) -> None:
    bm = bmesh.new()
    bm.from_mesh(me)
    if bm.faces:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()


def link(obj: bpy.types.Object, coll: bpy.types.Collection) -> bpy.types.Object:
    for c in list(obj.users_collection):
        if c is not coll:
            c.objects.unlink(obj)
    if obj.name not in coll.objects:
        coll.objects.link(obj)
    return obj


def new_object(
    name: str,
    verts: Sequence[Sequence[float]],
    faces: Sequence[Sequence[int]],
    coll: bpy.types.Collection | None = None,
    smooth: bool = True,
    material: bpy.types.Material | None = None,
) -> bpy.types.Object:
    """Create a mesh object from raw vertex/face data."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.validate(verbose=False, clean_customdata=False)
    me.update()
    # Recalculate winding so vertex normals point outward. Holistically this
    # matters because anatomy displacement follows the surface normal: inverted
    # faces would push every direction-less blob the wrong way.
    _fix_winding(me)
    obj = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(obj)
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    if material is not None:
        me.materials.append(material)
    return obj


def set_material(obj: bpy.types.Object, mat: bpy.types.Material, slot: int = 0) -> None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    if slot < len(obj.data.materials):
        obj.data.materials[slot] = mat
    else:
        obj.data.materials.append(mat)


def add_subsurf(obj, levels: int = 1, render_levels: int | None = None) -> None:
    mod = obj.modifiers.new("Subdivision", "SUBSURF")
    mod.levels = levels
    mod.render_levels = levels if render_levels is None else render_levels
    mod.use_limit_surface = True


def add_solidify(obj, thickness: float, offset: float = 0.0) -> None:
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = offset
    mod.use_even_offset = True
    mod.use_rim = True


def add_bevel(obj, width: float, segments: int = 2, angle: float = math.radians(40)) -> None:
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = angle


def shade_auto_smooth(obj, angle: float = math.radians(40)) -> None:
    """Angle-based smoothing that survives subdivision/bump materials."""
    try:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.shade_auto_smooth(angle=angle)
        obj.select_set(False)
    except Exception:
        for poly in obj.data.polygons:
            poly.use_smooth = True


def apply_modifiers(obj) -> None:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj.select_set(False)


# ---------------------------------------------------------------------------
# Curve sampling / section primitives
# ---------------------------------------------------------------------------


def superellipse(t: float, rx: float, ry: float, exponent: float = 2.0) -> tuple[float, float]:
    """Point on a superellipse. exponent=2 is an ellipse, higher is boxier."""
    c, s = math.cos(t), math.sin(t)
    p = 2.0 / exponent
    return (
        rx * math.copysign(abs(c) ** p, c),
        ry * math.copysign(abs(s) ** p, s),
    )


def ring(
    center: Vector,
    rx: float,
    ry: float,
    n: int,
    exponent: float = 2.0,
    modulate: Callable[[float], float] | None = None,
    phase: float = 0.0,
) -> list[Vector]:
    """A closed horizontal cross-section in the XY plane at center.z.

    `modulate(theta)` returns a radial multiplier, used for cloth folds and
    anatomical asymmetry such as the breast forms.
    """
    pts: list[Vector] = []
    for k in range(n):
        t = TAU * k / n + phase
        x, y = superellipse(t, rx, ry, exponent)
        m = 1.0 if modulate is None else modulate(t)
        pts.append(Vector((center.x + x * m, center.y + y * m, center.z)))
    return pts


def loft(
    rings: Sequence[Sequence[Vector]],
    cap_start: bool = True,
    cap_end: bool = True,
    flip: bool = False,
) -> tuple[list[list[float]], list[list[int]]]:
    """Bridge equal-length rings into a quad tube, optionally capped.

    Caps are triangle fans around a computed centroid, which keeps the poles
    quad-friendly under Catmull-Clark subdivision.
    """
    n = len(rings[0])
    for r in rings:
        assert len(r) == n, "loft rings must all have the same length"
    verts: list[list[float]] = []
    for r in rings:
        verts.extend([[v.x, v.y, v.z] for v in r])

    faces: list[list[int]] = []
    for i in range(len(rings) - 1):
        a, b = i * n, (i + 1) * n
        for k in range(n):
            k2 = (k + 1) % n
            faces.append([a + k, a + k2, b + k2, b + k])

    if cap_start:
        c = sum(rings[0], Vector()) / n
        ci = len(verts)
        verts.append([c.x, c.y, c.z])
        for k in range(n):
            faces.append([ci, (k + 1) % n, k])
    if cap_end:
        c = sum(rings[-1], Vector()) / n
        ci = len(verts)
        verts.append([c.x, c.y, c.z])
        base = (len(rings) - 1) * n
        for k in range(n):
            faces.append([ci, base + k, base + (k + 1) % n])

    if flip:
        faces = [f[::-1] for f in faces]
    return verts, faces


# ---------------------------------------------------------------------------
# Swept tubes along anatomical paths (parallel transport, no twisting)
# ---------------------------------------------------------------------------


def _frames(points: Sequence[Vector]) -> list[tuple[Vector, Vector, Vector]]:
    """Per-point (tangent, normal, binormal) using parallel transport."""
    n = len(points)
    tangents = []
    for i in range(n):
        if i == 0:
            t = points[1] - points[0]
        elif i == n - 1:
            t = points[-1] - points[-2]
        else:
            t = points[i + 1] - points[i - 1]
        tangents.append(t.normalized())

    ref = Vector((0.0, -1.0, 0.0))
    if abs(tangents[0].dot(ref)) > 0.95:
        ref = Vector((1.0, 0.0, 0.0))
    normal = (ref - tangents[0] * ref.dot(tangents[0])).normalized()

    frames = []
    for i, t in enumerate(tangents):
        if i > 0:
            prev_t = tangents[i - 1]
            q = prev_t.rotation_difference(t)
            normal = (q @ normal).normalized()
            normal = (normal - t * normal.dot(t)).normalized()
        binormal = t.cross(normal).normalized()
        frames.append((t, normal, binormal))
    return frames


def tube(
    points: Sequence[Vector],
    radii: Sequence[float],
    n: int = 16,
    exponent: float = 2.0,
    squash: float | None = None,
    cap_start: bool = True,
    cap_end: bool = True,
    section_fn: Callable[[int, float], float] | None = None,
) -> tuple[list[list[float]], list[list[int]]]:
    """Sweep a closed section along a path.

    `squash` flattens the section along the binormal (used for limbs that are
    slightly oval in section). `section_fn(i, theta)` gives a per-ring radial
    multiplier for organic variation.
    """
    frames = _frames(points)
    rings: list[list[Vector]] = []
    for i, (p, (t, nrm, bin_)) in enumerate(zip(points, frames)):
        r = radii[i]
        rr = r * (1.0 if squash is None else 1.0)
        s = 1.0 if squash is None else squash
        pts = []
        for k in range(n):
            th = TAU * k / n
            a, b = superellipse(th, rr, rr * s, exponent)
            m = 1.0 if section_fn is None else section_fn(i, th)
            pts.append(p + nrm * (a * m) + bin_ * (b * m))
        rings.append(pts)
    return loft(rings, cap_start=cap_start, cap_end=cap_end)


def catmull_rom(points: Sequence[Vector], samples_per_span: int = 8) -> list[Vector]:
    """Smooth a control polygon into a flowing path (used for hair/fingers)."""
    pts = [points[0]] + list(points) + [points[-1]]
    out: list[Vector] = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for s in range(samples_per_span):
            t = s / samples_per_span
            t2, t3 = t * t, t * t * t
            out.append(
                0.5
                * (
                    (2 * p1)
                    + (-p0 + p2) * t
                    + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                    + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
                )
            )
    out.append(points[-1])
    return out


def resample_radii(radii: Sequence[float], count: int) -> list[float]:
    """Linearly stretch a radius profile to `count` samples."""
    if len(radii) == count:
        return list(radii)
    out = []
    for i in range(count):
        t = i / (count - 1) * (len(radii) - 1)
        i0 = int(math.floor(t))
        i1 = min(i0 + 1, len(radii) - 1)
        f = t - i0
        out.append(radii[i0] * (1 - f) + radii[i1] * f)
    return out


# ---------------------------------------------------------------------------
# Spherical topologies (head, eyeballs, gems blanks)
# ---------------------------------------------------------------------------


def sphere_grid(
    segments: int = 64,
    rings_count: int = 40,
    radius: Vector | float = 1.0,
) -> tuple[list[list[float]], list[list[int]]]:
    """UV sphere with triangle-fan poles, centred at origin.

    Attribute order matches what face deformation code expects: the grid is
    indexed by (ring, segment) so deformers can look up neighbours.
    """
    if isinstance(radius, (int, float)):
        radius = Vector((radius, radius, radius))
    rx, ry, rz = radius
    verts: list[list[float]] = []
    faces: list[list[int]] = []

    top = len(verts)
    verts.append([0.0, 0.0, rz])
    for i in range(1, rings_count):
        phi = math.pi * i / rings_count
        z = math.cos(phi) * rz
        s = math.sin(phi)
        for j in range(segments):
            th = TAU * j / segments
            verts.append([math.cos(th) * s * rx, math.sin(th) * s * ry, z])
    bot = len(verts)
    verts.append([0.0, 0.0, -rz])

    def idx(i: int, j: int) -> int:
        return 1 + (i - 1) * segments + (j % segments)

    for j in range(segments):
        faces.append([top, idx(1, j + 1), idx(1, j)])
    for i in range(1, rings_count - 1):
        for j in range(segments):
            faces.append([idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)])
    for j in range(segments):
        faces.append([bot, idx(rings_count - 1, j), idx(rings_count - 1, j + 1)])
    return verts, faces


def gem_cut(
    radius: float = 0.012,
    table_ratio: float = 0.55,
    crown_height: float = 0.35,
    pavilion_depth: float = 0.85,
    facets: int = 8,
) -> tuple[list[list[float]], list[list[int]]]:
    """A brilliant-cut style gemstone: table, crown facets, girdle, pavilion.

    Heights are relative to `radius` so a gem reads as faceted stone at any
    scale, with flat shaded facets.
    """
    verts: list[list[float]] = []
    faces: list[list[int]] = []
    girdle_z = 0.0
    crown_z = radius * crown_height
    pavilion_z = -radius * pavilion_depth

    table_r = radius * table_ratio
    # table (n-gon)
    table_start = len(verts)
    for k in range(facets):
        th = TAU * k / facets + math.pi / facets
        verts.append([math.cos(th) * table_r, math.sin(th) * table_r, crown_z])
    # crown girdle ring (slightly larger, alternating for facet interest)
    crown_start = len(verts)
    for k in range(facets):
        th = TAU * k / facets
        verts.append([math.cos(th) * radius, math.sin(th) * radius, girdle_z])
    # pavilion ring
    pav_start = len(verts)
    for k in range(facets):
        th = TAU * k / facets + math.pi / facets
        verts.append([math.cos(th) * radius * 0.62, math.sin(th) * radius * 0.62, pavilion_z * 0.35])
    culet = len(verts)
    verts.append([0.0, 0.0, pavilion_z])

    faces.append(list(range(table_start, table_start + facets)))
    for k in range(facets):
        k2 = (k + 1) % facets
        faces.append(
            [
                table_start + k,
                table_start + k2,
                crown_start + k2,
                crown_start + k,
            ]
        )
    for k in range(facets):
        k2 = (k + 1) % facets
        faces.append([crown_start + k, crown_start + k2, pav_start + k2, pav_start + k])
    for k in range(facets):
        k2 = (k + 1) % facets
        faces.append([pav_start + k, pav_start + k2, culet])
    return verts, faces


# ---------------------------------------------------------------------------
# Anatomy-driven displacement
# ---------------------------------------------------------------------------


class Falloff:
    """An anisotropically weighted falloff blob used to sculpt surfaces.

    `sigma` is a per-axis (x, y, z) radius; `amplitude` is metres of
    displacement along the supplied direction (or the local normal if None).
    """

    __slots__ = ("center", "sigma", "amplitude", "direction", "power")

    def __init__(
        self,
        center: Sequence[float],
        sigma: Sequence[float] | float,
        amplitude: float,
        direction: Sequence[float] | None = None,
        power: float = 2.0,
    ):
        self.center = Vector(center)
        self.sigma = Vector((sigma, sigma, sigma)) if isinstance(sigma, (int, float)) else Vector(sigma)
        self.amplitude = amplitude
        self.direction = None if direction is None else Vector(direction).normalized()
        self.power = power

    def weight(self, p: Vector) -> float:
        d = p - self.center
        q = Vector(
            (
                d.x / self.sigma.x,
                d.y / self.sigma.y,
                d.z / self.sigma.z,
            )
        )
        r2 = q.length_squared
        if r2 > 9.0:
            return 0.0
        return math.exp(-0.5 * (r2 ** (self.power / 2.0)))


def displace_mesh(
    obj: bpy.types.Object,
    blobs: Iterable[Falloff],
    normals: bool = True,
    limit_to: Callable[[Vector], bool] | None = None,
) -> None:
    """Push vertices along their surface normals by a summed blob field.

    Runs on a bmesh copy so vertex normals are guaranteed valid: reading
    `mesh.vertices[i].normal` on a freshly built mesh can return zero-length
    normals, which would silently cancel every direction-less blob.
    """
    blobs = list(blobs)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        co = v.co.copy()
        if limit_to is not None and not limit_to(co):
            continue
        offset = Vector()
        n = v.normal.copy()
        for b in blobs:
            w = b.weight(co)
            if w <= 1e-6:
                continue
            d = n if b.direction is None else b.direction
            offset += d * (b.amplitude * w)
        if offset.length_squared > 0.0:
            v.co = co + offset
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def displace_toward_point(
    obj: bpy.types.Object,
    center: Vector,
    sigma: Vector,
    target: Vector,
    blend: float = 1.0,
) -> None:
    """Pull a local patch toward a target point (used to seat eyes in sockets)."""
    me = obj.data
    for v in me.vertices:
        d = v.co - center
        q = Vector((d.x / sigma.x, d.y / sigma.y, d.z / sigma.z))
        w = math.exp(-0.5 * q.length_squared) * blend
        if w > 1e-5:
            v.co = v.co.lerp(target, w)
    me.update()


# ---------------------------------------------------------------------------
# Utility operators used by build stages
# ---------------------------------------------------------------------------


def mirror_x(obj, name: str | None = None, apply: bool = True):
    """Duplicate across the YZ plane (for paired anatomy built once)."""
    dup = obj.copy()
    dup.data = obj.data.copy()
    dup.name = name or f"{obj.name}.Mirror"
    for c in obj.users_collection:
        c.objects.link(dup)
    dup.scale.x *= -1.0
    if apply:
        bpy.context.view_layer.objects.active = dup
        dup.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.mesh.customdata_custom_splitnormals_clear() if False else None
        recalc_normals(dup)
        dup.select_set(False)
    return dup


def recalc_normals(obj) -> None:
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()


def join_objects(objs: Sequence[bpy.types.Object], name: str) -> bpy.types.Object:
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = name
    return obj


def basis_matrix(x: Vector, y: Vector, z: Vector, origin: Vector) -> Matrix:
    """4x4 matrix whose local X/Y/Z map onto the given orthonormal world axes."""
    m = Matrix.Identity(4)
    for i, axis in enumerate((x, y, z)):
        m[0][i], m[1][i], m[2][i] = axis.x, axis.y, axis.z
    m[0][3], m[1][3], m[2][3] = origin.x, origin.y, origin.z
    return m


def bbox(obj) -> tuple[Vector, Vector]:
    """World-space bounding box of an object (evaluated mesh included)."""
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    mw = obj.matrix_world
    if len(me.vertices) == 0:
        ev.to_mesh_clear()
        return Vector(), Vector()
    xs = [(mw @ v.co) for v in me.vertices]
    lo = Vector((min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs)))
    hi = Vector((max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs)))
    ev.to_mesh_clear()
    return lo, hi


def poly_count(obj) -> tuple[int, int]:
    """(vertices, triangles) of the evaluated mesh."""
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    tris = sum(max(0, len(p.vertices) - 2) for p in me.polygons)
    verts = len(me.vertices)
    ev.to_mesh_clear()
    return verts, tris


def smooth_vertices(obj, iterations: int = 2, factor: float = 0.5, mask=None) -> None:
    """Light Laplacian relaxation to remove loft ripples."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    for _ in range(iterations):
        moves = {}
        for v in bm.verts:
            if mask is not None and not mask(v.co):
                continue
            nbrs = [e.other_vert(v) for e in v.link_edges]
            if not nbrs:
                continue
            avg = Vector()
            for n in nbrs:
                avg += n.co
            avg /= len(nbrs)
            moves[v] = v.co.lerp(avg, factor)
        for v, co in moves.items():
            v.co = co
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def tune_shading(objs, terminator_geometry_offset: float = 1.0, terminator_offset: float = 1.0) -> None:
    """Cycles shadow-terminator offsets.

    Low-poly smooth-shaded organic surfaces otherwise show stair-stepped shadow
    boundaries that follow the topology - very visible on skin.
    """
    for obj in objs:
        if not hasattr(obj, "cycles"):
            continue
        try:
            obj.cycles.shadow_terminator_geometry_offset = terminator_geometry_offset
            obj.cycles.shadow_terminator_offset = terminator_offset
        except Exception:
            pass
