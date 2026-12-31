"""The 22,500 blocks of the portfolio (https://rajdipdhar2007.github.io/) in Blender: its own formations, one instance per block, any shape into any other.

blocks.npz was exported from the site: place, size, colour, turn and picture of every block, for each shape.
"""
from __future__ import annotations
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *  # noqa: E402,F403

LAY = dict(face=0, voxel=1, globe=2)
D = np.load(Path(__file__).with_name("blocks.npz")); D = {k: D[k] for k in D.files}; N = D["P"].shape[1]
RND = np.random.default_rng(4); SEED = RND.random(N).astype(np.float32); AXIS = RND.normal(size=(N, 3)); AXIS /= np.linalg.norm(AXIS, axis=1)[:, None]

class Shape:
    """Positions, sizes, turns and colours of every block, in Blender axes."""
    def __init__(s, name=None, k=1.0, at=(0, 0, 0), rot=(0, 0, 0)):
        if name:
            i = LAY[name]; P, S, C, Q, U = (D[q][i].astype(np.float64) for q in "PSCQU"); s.pic = (P[:, 3] > .5).astype(float)
            P, C, m = P[:, :3].copy(), C[:, :3].copy(), C[:, 3].copy()
            s.P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], -1); s.S = np.stack([S[:, 0], S[:, 2], S[:, 1]], -1); s.C, s.M, s.U, s.G = C, m, U, S[:, 3]
            s.Q = np.stack([Q[:, 3], Q[:, 0], -Q[:, 2], Q[:, 1]], -1)
        s.k, s.at, s.rot = k, at, rot
    def world(s, rot=None, at=None):
        from mathutils import Euler
        e = Euler(rot if rot is not None else s.rot, 'ZYX'); R = np.array(e.to_matrix()); q = np.array(e.to_quaternion())
        return s.P @ R.T * s.k + np.array(at if at is not None else s.at), s.S * s.k, qmul(np.broadcast_to(q, (N, 4)), s.Q)
def qmul(a, b):
    w, x, y, z = a.T; W, X, Y, Z = b.T
    return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)
smooth = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))

def bricks(texA=None, texB=None, rough=.45, coat=.25):
    """The object that holds all blocks. Returns put(P, S, Q, C, U, M, pic, picB mix)."""
    b = .5; c = .055   # one block: a cube with small bevels, uv on every side, `side` = 1 front, 2 top, 0 rest
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=c, segments=2, profile=.6, affect="EDGES"); me = bpy.data.meshes.new("block"); bm.to_mesh(me); bm.free()
    uv = me.uv_layers.new(name="uv"); sd = me.attributes.new("side", "FLOAT", "FACE")
    for p in me.polygons:
        n = p.normal; p.use_smooth = True; sd.data[p.index].value = 1 if n.y < -.5 else 2 if n.z > .72 else 0
        for li in p.loop_indices: v = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (v.x + .5, v.y + .5) if abs(n.z) > .72 else (v.y + .5, v.z + .5) if abs(n.x) > .72 else (v.x + .5, v.z + .5)
    blk = bpy.data.objects.new("block", me); bpy.context.collection.objects.link(blk); blk.hide_render = blk.hide_viewport = True
    m = mat("brick", WHITE, rough, coat=coat); nt = m.node_tree; X = nt.nodes; bs = X["Principled BSDF"]; me.materials.append(m)
    def at_(name, kind="INSTANCER"): a = X.new("ShaderNodeAttribute"); a.attribute_name, a.attribute_type = name, kind; return a
    def mth(op, a, b=None, c=None):
        q = X.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: nt.links.new(v, q.inputs[i])
        return q.outputs[0]
    def mixc(f, a, b, bl="MIX"):
        q = X.new("ShaderNodeMix"); q.data_type, q.blend_type = "RGBA", bl; ip = {s.identifier: s for s in q.inputs}
        for s, v in ((ip["Factor_Float"], f), (ip["A_Color"], a), (ip["B_Color"], b)):
            if isinstance(v, (int, float, tuple)): s.default_value = v
            else: nt.links.new(v, s)
        return next(o for o in q.outputs if o.identifier == "Result_Color")
    col, ua, extra, side = at_("col"), at_("ua"), at_("extra"), at_("side", "GEOMETRY"); uvn = X.new("ShaderNodeUVMap"); uvn.uv_map = "uv"
    sep = X.new("ShaderNodeSeparateXYZ"); nt.links.new(uvn.outputs[0], sep.inputs[0]); se = X.new("ShaderNodeSeparateColor"); nt.links.new(extra.outputs["Color"], se.inputs[0]); su = X.new("ShaderNodeSeparateColor"); nt.links.new(ua.outputs["Color"], su.inputs[0])
    front = mth("COMPARE", side.outputs["Fac"], 1.0, .1); top = mth("COMPARE", side.outputs["Fac"], 2.0, .1)
    # grass and grain: six by six pixels on every side
    sn = X.new("ShaderNodeVectorMath"); sn.operation = "SNAP"; sn.inputs[1].default_value = (1 / 6,) * 3; nt.links.new(uvn.outputs[0], sn.inputs[0]); wn = X.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "4D"; nt.links.new(sn.outputs[0], wn.inputs["Vector"]); nt.links.new(extra.outputs["Alpha"], wn.inputs["W"])
    dirt = mth("MULTIPLY", mth("MULTIPLY", se.outputs[1], mth("SUBTRACT", 1, top)), mth("LESS_THAN", mth("ADD", sep.outputs[1], mth("MULTIPLY", wn.outputs[0], .14)), .74))
    base = mixc(dirt, col.outputs["Color"], (.25, .125, .055, 1)); base = mixc(se.outputs[2], base, mixc(wn.outputs[0], (.72, .72, .72, 1), (1.22, 1.22, 1.22, 1)), "MULTIPLY")
    if texA:
        cu = X.new("ShaderNodeCombineXYZ"); nt.links.new(mth("MULTIPLY_ADD", sep.outputs[0], su.outputs[2], su.outputs[0]), cu.inputs[0]); nt.links.new(mth("MULTIPLY_ADD", sep.outputs[1], ua.outputs["Alpha"], su.outputs[1]), cu.inputs[1])
        t = X.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(texA)); nt.links.new(cu.outputs[0], t.inputs[0]); base = mixc(mth("MULTIPLY", se.outputs[0], front), base, t.outputs[0])
    nt.links.new(base, bs.inputs["Base Color"])
    # points -> instances
    pm = bpy.data.meshes.new("pts"); pm.vertices.add(N)
    A = {n: pm.attributes.new(n, k, "POINT") for n, k in (("scl", "FLOAT_VECTOR"), ("rot", "QUATERNION"), ("col", "FLOAT_COLOR"), ("ua", "FLOAT_COLOR"), ("extra", "FLOAT_COLOR"))}
    ob = bpy.data.objects.new("bricks", pm); bpy.context.collection.objects.link(ob); g = bpy.data.node_groups.new("inst", "GeometryNodeTree"); g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    I, O, ip, oi = (g.nodes.new(k) for k in ("NodeGroupInput", "NodeGroupOutput", "GeometryNodeInstanceOnPoints", "GeometryNodeObjectInfo")); oi.inputs[0].default_value = blk
    def na(n, k): q = g.nodes.new("GeometryNodeInputNamedAttribute"); q.data_type = k; q.inputs[0].default_value = n; return next(o for o in q.outputs if o.enabled)
    g.links.new(I.outputs[0], ip.inputs["Points"]); g.links.new(oi.outputs["Geometry"], ip.inputs["Instance"]); g.links.new(na("rot", "QUATERNION"), ip.inputs["Rotation"]); g.links.new(na("scl", "FLOAT_VECTOR"), ip.inputs["Scale"]); g.links.new(ip.outputs[0], O.inputs[0])
    md = ob.modifiers.new("inst", "NODES"); md.node_group = g
    def put(P, S, Q, C, U, M, pic):
        f = np.float32; S = np.where(S < 1e-5, 1e-5, S); pm.vertices.foreach_set("co", P.astype(f).ravel()); A["scl"].data.foreach_set("vector", S.astype(f).ravel()); A["rot"].data.foreach_set("value", Q.astype(f).ravel())
        A["col"].data.foreach_set("color", np.c_[C, np.ones(N)].astype(f).ravel()); A["ua"].data.foreach_set("color", U.astype(f).ravel())
        A["extra"].data.foreach_set("color", np.c_[pic, M == 1, (M == 1) | (M == 2), SEED * 50].astype(f).ravel()); pm.update(); ob.update_tag()
    return put

def morph(a, b, e, rot_a=None, rot_b=None, at_a=None, at_b=None, lift=1.6, spin=5.0, swirl=.9):
    """Between two shapes; e in 0..1 for every block (array)."""
    pa, sa, qa = a.world(rot_a, at_a); pb, sb, qb = b.world(rot_b, at_b); e = np.broadcast_to(e, (N,)); E = smooth(e)[:, None]; mid = np.sin(np.pi * smooth(e))[:, None]
    P = pa * (1 - E) + pb * E; P[:, 2] += mid[:, 0] * lift * (.4 + 1.0 * SEED); P[:, :2] += AXIS[:, :2] * mid * swirl
    S = sa * (1 - E) + sb * E; lo = np.minimum(np.where(sa.min(1) > 1e-4, sa.min(1), 9), np.where(sb.min(1) > 1e-4, sb.min(1), 9)); lo = np.where(lo > 8, 0, lo); S = S * (1 - mid * .85) + lo[:, None] * 1.25 * mid * .85 * ((sa.min(1) > 1e-4) * (1 - E[:, 0]) + (sb.min(1) > 1e-4) * E[:, 0] > .3)[:, None]
    qb = np.where((qa * qb).sum(1)[:, None] < 0, -qb, qb); Q = qa * (1 - E) + qb * E; Q /= np.linalg.norm(Q, axis=1)[:, None]
    an = mid[:, 0] * spin * (.3 + SEED); Q = qmul(np.c_[np.cos(an / 2), AXIS * np.sin(an / 2)[:, None]], Q)
    h = (E[:, 0] > .5); near_a, near_b = 1 - np.clip(E[:, 0] * 8, 0, 1), np.clip(E[:, 0] * 8 - 7, 0, 1)
    return P, S, Q, a.C * (1 - E) + b.C * E, np.where(h[:, None], b.U, a.U), np.where(h, b.M, a.M), np.where(h, b.pic * near_b, a.pic * near_a)
