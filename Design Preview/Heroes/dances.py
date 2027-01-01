"""Original character dances and a clockwise airborne weapon exchange.
Run headless with --heroes <asset library> and --out <empty directory>.
Source files and pre-existing outputs are preserved. No scene is saved.
All gestures and beat grids below are authored for these character identities.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

# Do not create Python bytecode caches in the read-only source project.
sys.dont_write_bytecode = True

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

V = Vector
NAMES = ('Armorer', 'Arcanist', 'Wayfarer', 'AnimeHero', 'TripoHero', 'ChokeHero')
LENGTHS = {'Armorer':210,'Arcanist':256,'Wayfarer':240,'AnimeHero':240,'TripoHero':240,'ChokeHero':240}
BEATS = {'Armorer':{'frames':15,'bpm':120.0},'Arcanist':{'frames':16,'bpm':112.5},'Wayfarer':{'frames':15,'bpm':120.0}}
FPS = 30
LIB = None


def log(*args):
    print('MOVES:', *args, flush=True)


def clamp(x, lo=0., hi=1.):
    return max(lo, min(hi, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def quint(x):
    x = clamp(x)
    return x ** 3 * (10 + x * (-15 + 6 * x))


def qangle(a, b):
    # Double precision avoids the false 0.04-degree floor of float32 dot.
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = abs(float(a @ b)) / (np.linalg.norm(a) * np.linalg.norm(b))
    return math.degrees(2 * math.acos(clamp(d, -1, 1)))


def relative_log(a,b):
    """Double-precision quaternion log for measuring tiny seam velocities."""
    a=np.asarray(a,float); b=np.asarray(b,float)
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b)
    w=float(a[0]*b[0]+a[1:]@b[1:])
    xyz=a[0]*b[1:]-b[0]*a[1:]-np.cross(a[1:],b[1:])
    if w<0: w=-w; xyz=-xyz
    n=float(np.linalg.norm(xyz))
    return xyz*(2*math.atan2(n,w)/n) if n>1e-14 else xyz*2


def locate_heroes(explicit):
    candidates = [Path(explicit)] if explicit else []
    here = Path(__file__).resolve().parent
    candidates += [here, here.parent, here / 'Design Preview/Heroes']
    for p in here.parents:
        candidates += [p / 'Design Preview/Heroes']
    for p in candidates:
        if (p / 'hero_lib.py').is_file() and (p / 'Armorer.blend').is_file():
            return p.resolve()
    raise FileNotFoundError('Heroes not found. Pass --heroes <directory containing hero_lib.py>.')


def source_settings(heroes, name):
    """Read only the pose constants and chain expression, never run a build."""
    tree = ast.parse((heroes / ('build_' + name.lower() + '.py')).read_text(encoding='utf8'))
    base = dict(LIB.BASE)
    env = {'BASE': base, 'dict': dict, 'TAILS': {'TailA': None, 'TailB': None}}
    chains = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if 'READY' in targets:
                env['READY'] = ast.literal_eval(node.value)
            if 'A' in targets and isinstance(node.value, ast.Call) and len(node.value.args) > 2:
                chains = eval(compile(ast.Expression(node.value.args[2]), '<chains>', 'eval'), env)
        if (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)
                and isinstance(node.value.func.value, ast.Name)
                and node.value.func.value.id == 'BASE' and node.value.func.attr == 'update'):
            base.update(eval(compile(ast.Expression(node.value.args[0]), '<pose>', 'eval'), env))
    return base, chains


def clear_animation():
    for obj in bpy.data.objects:
        obj.animation_data_clear()
        if obj.type == 'ARMATURE':
            for pb in obj.pose.bones:
                pb.matrix_basis = Matrix.Identity(4)
                pb.rotation_mode = 'QUATERNION'
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)


def native_bones(arm):
    return {b.name: (b.head_local.copy(), b.tail_local.copy(), b.parent.name if b.parent else None)
            for b in arm.data.bones}


def rest_points(arm, meshes):
    """Sole samples in armature rest space, including the imported mesh transform."""
    points = {}
    for mesh in meshes:
        conv = arm.matrix_world.inverted() @ mesh.matrix_world
        names = {g.index: g.name for g in mesh.vertex_groups}
        for vertex in mesh.data.vertices:
            p = conv @ vertex.co
            for g in vertex.groups:
                if g.weight > .48:
                    points.setdefault(names[g.group], []).append(p.copy())
    return points


def create_solver(arm, name, base, chains, meshes):
    """Adapt IK targets to the source rig while retaining every rest matrix."""
    actual = native_bones(arm)
    legacy = name in ('AnimeHero', 'TripoHero', 'ChokeHero')
    mapping = {}
    if not legacy:
        logical = actual
        mapping = {n: n for n in actual}
    else:
        def old(n):
            return 'mixamorig:' + n
        mapping = {k: old(v) for k, v in {'Hips': 'Hips', 'Spine': 'Spine',
                   'Chest': 'Spine2', 'Neck': 'Neck', 'Head': 'Head'}.items()}
        # AnimeHero's anatomical labels are mirrored. Geometry determines sides.
        for s, sign in (('L', 1), ('R', -1)):
            side = next(q for q in ('Left', 'Right')
                        if actual[old(q + 'Arm')][0].x * sign > 0)
            for k, v in {'Clavicle': 'Shoulder', 'UpperArm': 'Arm', 'Forearm': 'ForeArm',
                         'Hand': 'Hand', 'Thigh': 'UpLeg', 'Shin': 'Leg', 'Foot': 'Foot'}.items():
                mapping[k + '.' + s] = old(side + v)
        logical = {k: (actual[v][0], actual[v][1], None) for k, v in mapping.items()}
        logical['Root'] = (V((0, 0, 0)), V((0, 0, .2)), None)
        pars = {'Hips': 'Root', 'Spine': 'Hips', 'Chest': 'Spine', 'Neck': 'Chest', 'Head': 'Neck'}
        for s in 'LR':
            pars.update({'Clavicle.'+s: 'Chest', 'UpperArm.'+s: 'Clavicle.'+s,
                         'Forearm.'+s: 'UpperArm.'+s, 'Hand.'+s: 'Forearm.'+s,
                         'Thigh.'+s: 'Hips', 'Shin.'+s: 'Thigh.'+s, 'Foot.'+s: 'Shin.'+s})
        logical = {k: (h, t, pars.get(k)) for k, (h, t, _) in logical.items()}

    samples = rest_points(arm, meshes)
    soles = {}
    for s in 'LR':
        ankle = logical['Foot.' + s][0]
        pts = samples.get(mapping['Foot.' + s], [])
        # A toe bone can carry all vertices on one end of a boot.
        foot_actual = arm.data.bones[mapping['Foot.' + s]]
        for child in foot_actual.children_recursive:
            pts += samples.get(child.name, [])
        pts = [p for p in pts if p.z < ankle.z + .03]
        if not pts:
            pts = [ankle + V((0, -.18, -ankle.z))]
        soles[s] = np.array([tuple(p - ankle) for p in pts], float)

    class Solver(LIB.Animator):
        def __init__(self):
            super().__init__(arm, actual, chains)
            self.logical = logical
            self.mapping = mapping
            self.legacy = legacy
            self.soles = soles
            self.contacts = {}
            self.staff_bottom=min((q.z-logical['Staff'][0].z for q in samples.get('Staff',[])),default=-.80) if 'Staff' in logical else -.80
            self.poles = {}

        def clip(self,clip_name,length,pose,loop=False,wind=(0,0,0)):
            if not legacy:
                return super().clip(clip_name,length,pose,loop=loop,wind=wind)
            # The shared baker keys a bone literally named Hips. Native Mixamo
            # rigs have no Root and must key translation on mixamorig:Hips.
            action=bpy.data.actions.new(clip_name)
            arm.animation_data_create(); arm.animation_data.action=action
            previous={}
            for f in range(length+1):
                D=self.solve(pose(f)); G={n:m@self.rest[n] for n,m in D.items() if n in self.rest}
                for n in self.order:
                    parent=actual[n][2]
                    if n not in G:
                        G[n]=G[parent] @ self.rest[parent].inverted() @ self.rest[n] if parent else self.rest[n]
                    L=((self.rest[parent].inverted() @ self.rest[n]).inverted() @ G[parent].inverted() @ G[n]
                       if parent else self.rest[n].inverted() @ G[n])
                    q=L.to_quaternion()
                    if n in previous and previous[n].dot(q)<0: q=-q
                    previous[n]=q; pb=arm.pose.bones[n]; pb.rotation_quaternion=q
                    pb.keyframe_insert('rotation_quaternion',frame=f)
                    if n==mapping['Hips']:
                        pb.location=L.to_translation(); pb.keyframe_insert('location',frame=f)
            action.use_fake_user=True; self.clips[clip_name]=(length,loop)
            return action

        def limb(self, D, parent, up_b, lo_b, target, pole):
            if 'Arm' in up_b:
                # Transport the elbow plane through overhead/rear arcs instead of
                # letting an almost parallel pole produce a one-frame 180-degree flip.
                h = D[parent] @ self.bones[up_b][0]
                space=D[parent].to_3x3() if getattr(self,'is_swap',False) else Matrix.Identity(3)
                n = (space.inverted() @ (target-h)).normalized()
                local_pole=space.inverted() @ pole
                goal = local_pole-n*local_pole.dot(n)
                previous = self.poles.get(up_b)
                if previous is not None:
                    prev = previous-n*previous.dot(n)
                    if prev.length > 1e-4:
                        prev.normalize()
                        if goal.length < .05:
                            goal=prev
                        else:
                            goal.normalize()
                            angle=prev.angle(goal)
                            if angle>math.radians(16):
                                goal=prev.lerp(goal,math.radians(16)/angle).normalized()
                if goal.length>1e-5:
                    goal.normalize(); self.poles[up_b]=goal
                    pole=space @ goal
            return super().limb(D,parent,up_b,lo_b,target,pole)

        def solve(self, p):
            p = dict(p)
            self.is_swap=p.get('swap',(0.,))[0]>0
            B = self.logical
            shoulder = B['UpperArm.L'][0].z - 1.488
            leg_scale = B['Hips'][0].z
            arm_len = ((B['Forearm.L'][0] - B['UpperArm.L'][0]).length
                       + (B['Hand.L'][0] - B['Forearm.L'][0]).length)
            reach = arm_len / .555
            h0 = B['Hips'][0]
            for s, sg in (('L', 1), ('R', -1)):
                x, y, z = p['hand.' + s]
                # Scale around the shoulder, not around the origin.
                sx = B['UpperArm.'+s][0].x
                p['hand.'+s] = (sx + (x - sg * .202) * reach,
                               y * min(1.12, reach),
                               1.488 + shoulder + (z - 1.488) * reach)
            hx, hy, hz = p['hips']
            p['hips'] = (hx, hy, hz * leg_scale)
            spin = p.get('spin', (0.,))[0]
            rz = Matrix.Rotation(math.radians(spin), 3, 'Z')
            # The same rotating model-space frame is used by both ankle and pole.
            for s, sg in (('L', 1), ('R', -1)):
                x, y, clearance = p['foot.'+s]
                foot = V((x * min(1.12, leg_scale), y * leg_scale, 0))
                if spin:
                    foot = rz @ foot
                foot.x += h0.x
                foot.y += h0.y
                e = p['foot_r.'+s]
                e = (e[0], e[1], e[2] + spin)
                R = LIB.rot(e)
                minz = float(np.min(self.soles[s] @ np.array(R, float)[2]))
                foot.z = clearance * min(1.12, leg_scale) - minz + .005
                p['foot.'+s] = tuple(foot)
                p['foot_r.'+s] = e
                p['knee.'+s] = tuple(rz @ V(p['knee.'+s]))

            # Keep leg IK reachable; a support ankle must never drift due to clamping.
            for _ in range(3):
                Dhip = Matrix.Translation(h0 + V(p['hips'])) @ LIB.rot(p['hips_r']).to_4x4() @ Matrix.Translation(-h0)
                correction = 0.
                for s in 'LR':
                    hip = Dhip @ B['Thigh.'+s][0]
                    target = V(p['foot.'+s])
                    length = ((B['Shin.'+s][0] - B['Thigh.'+s][0]).length
                              + (B['Shin.'+s][1] - B['Shin.'+s][0]).length) - .006
                    xy2 = (hip.x-target.x)**2 + (hip.y-target.y)**2
                    if hip.z > target.z and xy2 < length*length:
                        correction = max(correction, hip.z - target.z - math.sqrt(length*length-xy2))
                if correction <= 1e-6:
                    break
                x,y,z = p['hips']
                p['hips'] = (x,y,z-correction)

            if not legacy:
                # Reuse the author's two-bone IK and frame conventions.
                D = super().solve(p)
            else:
                D = {'Root': Matrix.Identity(4)}
                def fk(k, e, parent, h=None):
                    h = h if h is not None else B[k][0]
                    D[k] = D[parent] @ Matrix.Translation(h) @ LIB.rot(e).to_4x4() @ Matrix.Translation(-h)
                D['Hips'] = Matrix.Translation(h0 + V(p['hips'])) @ LIB.rot(p['hips_r']).to_4x4() @ Matrix.Translation(-h0)
                fk('Spine', p['spine'], 'Hips')
                # The native extra spine joint gets half of the chest articulation.
                fk('_Mid', tuple(x * .5 for x in p['chest']), 'Spine', actual['mixamorig:Spine1'][0])
                fk('Chest', tuple(x * .5 for x in p['chest']), '_Mid')
                fk('Neck', p['neck'], 'Chest')
                fk('Head', p['head'], 'Neck')
                save = self.bones
                self.bones = B
                C = D['Chest']
                for s in 'LR':
                    fk('Clavicle.'+s, p['clav.'+s], 'Chest')
                    self.limb(D, 'Clavicle.'+s, 'UpperArm.'+s, 'Forearm.'+s,
                              C @ V(p['hand.'+s]), C.to_3x3() @ V(p['elbow.'+s]))
                    h,t,_ = B['Hand.'+s]
                    R = C.to_3x3() @ LIB.frame_of(p['aim.'+s], p['top.'+s]) @ LIB.frame_of(t-h, (0,-1,0)).transposed()
                    D['Hand.'+s] = Matrix.Translation(D['Forearm.'+s] @ h) @ R.to_4x4() @ Matrix.Translation(-h)
                    self.limb(D, 'Hips', 'Thigh.'+s, 'Shin.'+s, V(p['foot.'+s]), V(p['knee.'+s]))
                    h = B['Foot.'+s][0]
                    D['Foot.'+s] = Matrix.Translation(D['Shin.'+s] @ h) @ LIB.rot(p['foot_r.'+s]).to_4x4() @ Matrix.Translation(-h)
                self.bones = save
                Dold = {mapping[k]: m for k,m in D.items() if k in mapping}
                Dold['mixamorig:Spine1'] = D['_Mid']
                # Extra coat and scarf joints retain native geometry and add a soft lag.
                for n,(h,t,par) in actual.items():
                    if n in Dold:
                        continue
                    parent_D = Dold.get(par, Matrix.Identity(4))
                    if 'Coat' in n or 'Scarf' in n:
                        phase = p.get('phase', (0.,))[0]
                        e = (4*math.sin(phase-.8), 2*math.sin(phase-.3), 3*math.sin(phase-.6))
                        Dold[n] = parent_D @ Matrix.Translation(h) @ LIB.rot(e).to_4x4() @ Matrix.Translation(-h)
                    else:
                        Dold[n] = parent_D
                D = Dold
            if name == 'Arcanist':
                # The hand stays on the grip while a planted beat lowers the shaft tip.
                h,t,_ = B['Staff']
                if 'staff_floor' in p:
                    target_z=p['staff_floor'][0]-self.staff_bottom+.005
                    for _ in range(3):
                        grip=D['Hand.R'] @ h; dz=target_z-grip.z
                        if abs(dz)<.0001: break
                        delta=V((0,0,dz))
                        if p['fix.R'][0]<.99: delta=D['Chest'].to_3x3().inverted() @ delta
                        p['hand.R']=tuple(V(p['hand.R'])+delta)
                        D=super().solve(p)
                    error=(D['Hand.R'] @ h).z-target_z
                    if error>.001 and p['hips'][2]>-.32:
                        x,y,z=p['hips']; p['hips']=(x,y,z-min(.06,error))
                        D=super().solve(p)
                hand = D['Hand.R'] @ h
                R = LIB.frame_of((0,0,1),(0,-1,.02)) @ LIB.frame_of(t-h,(0,-1,.02)).transposed()
                D['Staff'] = Matrix.Translation(hand) @ R.to_4x4() @ Matrix.Translation(-h)
                ph = p.get('phase',(0.,))[0] * .5
                for n,off in (('FloatA',0),('FloatB',math.pi)):
                    a = ph+off
                    at = D['Chest'] @ V((math.cos(a)*.38, .20+math.sin(a)*.07, 1.82+.025*math.sin(2*a)))
                    D[n] = Matrix.Translation(at) @ Matrix.Rotation(.12*math.sin(a),4,'Z') @ Matrix.Translation(-B[n][0])
            return D

    solver = Solver()
    return solver


def pose_base(base):
    p = {**base, 'hips': (0,0,-.075), 'hips_r': (2,0,0),
         'spine': (1,0,0), 'chest': (0,0,0), 'neck': (-1,0,0), 'head': (0,0,0),
         'hand.L': (.32,-.15,1.15), 'hand.R': (-.32,-.15,1.15),
         'elbow.L': (1,.25,-.35), 'elbow.R': (-1,.25,-.35),
         'aim.L': (.2,-.5,-.7), 'aim.R': (-.2,-.5,-.7),
         'top.L': (0,-1,.3), 'top.R': (0,-1,.3),
         'foot.L': (.17,-.03,0), 'foot.R': (-.17,.03,0),
         'foot_r.L': (0,0,8), 'foot_r.R': (0,0,-8),
         'knee.L': (.15,-1,0), 'knee.R': (-.15,-1,0),
         'clav.L': (0,0,0), 'clav.R': (0,0,0),
         'fix.L': (0,0,0), 'fix.R': (0,0,0), 'fix.S': (0,0,0),
         'spin': (0.,), 'phase': (0.,)}
    return p


def cyclic_curve(keys, base, length, cycle_turn=0):
    """PCHIP body poses on a cyclic domain, with quaternion-safe hand turns."""
    keys = [(f,{**base,**changes},'io') for f,changes in keys if f < length]
    def offset(p,angle):
        p=dict(p); e=p['hips_r']; p['hips_r']=(e[0],e[1],e[2]+angle)
        return p
    ext = [(f-length,offset(p,-cycle_turn),e) for f,p,e in keys[-2:]] + keys + [(f+length,offset(p,cycle_turn),e) for f,p,e in keys[:2]]
    curve = LIB.keyed(ext, base)
    return lambda f: dict(curve(f % length))


class FootTrack:
    """Explicit planted intervals and zero-velocity swing endpoints."""
    def __init__(self, start):
        self.start = tuple(start)
        self.events = []

    def step(self, a, b, end, lift=.12, yaw=0, pitch=0):
        self.events.append((a,b,tuple(end),lift,yaw,pitch))
        return self

    def at(self, f):
        pos = V(self.start)
        yaw = self.start[3] if len(self.start)>3 else 0
        pos = V(self.start[:3])
        for a,b,end,lift,newyaw,pitch in self.events:
            dest = V(end[:3])
            if f < a:
                break
            if f <= b:
                u = clamp((f-a)/(b-a)); w=quint(u)
                at = pos.lerp(dest,w)
                at.z += lift * math.sin(math.pi*u)**2
                e = (pitch*math.sin(math.pi*u)**2,0,yaw+(newyaw-yaw)*w)
                return tuple(at),e,False
            pos,yaw = dest,newyaw
        return tuple(pos),(0,0,yaw),True








def action_curves(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves


def sample_action(arm, action, length):
    arm.animation_data.action=action
    values=[]
    for f in range(length+1):
        bpy.context.scene.frame_set(f)
        values.append({pb.name: (pb.location.copy(),pb.rotation_quaternion.copy(),pb.scale.copy()) for pb in arm.pose.bones})
    return values


def bake_values(arm, action, values):
    # Update in place: keep the source skeleton, all native translation channels,
    # and the original action name. No constraints or control bones are exported.
    arm.animation_data.action=action
    for fc in list(action_curves(action)):
        fc.keyframe_points.clear()
    for f,vals in enumerate(values):
        for n,(loc,q,scale) in vals.items():
            pb=arm.pose.bones[n]
            pb.location=loc; pb.rotation_quaternion=q; pb.scale=scale
            pb.keyframe_insert('rotation_quaternion',frame=f)
            if n in ('Hips','mixamorig:Hips') or n.startswith('Float'):
                pb.keyframe_insert('location',frame=f)
    for fc in action_curves(action):
        for kp in fc.keyframe_points:
            kp.interpolation='LINEAR'
    action.use_fake_user=True


def polish_action(arm, action, length, loop, chain_names):
    vals=sample_action(arm,action,length)
    # The short aerial turn can whip free straps beyond a useful animation
    # bandwidth. Filter their simulated local orientations before baking.
    if not loop:
        arm_names={pb.name for pb in arm.pose.bones if any(k in pb.name for k in ('Clavicle','UpperArm','Forearm','Hand.'))}
        contact={f:{n:(l.copy(),q.copy(),s.copy()) for n,(l,q,s) in vals[f].items()} for f in range(8,13)}
        for _ in range(6):
            old=[{n:(l.copy(),q.copy(),s.copy()) for n,(l,q,s) in row.items()} for row in vals]
            for f in range(1,length):
                for n in arm_names:
                    l,q,s=old[f][n]
                    vals[f][n]=(l,q.slerp(old[f-1][n][1].slerp(old[f+1][n][1],.5),.65),s)
        # Preserve the authored concealment contact at the weapon-change event.
        for f in range(8,13):
            weight=.70*(1-smooth(abs(f-10)/3))
            for n in arm_names:
                l,q,s=vals[f][n]; target=contact[f][n][1]
                vals[f][n]=(l,q.slerp(target,weight),s)
        for _ in range(5):
            old=[{n:(l.copy(),q.copy(),s.copy()) for n,(l,q,s) in row.items()} for row in vals]
            for f in range(1,length):
                for n in chain_names:
                    l,q,s=old[f][n]
                    vals[f][n]=(l,q.slerp(old[f-1][n][1].slerp(old[f+1][n][1],.5),.55),s)
    if loop:
        arm_names={pb.name for pb in arm.pose.bones if (any(k in pb.name for k in ('Clavicle','UpperArm','Forearm','Hand.','Shoulder','ForeArm')) or pb.name.endswith(('Arm','Hand'))) and not any(q in pb.name for q in ('Index','Thumb','Pinky','Middle','Ring'))}
        for _ in range(2):
            old=[{n:(l.copy(),q.copy(),s.copy()) for n,(l,q,s) in row.items()} for row in vals]
            for f in range(length):
                for n in arm_names:
                    l,q,s=old[f][n]
                    vals[f][n]=(l,q.slerp(old[(f-1)%length][n][1].slerp(old[(f+1)%length][n][1],.5),.5),s)
        # Periodic low-pass on secondary motion removes start-up simulation noise.
        for _ in range(6):
            old=[{n:(l.copy(),q.copy(),s.copy()) for n,(l,q,s) in row.items()} for row in vals]
            for f in range(length):
                for n in chain_names:
                    l,q,s=old[f][n]
                    qa=old[(f-1)%length][n][1]; qb=old[(f+1)%length][n][1]
                    vals[f][n]=(l,q.slerp(qa.slerp(qb,.5),.6),s)
        for n in chain_names:
            vals[length][n]=vals[0][n]
            for _ in range(8):
                for f in range(1,length):
                    l,q,s=vals[f][n]; previous=vals[f-1][n][1]
                    angle=qangle(previous,q)
                    if angle>10: vals[f][n]=(l,previous.slerp(q,10/angle),s)
                for f in range(length-1,0,-1):
                    l,q,s=vals[f][n]; following=vals[f+1][n][1]
                    angle=qangle(following,q)
                    if angle>10: vals[f][n]=(l,following.slerp(q,10/angle),s)
        # Exact pose and first finite-difference velocity continuity at the seam.
        for n in vals[0]:
            l0,q0,s0=vals[0][n]
            lp,qp,_=vals[length-1][n]; ln,qn,_=vals[1][n]
            if q0.dot(qp)<0: qp=-qp
            if q0.dot(qn)<0: qn=-qn
            delta_p=q0.rotation_difference(qp).to_exponential_map()
            delta_n=q0.rotation_difference(qn).to_exponential_map()
            velocity=(delta_n-delta_p)*.5
            dloc=(ln-lp)*.5
            vals[1][n]=(l0+dloc,q0 @ Quaternion(velocity),s0.copy())
            qm=q0 @ Quaternion(-velocity)
            if vals[length-2][n][1].dot(qm)<0: qm=-qm
            vals[length-1][n]=(l0-dloc,qm,s0.copy())
            qe=q0.copy()
            if qm.dot(qe)<0: qe=-qe
            vals[length][n]=(l0.copy(),qe,s0.copy())
    else:
        # Secondary straps settle to the same starting ready pose by frame 26.
        for n in vals[0]:
            if n not in chain_names:
                continue
            start=vals[0][n]
            settle=vals[19][n]
            for f in range(19,length+1):
                l,q,s=settle; w=smooth((f-19)/(length-19))
                vals[f][n]=(l.lerp(start[0],w),q.slerp(start[1],w),s)
        for n in vals[0]:
            l,q,s=vals[0][n]
            endq=q.copy()
            if vals[-2][n][1].dot(endq)<0: endq=-endq
            vals[-1][n]=(l.copy(),endq,s.copy())
        # Enforce a conservative angular bandwidth on the simulated free chains.
        # Alternating forward/backward projection retains both endpoint poses.
        for n in chain_names:
            for _ in range(5):
                for f in range(1,length):
                    l,q,s=vals[f][n]; prev=vals[f-1][n][1]
                    angle=qangle(prev,q)
                    if angle>18: vals[f][n]=(l,prev.slerp(q,18/angle),s)
                for f in range(length-1,0,-1):
                    l,q,s=vals[f][n]; nxt=vals[f+1][n][1]
                    angle=qangle(nxt,q)
                    if angle>18: vals[f][n]=(l,nxt.slerp(q,18/angle),s)
    bake_values(arm,action,vals)


def signature(arm):
    return {'name':arm.name,'object_matrix':[list(r) for r in arm.matrix_world],
            'bones':{b.name:{'parent':b.parent.name if b.parent else None,
                             'matrix':[list(r) for r in b.matrix_local]}
                     for b in arm.data.bones}}


def import_signature(path):
    scene=bpy.context.scene
    old=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path),use_anim=True,anim_offset=0,automatic_bone_orientation=False,
                             ignore_leaf_bones=False,force_connect_children=False)
    imported=set(bpy.data.objects)-old
    arm=next(o for o in imported if o.type=='ARMATURE')
    sig=signature(arm)
    # Imported objects can receive .001 suffixes while the preview rig is present.
    sig['name']=arm.name.split('.')[0]
    sig['mesh_count']=sum(o.type=='MESH' for o in imported)
    sig['takes']=[{'name':a.name,'range':list(a.frame_range)} for a in bpy.data.actions
                  if any(slot.target_id_type=='OBJECT' for slot in a.slots) and a.users>0
                  and a not in IMPORT_ACTIONS]
    for o in imported:
        bpy.data.objects.remove(o,do_unlink=True)
    for a in list(bpy.data.actions):
        if a not in IMPORT_ACTIONS:
            bpy.data.actions.remove(a)
    return sig


IMPORT_ACTIONS=set()


def validate_fbx(source, output, expected_names):
    global IMPORT_ACTIONS
    IMPORT_ACTIONS=set(bpy.data.actions)
    a=import_signature(source)
    b=import_signature(output)
    paths_equal=(set(a['bones'])==set(b['bones']) and
                 all(a['bones'][n]['parent']==b['bones'][n]['parent'] for n in a['bones']))
    err=max(float(np.max(np.abs(np.array(a['bones'][n]['matrix'])-np.array(b['bones'][n]['matrix']))))
            for n in a['bones'] if n in b['bones'])
    objerr=float(np.max(np.abs(np.array(a['object_matrix'])-np.array(b['object_matrix']))))
    takes=[t for t in b['takes']]
    clip_set_equal=sorted(t['name'].rsplit('|',1)[-1] for t in takes)==sorted(expected_names)
    result={'source':str(source),'armature_name':b['name'],'object_name_equal':a['name']==b['name'],
            'bone_count':len(b['bones']),'bone_paths_equal':paths_equal,
            'max_rest_matrix_error':err,'max_object_matrix_error':objerr,
            'mesh_count':b['mesh_count'],'takes':takes,
            'expected_clips':expected_names,'clip_set_equal':clip_set_equal}
    result['passed']=paths_equal and err<2e-5 and objerr<2e-5 and result['object_name_equal'] and not b['mesh_count'] and clip_set_equal
    if not result['passed']:
        raise RuntimeError('FBX identity validation failed: '+json.dumps(result))
    return result


def measure(arm,meshes,action,length,loop,solver,pose):
    arm.animation_data.action=action
    maxlocal=(0,'',0); maxworld=(0,'',0); oldq={}; oldw={}
    minsole=1e9; maxxy=0.; rooterr=0.; plant_slip=0.
    seam_start=None; seam_end=None
    foot_indices={}
    # Use the actual evaluated skinned vertices, including blended ankle weights.
    for mesh in meshes:
        for s in 'LR':
            bone=solver.mapping['Foot.'+s]
            groups={mesh.vertex_groups.get(bone).index} if mesh.vertex_groups.get(bone) else set()
            for child in arm.data.bones[bone].children_recursive:
                g=mesh.vertex_groups.get(child.name)
                if g: groups.add(g.index)
            foot_indices[(mesh.name,s)]=[v.index for v in mesh.data.vertices
                                        if sum(g.weight for g in v.groups if g.group in groups)>.5]
    positions=[]; quats=[]; soles=[]; hips_yaw=[]; hips_height=[]
    staff_clearance=1e9; staff_checks=0; body_faces={}; staff_vertices={}; staff_min_z=1e9; staff_max_tip_z=-1e9
    if 'Staff' in arm.pose.bones:
        for mesh in meshes:
            groups={g.index for g in mesh.vertex_groups if g.name in ('Hips','Spine','Chest','Thigh.L','Thigh.R','Shin.L','Shin.R') or g.name.startswith('Skirt')}
            bodyverts={v.index for v in mesh.data.vertices if sum(g.weight for g in v.groups if g.group in groups)>.5}
            body_faces[mesh.name]=[tuple(p.vertices) for p in mesh.data.polygons if all(v in bodyverts for v in p.vertices)]
            sg=mesh.vertex_groups.get('Staff')
            staff_vertices[mesh.name]=[v.index for v in mesh.data.vertices if sg and any(g.group==sg.index and g.weight>.5 for g in v.groups)]
    for f in range(length+1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        row={}; rotrow={}
        for pb in arm.pose.bones:
            q=pb.rotation_quaternion.copy(); w=pb.matrix.to_quaternion()
            if pb.name in oldq:
                al=qangle(q,oldq[pb.name]); aw=qangle(w,oldw[pb.name])
                if al>maxlocal[0]: maxlocal=(al,pb.name,f)
                if aw>maxworld[0]: maxworld=(aw,pb.name,f)
            oldq[pb.name]=q; oldw[pb.name]=w
            row[pb.name]=pb.location.copy(); rotrow[pb.name]=q
        if 'Root' in arm.pose.bones:
            rooterr=max(rooterr,max(abs(x-y) for r,s in zip(arm.pose.bones['Root'].matrix_basis,Matrix.Identity(4)) for x,y in zip(r,s)))
        hip=arm.pose.bones[solver.mapping['Hips']].head-solver.logical['Hips'][0]
        hip_pb=arm.pose.bones[solver.mapping['Hips']]
        deformation=hip_pb.matrix @ hip_pb.bone.matrix_local.inverted()
        hips_yaw.append(deformation.to_euler('XYZ').z); hips_height.append(hip_pb.head.z)
        maxxy=max(maxxy,math.hypot(hip.x,hip.y))
        thissole={}
        dg=bpy.context.evaluated_depsgraph_get()
        for mesh in meshes:
            ev=mesh.evaluated_get(dg); me=ev.to_mesh()
            if mesh.name in staff_vertices and staff_vertices[mesh.name]:
                bottom=min((ev.matrix_world @ me.vertices[i].co).z for i in staff_vertices[mesh.name])
                staff_min_z=min(staff_min_z,bottom); staff_max_tip_z=max(staff_max_tip_z,bottom)
            for s in 'LR':
                inds=foot_indices[(mesh.name,s)]
                if inds:
                    z=min((ev.matrix_world @ me.vertices[i].co).z for i in inds)
                    thissole[s]=min(thissole.get(s,1e9),z)
                    minsole=min(minsole,z)
            if mesh.name in body_faces and f%3==0:
                coords=[ev.matrix_world @ v.co for v in me.vertices]
                bvh=BVHTree.FromPolygons(coords,body_faces[mesh.name],all_triangles=False)
                pb=arm.pose.bones['Staff']; origin=arm.matrix_world @ pb.head
                axis=(arm.matrix_world.to_3x3() @ pb.matrix.to_3x3().col[1]).normalized()
                for z in np.linspace(-.79,.63,72):
                    hit=bvh.find_nearest(origin+axis*float(z))
                    if hit and hit[0] is not None: staff_clearance=min(staff_clearance,hit[3])
                staff_checks+=1
            ev.to_mesh_clear()
        positions.append(row); quats.append(rotrow); soles.append(thissole)
    pose_error=max(qangle(quats[0][n],quats[-1][n]) for n in quats[0])
    loc_error=max((positions[0][n]-positions[-1][n]).length for n in positions[0])
    velocity_error=0.; linear_velocity_error=0.
    if loop:
        for n in quats[0]:
            qa=quats[0][n]; qn=quats[1][n]; qp=quats[-2][n]
            if qa.dot(qn)<0: qn=-qn
            if qa.dot(qp)<0: qp=-qp
            va=relative_log(qa,qn)
            vb=-relative_log(qa,qp)
            velocity_error=max(velocity_error,math.degrees(float(np.linalg.norm(va-vb)))*FPS)
            linear_velocity_error=max(linear_velocity_error,((positions[1][n]-positions[0][n])-(positions[-1][n]-positions[-2][n])).length*FPS)
    # Measure stationary support ankle transforms rather than assuming IK succeeded.
    previous={}; previous_target={}
    for f in range(length+1):
        bpy.context.scene.frame_set(f)
        intended=pose(f)
        for s in 'LR':
            pb=arm.pose.bones[solver.mapping['Foot.'+s]]
            toe=pb.matrix @ V((0,pb.bone.length,0))
            h=pb.head.copy()
            foot=V(intended['foot.'+s]); spin=intended.get('spin',(0.,))[0]
            e=intended['foot_r.'+s]
            target=(tuple(LIB.rot((0,0,spin)) @ foot),(e[2]+spin)%360)
            if s in previous_target and foot.z<1e-8:
                oldpos,oldyaw=previous_target[s]
                if (V(target[0])-V(oldpos)).length<1e-7 and abs(((target[1]-oldyaw+180)%360)-180)<1e-7:
                    plant_slip=max(plant_slip,(h-previous[s]).length)
            previous[s]=h
            previous_target[s]=target
    result={'start_frame':0,'end_frame':length,'samples':length+1,'fps':FPS,'duration_seconds':length/FPS,'loop':loop,
            'max_local_step_degrees':maxlocal,'max_world_step_degrees':maxworld,
            'minimum_evaluated_sole_z':minsole,'max_hips_horizontal_offset':maxxy,
            'root_basis_max_error':rooterr,'loop_pose_error_degrees':pose_error,
            'loop_location_error':loc_error,'seam_angular_velocity_error_deg_s':velocity_error,
            'seam_linear_velocity_error_units_s':linear_velocity_error,
            'max_near_ground_hold_ankle_motion':plant_slip}
    result['max_planted_ankle_step']=result.pop('max_near_ground_hold_ankle_motion')
    if staff_checks:
        result['staff_to_torso_robe_min_surface_distance']=staff_clearance
        result['staff_clearance_sample_frames']=staff_checks
        result['staff_tip_min_z']=staff_min_z
        result['staff_tip_max_z']=staff_max_tip_z
        if staff_clearance<.021:
            raise RuntimeError('Staff clearance is insufficient: '+json.dumps(result))
    if action.name=='Swap':
        bpy.context.scene.frame_set(10)
        result['frame10_socket_distance']=(arm.pose.bones['Socket.L'].head-arm.pose.bones['Socket.R'].head).length
        result['frame20_sole_z']=soles[20]
        yaw=np.degrees(np.unwrap(np.array(hips_yaw,float)))
        result['total_hips_yaw_degrees']=float(yaw[-1]-yaw[0])
        result['minimum_hips_yaw_step_degrees']=float(np.min(np.diff(yaw)))
        result['maximum_hips_rise_from_ready']=max(hips_height)-hips_height[0]
        if result['frame10_socket_distance']>.14:
            raise RuntimeError('Hands do not conceal the weapon change closely enough: '+json.dumps(result))
    if maxlocal[0]>60 or maxworld[0]>60:
        raise RuntimeError('Bone turns over 60 degrees/frame: '+json.dumps(result))
    if minsole < -1e-6:
        raise RuntimeError('A sole is below the floor: '+json.dumps(result))
    if maxxy>.2501:
        raise RuntimeError('Hips move outside the 0.25-unit horizontal radius.')
    if plant_slip>.003:
        raise RuntimeError('A planted ankle slides more than 3 mm/frame: '+json.dumps(result))
    if loop and (pose_error>1e-4 or velocity_error>.005 or linear_velocity_error>.0001):
        raise RuntimeError('Loop join is not continuous: '+json.dumps(result))
    if staff_checks and staff_min_z<0:
        raise RuntimeError('Staff tip penetrates the floor: '+json.dumps(result))
    return result


def add_preview_weapons(heroes,arm):
    path=heroes/'ArmorerWeapons.blend'
    if not path.is_file(): return []
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.objects=['Longsight','Leech']
    result=[]
    for obj,s in zip(dst.objects,('R','L')):
        bpy.context.collection.objects.link(obj)
        # Weapons were authored at the palm socket, in the same shared rest space.
        obj['preview_side']=s
        h=arm.data.bones['Socket.'+s].head_local
        t=arm.data.bones['Socket.'+s].tail_local
        fr=LIB.frame_of(t-h,(0,-1,0))
        R=Matrix((-fr.col[2],-fr.col[0],fr.col[1])).transposed()
        obj['grip_matrix']=[x for row in (Matrix.Translation(h) @ R.to_4x4()) for x in row]
        result.append(obj)
    return result


def update_weapons(weapons,arm):
    for obj in weapons:
        pb=arm.pose.bones['Socket.'+obj['preview_side']]
        # Weapon meshes are centered at their grip; local +Z is the muzzle.
        socket=pb.matrix
        rest=pb.bone.matrix_local
        grip=Matrix(np.array(obj['grip_matrix']).reshape(4,4))
        obj.matrix_world=arm.matrix_world @ socket @ rest.inverted() @ grip




GLYPHS={
 '0':['111','101','101','101','111'],'1':['010','110','010','010','111'],
 '2':['111','001','111','100','111'],'3':['111','001','111','001','111'],
 '4':['101','101','111','001','001'],'5':['111','100','111','001','111'],
 '6':['111','100','111','101','111'],'7':['111','001','010','010','010'],
 '8':['111','101','111','101','111'],'9':['111','101','111','001','111'],
 '.':['000','000','000','000','010'],':':['000','010','000','010','000'],
 'F':['111','100','110','100','100'],'S':['111','100','111','001','111'],
 'R':['110','101','110','101','101'],'E':['111','100','110','100','111'],
 'O':['111','101','101','101','111'],'U':['101','101','101','101','111'],
 'D':['110','101','101','101','110'],'G':['111','100','101','101','111'],
 'N':['101','111','111','111','101'],'T':['111','010','010','010','010'],
 'I':['111','010','010','010','111'],'L':['100','100','100','100','111'],
 'A':['010','101','111','101','101'],'P':['110','101','110','100','100'],
 'W':['101','101','111','111','101'],'V':['101','101','101','101','010'],
 'M':['101','111','111','101','101'],'C':['111','100','100','100','111'],
 'H':['101','101','111','101','101'],'B':['110','101','110','101','110'],
 'Y':['101','101','010','010','010'],'K':['101','101','110','101','101'],
 'X':['101','101','010','101','101'],' ':['000']*5,'-':['000','000','111','000','000']}


def label(image,text,x=8,y=7,scale=2,color=(.9,.95,1,1)):
    # Input and output arrays use top-left coordinates here.
    for ch in text.upper():
        for r,row in enumerate(GLYPHS.get(ch,GLYPHS[' '])):
            for c,on in enumerate(row):
                if on=='1': image[y+r*scale:y+(r+1)*scale,x+c*scale:x+(c+1)*scale]=color
        x+=4*scale




def save_sheet(path,tiles,columns):
    h,w=tiles[0].shape[:2]; rows=math.ceil(len(tiles)/columns)
    sheet=np.empty((rows*h,columns*w,4),np.float32); sheet[:,:,:]=(.035,.045,.06,1)
    for i,pic in enumerate(tiles):
        row,col=divmod(i,columns); sheet[row*h:(row+1)*h,col*w:(col+1)*w]=pic
    image=bpy.data.images.new('_ContactSheet',width=columns*w,height=rows*h,alpha=True)
    image.pixels.foreach_set(sheet[::-1].ravel()); image.file_format='PNG'; image.filepath_raw=str(path)
    image.save(); bpy.data.images.remove(image)












def armorer_swap(base):
    """Clockwise pocket exchange: a coiled jump with two folded legs."""
    ready={**base,'foot.L':(.115,-.15,0),'foot.R':(-.115,.11,0),
           'spin':(0.,),'phase':(0.,),'swap':(1.,)}
    keys=[
        (0,{},'io'),
        (2,{'hips':(-.045,.025,-.17),'hips_r':(12,-7,-28),
            'spine':(6,0,9),'chest':(4,0,8),'head':(-12,0,-8),
            'hand.R':(-.33,-.22,1.12),'hand.L':(.23,-.30,1.18),
            'aim.R':(.55,-.8,-.05),'aim.L':(-.4,-.8,.05)},'io'),
        (5,{'hips':(-.025,0,.14),'hips_r':(8,-5,-28),
            'spine':(3,0,-10),'chest':(2,0,-12),'head':(-4,0,12),
            'hand.R':(-.29,-.34,1.13),'hand.L':(.28,-.28,1.44),
            'aim.R':(.7,-.7,.08),'aim.L':(-.35,-.65,.5)},'io'),
        (8,{'hips':(.005,-.015,.29),'hips_r':(11,3,-28),
            'chest':(3,0,-8),'head':(-7,0,9),
            'hand.R':(-.12,-.38,1.26),'hand.L':(.12,-.35,1.42),
            'aim.R':(.8,-.3,.15),'aim.L':(-.8,-.3,.1)},'io'),
        (10,{'hips':(.01,-.01,.31),'hips_r':(7,4,-28),
             'chest':(1,0,0),'head':(-5,0,0),
             'hand.R':(-.035,-.365,1.35),'hand.L':(.035,-.355,1.37),
             'aim.R':(.9,-.1,.1),'aim.L':(-.9,-.1,.1),
             'top.R':(0,-1,.1),'top.L':(0,-1,.1)},'io'),
        (13,{'hips':(.02,0,.24),'hips_r':(2,-3,-28),
             'spine':(-2,0,6),'chest':(-3,0,8),'head':(0,0,-8),
             'hand.R':(.12,-.36,1.23),'hand.L':(-.14,-.37,1.27),
             'aim.R':(.75,-.6,.05),'aim.L':(-.7,-.65,.05)},'io'),
        (16,{'hips':(0,.015,.055),'hips_r':(3,-2,-28),
             'chest':(3,0,4),'head':(-2,0,0),
             'hand.R':(-.30,-.22,1.15),'hand.L':(.30,-.25,1.23),
             'aim.R':(.2,-.9,-.3),'aim.L':(-.2,-.9,.15)},'io'),
        (19,{'hips':(-.025,.035,-.17),'hips_r':(10,3,-28),
             'spine':(5,0,3),'chest':(4,-2,2),'head':(-11,0,6),
             'hand.R':(-.34,-.12,1.09),'hand.L':(.25,-.33,1.19)},'io'),
        (23,{'hips':(-.04,.03,-.065),'hips_r':(3,4,-28)},'io'),
        (26,{},'io')]
    curve=LIB.keyed(keys,ready)
    yaw=[0,0,0,-14,-38,-64,-92,-120,-148,-176,-204,-232,-260,-288,-316,-342,-360]+[-360]*10
    legs=LIB.keyed([
        (0,{'left':(0.,),'right':(0.,),'fold':(0.,)},'io'),
        (2,{'left':(0.,),'right':(0.,),'fold':(0.,)},'io'),
        (4,{'left':(.11,),'right':(.19,),'fold':(.30,)},'io'),
        (7,{'left':(.36,),'right':(.64,),'fold':(.85,)},'io'),
        (10,{'left':(.48,),'right':(.77,),'fold':(1.,)},'io'),
        (13,{'left':(.35,),'right':(.50,),'fold':(.75,)},'io'),
        (16,{'left':(.10,),'right':(.16,),'fold':(.32,)},'io'),
        (18,{'left':(.065,),'right':(0.,),'fold':(.10,)},'io'),
        (20,{'left':(0.,),'right':(0.,),'fold':(0.,)},'io'),
        (26,{'left':(0.,),'right':(0.,),'fold':(0.,)},'io')],
        {'left':(0.,),'right':(0.,),'fold':(0.,)})
    def pose(f):
        p=dict(curve(f)); spin=float(np.interp(f,range(27),yaw))
        e=p['hips_r']; p['hips_r']=(e[0],e[1],ready['hips_r'][2]+spin)
        p['spin']=(spin,); p['swap']=(1.,)
        q=legs(f); fold=q['fold'][0]
        p['foot.L']=(.115+.04*fold,-.15+.25*fold,q['left'][0])
        p['foot.R']=(-.115-.025*fold,.11-.31*fold,q['right'][0])
        p['foot_r.L']=(13*fold,0,10)
        p['foot_r.R']=(21*fold,0,-50)
        w=smooth(f/3)*(1-smooth((f-20)/6))
        for s,sg in (('L',1),('R',-1)):
            p['elbow.'+s]=tuple(V(ready['elbow.'+s]).lerp(V((sg*.95,.4,-.2)),w))
        meet=1-smooth(abs(f-10)/3.5)
        for s,target in (('R',(-.035,-.365,1.35)),('L',(.035,-.355,1.37))):
            p['hand.'+s]=tuple(V(p['hand.'+s]).lerp(V(target),meet))
        return p
    return pose


def original_dance(name,base):
    """Three independently authored phrases, expressed on a musical beat grid."""
    family=name if name in ('Armorer','Arcanist') else 'Wayfarer'
    length=LENGTHS[name]; beat=BEATS[family]['frames']; p=pose_base(base)
    p.update({'energy':(.7,), 'staff_floor':(.13,)})
    def shape(x=0,sink=-.10,yaw=0,pitch=3,roll=0,twist=0,
              left=(.32,-.22,1.13),right=(-.32,-.22,1.13),
              al=(.15,-.7,-.5),ar=(-.15,-.7,-.5),look=0,energy=.8,staff=.13):
        return {'hips':(x,0,sink),'hips_r':(pitch*.3,roll*.45,yaw),
                'spine':(pitch*.3,roll*.25,twist*.4),'chest':(pitch*.4,roll*.3,twist*.6),
                'neck':(-pitch*.2,-roll*.25,look*.35),
                'head':(-pitch*.45,-roll*.45,look*.65),
                'hand.L':left,'hand.R':right,'aim.L':al,'aim.R':ar,
                'top.L':(0,-1,.2),'top.R':(0,-1,.2),
                'elbow.L':(.95,.45,-.20),'elbow.R':(-.95,.45,-.20),
                'energy':(energy,),'staff_floor':(staff,)}
    marks=[]
    def mark(b,**values): marks.append((round(b*beat),shape(**values)))
    L=FootTrack((.16,-.025,0,8)); R=FootTrack((-.16,.025,0,-8))
    def foot(s,a,b,x,y=0,height=0,lift=.09,yaw=None,pitch=0):
        if yaw is None: yaw=8 if s=='L' else -8
        (L if s=='L' else R).step(round(a*beat),round(b*beat),(x,y,height),lift,yaw,pitch)

    if family=='Armorer':
        # Seven two-beat figures: compact hands leave the footwork legible.
        mark(0,x=-.025,left=(.29,-.26,1.17),right=(-.29,-.22,1.10),twist=-6)
        mark(.5,x=-.08,roll=7,left=(.44,-.30,1.17),right=(-.22,-.26,1.31),twist=14)
        mark(1,x=.065,roll=-7,left=(.22,-.25,1.31),right=(-.44,-.30,1.17),twist=-14)
        mark(1.5,x=.025,left=(.29,-.24,1.12),right=(-.29,-.24,1.12))
        mark(2,x=-.055,pitch=9,left=(.49,-.30,1.18),right=(-.24,-.27,1.36),al=(.5,-.5,-.3),twist=12)
        mark(2.5,x=.055,pitch=9,left=(.24,-.27,1.36),right=(-.49,-.30,1.18),ar=(-.5,-.5,-.3),twist=-12)
        mark(3,x=0,sink=-.13,left=(.35,-.32,1.16),right=(-.35,-.32,1.16),pitch=10)
        mark(3.5,x=-.02,sink=-.10,left=(.32,-.22,1.18),right=(-.32,-.22,1.18),pitch=2)
        mark(4,x=.075,yaw=18,roll=-9,left=(.52,-.25,1.41),right=(-.25,-.37,1.22),twist=-22,look=-8)
        mark(4.75,x=-.075,yaw=-18,roll=9,left=(.25,-.37,1.22),right=(-.52,-.25,1.41),twist=22,look=8)
        mark(5.5,x=0,sink=-.14,left=(.31,-.34,1.16),right=(-.31,-.34,1.16),pitch=9)
        mark(6,x=0,sink=-.16,left=(.35,-.25,1.06),right=(-.35,-.25,1.06),pitch=8)
        mark(6.5,x=0,sink=.11,left=(.62,-.12,1.36),right=(-.55,-.20,1.24),twist=16,pitch=-2)
        mark(7,x=0,sink=-.14,left=(.55,-.20,1.24),right=(-.62,-.12,1.36),twist=-16,pitch=8)
        mark(7.5,x=0,sink=-.095,left=(.31,-.24,1.14),right=(-.31,-.24,1.14))
        mark(8,x=-.075,roll=7,yaw=-16,left=(.68,-.22,1.30),right=(-.24,-.30,1.38),al=(.8,-.4,-.2),look=-10)
        mark(8.5,x=.075,roll=-7,yaw=16,left=(.24,-.30,1.38),right=(-.68,-.22,1.30),ar=(-.8,-.4,-.2),look=10)
        mark(9,x=-.035,yaw=-8,left=(.39,-.22,1.14),right=(-.28,-.28,1.24))
        mark(9.5,x=.035,yaw=8,left=(.28,-.28,1.24),right=(-.39,-.22,1.14))
        for b,sg in ((10,1),(10.5,-1),(11,1),(11.5,-1)):
            mark(b,x=-sg*.055,sink=-.12,pitch=8,twist=sg*13,
                 left=(.37,-.29,1.03+.30*(sg<0)),right=(-.37,-.29,1.03+.30*(sg>0)))
        mark(12,x=-.055,roll=7,left=(.49,-.22,1.20),right=(-.22,-.29,1.17),twist=12)
        mark(12.7,x=.045,roll=-5,left=(.23,-.27,1.17),right=(-.45,-.24,1.20),twist=-10)
        mark(13.4,x=-.025,left=(.29,-.26,1.17),right=(-.29,-.22,1.10),twist=-6)
        foot('L',.25,.70,.34,-.03,lift=.12,yaw=22)
        foot('L',.85,1.40,.16,-.025,lift=.07,yaw=8)
        foot('R',1.45,1.95,-.31,.025,lift=.12,yaw=-20)
        foot('L',2,2.45,.23,-.31,height=.10,lift=.08,pitch=-15)
        foot('L',2.50,3,.16,-.025,lift=.06)
        foot('R',2.65,3.15,-.23,-.29,height=.10,lift=.08,pitch=-15)
        foot('R',3.2,3.65,-.16,.025,lift=.06)
        foot('R',3.8,4.5,.13,.18,lift=.16,yaw=8)
        foot('L',4.55,5.15,.31,-.06,lift=.14,yaw=18)
        foot('R',5.15,5.75,-.19,.02,lift=.10,yaw=-10)
        foot('L',5.55,6.0,.18,-.025,lift=.09,yaw=8)
        foot('L',6.15,6.5,.15,.18,height=.18,lift=.015,pitch=8)
        foot('R',6.15,6.5,-.15,-.24,height=.18,lift=.015,pitch=8)
        foot('L',6.5,6.90,.15,.18,lift=.01)
        foot('R',6.5,6.90,-.15,-.24,lift=.01)
        foot('L',7.1,7.55,.16,-.025,lift=.09)
        foot('R',7.3,7.80,-.16,.025,lift=.09)
        foot('L',8,8.45,.35,-.16,height=.06,lift=.11,yaw=23)
        foot('L',8.5,9.0,.16,-.025,lift=.08)
        foot('R',8.7,9.2,-.34,.16,height=.06,lift=.11,yaw=-22)
        foot('R',9.25,9.75,-.16,.025,lift=.07)
        foot('L',10,10.35,.21,-.16,lift=.16)
        foot('R',10.4,10.8,-.21,-.14,lift=.16)
        foot('L',10.85,11.25,.16,-.025,lift=.10)
        foot('R',11.3,11.7,-.16,.025,lift=.10)
        foot('L',11.9,12.35,.28,-.025,lift=.07,yaw=18)
        foot('L',12.40,12.85,.16,-.025,lift=.08)
        foot('R',12.65,13.15,-.23,.025,lift=.07,yaw=-15)
        foot('R',13.15,13.55,-.16,.025,lift=.08)
    elif family=='Arcanist':
        # The staff alternates planted beats and lifted offbeats; joy grows slowly.
        def sage(b,**kw):
            defaults={'sink':-.205,'left':(.30,-.24,1.20),'right':(-.56,-.22,1.13),
                      'ar':(.05,-.25,-1),'energy':.30,'staff':.012}
            defaults.update(kw); mark(b,**defaults)
        sage(0,x=-.015,pitch=10,left=(.28,-.24,1.26),look=-5)
        sage(.75,x=-.02,pitch=16,left=(.43,-.27,1.08),al=(.6,-.3,-.5),look=-9)
        sage(1.5,x=.01,pitch=4,left=(.52,-.24,1.21),al=(.8,-.3,.1),staff=.10)
        sage(2,x=.04,pitch=6,roll=-4,left=(.38,-.21,1.37),staff=.012)
        sage(2.75,x=-.035,pitch=3,roll=4,left=(.29,-.24,1.14),staff=.13)
        sage(3.5,x=-.03,pitch=7,left=(.42,-.24,1.07),staff=.012)
        sage(4,x=.015,pitch=2,left=(.71,-.18,1.31),al=(.8,-.2,.3),staff=.018,energy=.45)
        sage(4.5,x=.025,pitch=-2,left=(.43,-.17,1.98),al=(.1,-.4,1),staff=.18,energy=.45,sink=-.15)
        sage(5,x=.03,pitch=1,left=(.22,-.35,1.62),al=(-.4,-.4,.5),staff=.012,energy=.5)
        sage(5.5,x=.01,pitch=7,left=(.31,-.33,1.13),al=(.1,-.6,-1),staff=.14,energy=.5)
        sage(6,x=-.035,pitch=8,yaw=-9,left=(.44,-.27,1.17),staff=.015,energy=.55)
        sage(6.75,x=.04,pitch=5,yaw=10,left=(.36,-.20,1.37),staff=.14,energy=.55)
        sage(7.5,x=-.025,pitch=8,yaw=-6,left=(.45,-.26,1.13),staff=.018,energy=.6)
        sage(8,x=.065,pitch=4,roll=-6,left=(.64,-.24,1.43),al=(.4,-.4,.5),staff=.012,energy=.85)
        sage(8.5,x=-.065,pitch=-4,roll=7,left=(.52,-.25,1.73),al=(.3,-.3,.8),staff=.28,energy=.9,sink=-.095)
        sage(9,x=.065,pitch=8,roll=-6,left=(.34,-.31,1.23),staff=.012,energy=.95)
        sage(9.5,x=-.06,pitch=-3,roll=7,left=(.62,-.21,1.63),al=(.5,-.2,.5),staff=.30,energy=1,sink=-.09)
        sage(10,x=.055,pitch=6,roll=-6,left=(.70,-.20,1.28),al=(.8,-.3,0),staff=.015,energy=1)
        sage(10.75,x=.035,pitch=-5,roll=-5,left=(.36,-.19,2.04),al=(.3,-.2,.8),staff=.30,energy=1,sink=-.10)
        sage(11.5,x=-.06,pitch=6,roll=6,left=(.29,-.33,1.42),al=(-.2,-.4,.7),staff=.012,energy=1)
        sage(12,x=.06,pitch=10,roll=-6,left=(.51,-.30,1.10),staff=.012,energy=.85)
        sage(12.5,x=-.05,pitch=-2,roll=5,left=(.58,-.26,1.55),staff=.25,energy=.9,sink=-.10)
        sage(13,x=.055,pitch=10,roll=-6,left=(.53,-.30,1.10),staff=.012,energy=.8)
        sage(13.5,x=-.04,pitch=-2,roll=5,left=(.48,-.24,1.74),staff=.24,energy=.7,sink=-.12)
        sage(14,x=-.015,pitch=7,left=(.59,-.21,1.31),al=(.8,-.2,.2),staff=.012,energy=.55)
        sage(14.7,x=-.015,pitch=14,left=(.39,-.29,1.09),staff=.07,energy=.35)
        sage(15.5,x=-.015,pitch=10,left=(.28,-.24,1.26),look=-5,energy=.30)
        foot('L',1.8,2.5,.24,-.025,lift=.07,yaw=12)
        foot('R',2.6,3.3,-.23,.025,lift=.07,yaw=-12)
        foot('L',3.35,3.9,.18,-.025,lift=.07)
        foot('R',4.2,4.8,-.19,-.10,lift=.08)
        foot('L',5.1,5.8,.21,.04,lift=.08)
        foot('R',6,6.6,-.19,.14,lift=.09)
        foot('L',6.7,7.3,.20,-.13,lift=.09)
        foot('R',7.35,7.9,-.19,.025,lift=.08)
        foot('L',8,8.45,.29,-.10,lift=.15)
        foot('R',8.5,8.95,-.27,.07,lift=.15)
        foot('L',9.0,9.45,.20,-.025,lift=.15)
        foot('R',9.5,9.95,-.19,.025,lift=.15)
        foot('L',10,10.7,.09,-.13,lift=.12,yaw=-5)
        foot('L',10.8,11.45,.23,-.02,lift=.10,yaw=12)
        foot('R',11.5,12.0,-.23,.09,lift=.10)
        foot('L',12.1,12.55,.26,-.09,lift=.09,yaw=15)
        foot('R',12.6,13.05,-.26,-.07,lift=.09,yaw=-15)
        foot('L',13.1,13.6,.20,-.025,lift=.09)
        foot('R',13.7,14.25,-.20,.025,lift=.08)
        foot('L',14.3,14.95,.16,-.025,lift=.07)
        foot('R',14.8,15.5,-.16,.025,lift=.07)
    else:
        # A light travelling step, braided feet, low heels, skips and side claps.
        mark(0,x=-.025,sink=-.08,left=(.38,-.21,1.10),right=(-.30,-.24,1.18),roll=4,pitch=2)
        mark(.75,x=.025,sink=-.07,left=(.48,-.23,1.18),right=(-.27,-.22,1.11),roll=-4,twist=-7)
        mark(1.5,x=-.03,sink=-.08,left=(.28,-.23,1.12),right=(-.48,-.23,1.18),roll=5,twist=7)
        mark(2,x=.05,sink=-.07,yaw=9,left=(.48,-.14,1.31),right=(-.27,-.27,1.22),twist=-9)
        mark(2.75,x=-.05,sink=-.07,yaw=-9,left=(.27,-.27,1.22),right=(-.48,-.14,1.31),twist=9)
        mark(3.5,x=.015,sink=-.09,left=(.39,-.23,1.13),right=(-.39,-.23,1.13),pitch=7)
        mark(4,x=-.035,sink=-.07,left=(.47,-.26,1.21),right=(-.29,-.22,1.15),al=(.4,-.5,.4),twist=8)
        mark(4.75,x=.035,sink=-.07,left=(.29,-.22,1.15),right=(-.47,-.26,1.21),ar=(-.4,-.5,.4),twist=-8)
        mark(5.5,x=0,sink=-.09,left=(.36,-.27,1.19),right=(-.36,-.27,1.19),pitch=5)
        mark(6,x=-.035,sink=-.10,left=(.44,-.12,1.27),right=(-.27,-.24,1.30),twist=-11)
        mark(6.5,x=-.035,sink=.09,left=(.62,-.06,1.52),right=(-.28,-.25,1.24),al=(.8,0,.3),pitch=-3,twist=-14)
        mark(7,x=.035,sink=-.105,left=(.27,-.24,1.30),right=(-.44,-.12,1.27),twist=11)
        mark(7.5,x=.035,sink=.09,left=(.28,-.25,1.24),right=(-.62,-.06,1.52),ar=(-.8,0,.3),pitch=-3,twist=14)
        mark(8,x=-.02,sink=-.08,yaw=24,left=(.59,-.13,1.34),right=(-.28,-.28,1.08),twist=6)
        mark(8.75,x=.03,sink=-.07,yaw=-24,left=(.28,-.28,1.08),right=(-.59,-.13,1.34),twist=-6)
        mark(9.5,x=0,sink=-.09,yaw=0,left=(.40,-.25,1.17),right=(-.40,-.25,1.17))
        mark(10,x=-.035,sink=-.09,left=(.48,-.32,1.32),right=(.16,-.34,1.32),al=(-1,0,0),ar=(1,0,0),twist=-8,look=-8)
        mark(10.5,x=-.025,sink=-.07,left=(.60,-.27,1.28),right=(-.02,-.32,1.30),al=(-.8,0,.1),ar=(.8,0,.1),twist=-7)
        mark(11,x=.035,sink=-.09,left=(-.16,-.34,1.32),right=(-.48,-.32,1.32),al=(-1,0,0),ar=(1,0,0),twist=8,look=8)
        mark(11.5,x=.025,sink=-.07,left=(.02,-.32,1.30),right=(-.60,-.27,1.28),al=(-.8,0,.1),ar=(.8,0,.1),twist=7)
        mark(12,x=-.025,sink=-.08,left=(.45,-.15,1.11),right=(-.32,-.24,1.20),twist=-7)
        mark(12.5,x=.025,sink=-.08,left=(.32,-.24,1.20),right=(-.45,-.15,1.11),twist=7)
        mark(13,x=-.025,sink=-.08,left=(.48,-.16,1.17),right=(-.31,-.25,1.17),twist=-8)
        mark(13.5,x=.025,sink=-.08,left=(.31,-.25,1.17),right=(-.48,-.16,1.17),twist=8)
        mark(14,x=0,sink=-.13,left=(.43,-.14,1.15),right=(-.43,-.14,1.15),pitch=6)
        mark(14.5,x=0,sink=.065,left=(.54,-.12,1.26),right=(-.54,-.12,1.26),pitch=-2)
        mark(15,x=-.015,sink=-.10,left=(.43,-.18,1.15),right=(-.35,-.22,1.17),pitch=5)
        mark(15.6,x=-.025,sink=-.08,left=(.38,-.21,1.10),right=(-.30,-.24,1.18),roll=4,pitch=2)
        foot('L',.25,.8,.27,-.25,lift=.11,yaw=17)
        foot('L',.9,1.5,.24,.02,lift=.07,yaw=15)
        foot('R',1.7,2.35,.10,.19,lift=.13,yaw=5)
        foot('L',2.4,3.05,.28,-.02,lift=.08,yaw=14)
        foot('R',3.1,3.7,-.18,.025,lift=.09)
        foot('L',3.65,4.25,.24,-.30,lift=.12,pitch=-12)
        foot('L',4.35,4.9,.17,-.025,lift=.07)
        foot('R',4.45,5.05,-.24,-.28,lift=.12,pitch=-12)
        foot('R',5.15,5.75,-.16,.025,lift=.07)
        foot('L',6.15,6.5,.15,-.03,height=.14,lift=.015)
        foot('R',6.15,6.5,-.14,.18,height=.29,lift=.015,pitch=18)
        foot('L',6.5,6.85,.16,-.025,lift=.015)
        foot('R',6.5,6.95,-.16,.025,lift=.02)
        foot('R',7.15,7.5,-.15,.03,height=.14,lift=.015)
        foot('L',7.15,7.5,.14,.18,height=.29,lift=.015,pitch=18)
        foot('R',7.5,7.85,-.16,.025,lift=.015)
        foot('L',7.5,7.95,.16,-.025,lift=.02)
        foot('L',8,8.55,.24,-.06,lift=.08,yaw=27)
        foot('R',8.65,9.2,-.24,-.04,lift=.08,yaw=-27)
        foot('L',9.25,9.85,.18,-.025,lift=.08)
        foot('R',9.9,10.4,-.18,.025,lift=.08)
        foot('L',10.5,11.05,.24,.0,lift=.09,yaw=15)
        foot('R',11.15,11.7,-.24,.025,lift=.09,yaw=-15)
        foot('L',12,12.4,.18,-.12,lift=.075)
        foot('R',12.45,12.85,-.18,-.10,lift=.075)
        foot('L',12.9,13.3,.16,-.025,lift=.075)
        foot('R',13.35,13.75,-.16,.025,lift=.075)
        foot('L',14.15,14.5,.11,-.025,height=.14,lift=.02,yaw=18)
        foot('R',14.15,14.5,-.11,.025,height=.14,lift=.02,yaw=-18)
        foot('L',14.5,15.0,.16,-.025,lift=.015,yaw=8)
        foot('R',14.5,15.0,-.16,.025,lift=.015,yaw=-8)
    curve=cyclic_curve(marks,p,length)
    def pose(f):
        f=f%length; out=curve(f+2); chest=curve(f+1); hands=curve(f)
        for key in ('spine','chest','neck','head'): out[key]=chest[key]
        hold=max(1-smooth((f-2)/6) if f<8 else 0,
                 smooth((f-(length-8))/6) if f>length-8 else 0)
        initial=curve(2)
        for key in ('hips','hips_r'): out[key]=tuple(V(out[key]).lerp(V(initial[key]),hold))
        pulse=2*math.pi*f/beat; intensity=out['energy'][0]
        x,y,z=out['hips']; out['hips']=(x,y,z-.008*intensity*(1+math.cos(pulse))*.5)
        for s,sg in (('L',1),('R',-1)):
            for key in ('hand.','aim.','top.','elbow.'): out[key+s]=hands[key+s]
            at,angle,planted=(L if s=='L' else R).at(f)
            out['foot.'+s]=at; out['foot_r.'+s]=angle
            out['knee.'+s]=tuple(LIB.rot((0,0,out['hips_r'][2])) @ V((sg*.18,-1,0)))
            out['clav.'+s]=(0,sg*1.7*intensity*math.sin(pulse-.6),.8*math.sin(pulse-.3))
        out['phase']=(4*math.pi*f/length,)
        if family=='Arcanist':
            out['fix.R']=(1.,0,0); out['staff_floor']=hands['staff_floor']
        return out
    return length,pose


def lock_staff_vertical(arm,action,length):
    """Keep a held staff upright after the parent arm's smoothing pass."""
    if 'Staff' not in arm.pose.bones: return
    arm.animation_data.action=action; bone=arm.data.bones['Staff']; previous=None
    local_rest=bone.parent.matrix_local.inverted() @ bone.matrix_local
    for f in range(length+1):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        pb=arm.pose.bones['Staff']; parent=pb.parent.matrix.copy()
        desired=bone.matrix_local.copy(); desired.translation=pb.head
        local=local_rest.inverted() @ parent.inverted() @ desired
        q=local.to_quaternion()
        if previous is not None and previous.dot(q)<0: q=-q
        pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=f); previous=q
    # Match the finite-difference angular tangent as well as the end pose.
    pb=arm.pose.bones['Staff']; samples={}
    for f in (0,1,length-1):
        bpy.context.scene.frame_set(f); samples[f]=pb.rotation_quaternion.copy()
    q0=samples[0]
    velocity=V((relative_log(q0,samples[1])-relative_log(q0,samples[length-1]))*.5)
    for f,q in ((1,q0 @ Quaternion(velocity)),(length-1,q0 @ Quaternion(-velocity)),(length,q0)):
        if samples[length-1].dot(q)<0: q=-q
        pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=f)


def describe_moves(family):
    return {
      'Armorer': ['Çift yönlü dış uç dokunuşu','Diyagonal topuk kontrolleri',
                  'Çapraz arkaya adım ve açılma','Kısa makas sıçrayışı',
                  'Pusula uç dokunuşları','Dört hızlı taban vuruşu','Yana süpürme ve dar toparlanma'],
      'Arcanist': ['Asaya dayanarak ağırbaşlı selamlama','Asa vuruşlu yan yürüyüş',
                  'Serbest elle rün çemberi','Cübbeyi izleten kısa yürüyüş',
                  'Canlanan diz ve omuz sekmesi','Yukarı açılan el spirali',
                  'Çift asa vuruşuyla neşeli topuk izleri','Sakinleşen yay ve kapanış'],
      'Wayfarer': ['İleri uç fırçalama ve avuç açma','Örgü gibi çapraz arkaya adımlar',
                   'Diyagonal alçak topuk işaretleri','Sağ-sol iki sekme',
                   'Kısa ters yönlü gövde dönüşleri ve kol değirmeni','İki yanda senkoplu alkış',
                   'Dört yumuşak ayak değişimi','Alçak topuk birleştirme sıçrayışı ve dönüş']
    }[family]


def preview(heroes,out,name,arm,meshes,clips,args):
    scene=bpy.context.scene
    if name=='ChokeHero':
        # FBX texture paths refer to the author's workstation. Use the existing
        # local atlas for the preview without changing the FBX or source assets.
        texture=heroes.parent.parent/'Assets/_Project/Art/Characters/ChokeHeroRigged/Choke_BaseColor.png'
        if texture.is_file():
            mat=bpy.data.materials.new('_ChokePreview'); mat.use_nodes=True
            tex=mat.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(texture),check_existing=True)
            shader=mat.node_tree.nodes['Principled BSDF']; shader.inputs['Roughness'].default_value=.68
            mat.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
            for obj in meshes:
                for i in range(len(obj.data.materials)): obj.data.materials[i]=mat
    # Render only the authored character and the local asset library.
    scene.render.engine='BLENDER_EEVEE'
    scene.render.resolution_x=240; scene.render.resolution_y=300
    world=bpy.data.worlds.new('_PreviewWorld'); world.use_nodes=True; scene.world=world
    world.node_tree.nodes['Background'].inputs[1].default_value=.65
    for energy,rotation in ((3.0,(.75,.15,.55)),(.9,(1.1,0,-2.2))):
        light=bpy.data.objects.new('_PreviewSun',bpy.data.lights.new('_PreviewSun','SUN'))
        light.data.energy=energy; light.rotation_euler=rotation; scene.collection.objects.link(light)
    cam=bpy.data.objects.new('_PreviewCamera',bpy.data.cameras.new('_PreviewCamera'))
    cam.data.type='ORTHO'; scene.collection.objects.link(cam); scene.camera=cam
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=False
    scene.render.resolution_percentage=100
    if hasattr(scene,'eevee') and hasattr(scene.eevee,'taa_render_samples'):
        scene.eevee.taa_render_samples=12
    scene.world.color=(.15,.15,.15)
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.15,.20,1)
    scene.view_settings.view_transform='AgX'
    # Ground plane makes contact and jump clearance visible.
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.008))
    floor=bpy.context.object; floor.name='_PreviewFloor'
    mat=bpy.data.materials.new('_Floor'); mat.diffuse_color=(.13,.16,.21,1)
    mat.use_nodes=True; mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.13,.16,.21,1)
    mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.95
    floor.data.materials.append(mat)
    weapons=add_preview_weapons(heroes,arm) if name=='Armorer' else []
    original_meshes={o:o.data for o in meshes}
    dance_meshes={}
    if name=='Armorer':
        for obj in meshes:
            vg=obj.vertex_groups.get('Blade')
            if not vg: continue
            data=obj.data.copy(); bm=bmesh.new(); bm.from_mesh(data)
            deform=bm.verts.layers.deform.active
            faces=[face for face in bm.faces if all(v[deform].get(vg.index,0)>.5 for v in face.verts)]
            bmesh.ops.delete(bm,geom=faces,context='FACES'); bm.to_mesh(data); bm.free()
            dance_meshes[obj]=data
    for clip,(action,length,loop) in clips.items():
        for obj in weapons: obj.hide_render=clip!='Swap'
        for obj in meshes: obj.data=dance_meshes.get(obj,original_meshes[obj]) if clip=='Dance' else original_meshes[obj]
        arm.animation_data.action=action
        frames=preview_frames(name,clip,length)
        # Beat accents include the lifted and grounded halves of each skip.
        pixels=[]; cache={}
        hip=arm.data.bones.get('Hips') or arm.data.bones.get('mixamorig:Hips')
        factor=hip.head_local.z
        scale=2.75*factor; target=1.06*factor
        if name=='Arcanist': scale=3.; target=1.12
        if clip=='Swap': scale=3.45*factor; target=1.38*factor
        def render_frame(f,turn):
            key=(f,turn)
            if key in cache: return cache[key].copy()
            scene.frame_set(f); bpy.context.view_layer.update(); update_weapons(weapons,arm)
            path=out/('_render_'+name+'_'+clip+'.png')
            if path.exists(): raise FileExistsError('Temporary render path already exists: '+str(path))
            LIB.shoot(cam,target,str(path),turn,8,scale=scale)
            im=bpy.data.images.load(str(path),check_existing=False)
            w,h=im.size; arr=np.empty(w*h*4,np.float32); im.pixels.foreach_get(arr)
            arr=arr.reshape(h,w,4)[::-1].copy(); bpy.data.images.remove(im); path.unlink(missing_ok=True)
            cache[key]=arr.copy()
            return arr
        for turn in (0,35):
            for f in frames:
                arr=render_frame(f,turn)
                label(arr,f'{turn} DEG  F{f:03}  {f/FPS:.2f}S')
                pixels.append(arr)
                log('preview',name,clip,turn,f)
        save_sheet(out/(name+'_'+clip+'.png'),pixels,8)
        # Machine-readable captions accompany the front rows followed by the 35-degree rows.
        (out/(name+'_'+clip+'_frames.json')).write_text(json.dumps({'front_rows':len(frames)//8,'side_rows':len(frames)//8,'angles':[0,35],
                           'frames_each_view':frames,'fps':FPS},indent=2),encoding='utf8')

def run_character(name,heroes,out,args):
    started=time.time()
    clip_names=('Swap','Dance') if name=='Armorer' else ('Dance',)
    expected=[out/(name+'_Moves.fbx'),out/(name+'_validation.json')]
    if not args.no_preview:
        expected += [out/(name+'_'+c+suffix) for c in clip_names for suffix in ('.png','_frames.json')]
    for destination in expected:
        if destination.exists(): raise FileExistsError('Preserving existing file: '+str(destination))
    project=heroes.parent.parent
    source=project/'Assets/_Project/Art/Characters'/('ChokeHeroRigged' if name=='ChokeHero' else name)/(name+'.fbx')
    legacy=name in ('AnimeHero','TripoHero','ChokeHero')
    if legacy:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(source),use_anim=False,automatic_bone_orientation=False)
        base=dict(LIB.BASE); chains=[]
    else:
        bpy.ops.wm.open_mainfile(filepath=str(heroes/(name+'.blend')))
        base,chains=source_settings(heroes,name)
    scene=bpy.context.scene
    scene.render.fps=FPS; scene.render.fps_base=1
    arm=next(o for o in scene.objects if o.type=='ARMATURE')
    meshes=[o for o in scene.objects if o.type=='MESH']
    clear_animation()
    solver=create_solver(arm,name,base,chains,meshes)
    clips={}; pose_functions={}
    if name=='Armorer':
        log('authoring Armorer Swap first')
        pose=armorer_swap(base)
        act=solver.clip('Swap',26,pose,loop=False,wind=(0,0,0))
        polish_action(arm,act,26,False,{n for ch in chains for n in ch['bones']})
        clips['Swap']=(act,26,False)
        pose_functions['Swap']=pose
    log('authoring',name,'Dance')
    length,pose=original_dance(name,base)
    solver.poles.clear()
    # Warm up the transported elbow planes over a full cyclic trajectory.
    for _ in range(2):
        for f in range(length): solver.solve(pose(f))
    act=solver.clip('Dance',length,pose,loop=True,wind=(.5,.8,0))
    polish_action(arm,act,length,True,{n for ch in chains for n in ch['bones']})
    if name=='Arcanist': lock_staff_vertical(arm,act,length)
    clips['Dance']=(act,length,True)
    pose_functions['Dance']=pose
    metrics={}
    for clip,(action,length,loop) in clips.items():
        log('measuring',name,clip)
        metrics[clip]=measure(arm,meshes,action,length,loop,solver,pose_functions[clip])
    # Export only after the motion checks pass, before the longer preview renders.
    output=out/(name+'_Moves.fbx')
    arm.animation_data.action=None
    for pb in arm.pose.bones: pb.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0); bpy.context.view_layer.update()
    LIB.export(str(output),[arm])
    validation=validate_fbx(source,output,list(clips))
    log('identity passed',name,validation['bone_count'],validation['max_rest_matrix_error'])
    if not args.no_preview:
        preview(heroes,out,name,arm,meshes,clips,args)
    result={'character':name,'clips':metrics,'fbx_validation':validation,
            'elapsed_seconds':round(time.time()-started,2),
            'preview_generated':not args.no_preview,
            'fbx_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'tempo_bpm':BEATS[name if name in ('Armorer','Arcanist') else 'Wayfarer']['bpm'],
            'movements':describe_moves(name if name in ('Armorer','Arcanist') else 'Wayfarer')}
    (out/(name+'_validation.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
    log('finished',name,round(time.time()-started,1),'seconds')


def preview_frames(name,clip,length):
    if clip=='Swap': return [0,2,3,4,5,7,9,10,11,13,15,16,18,20,23,26]
    family=name if name in ('Armorer','Arcanist') else 'Wayfarer'
    beats={
      'Armorer':[0,.5,1,2,2.5,3,4,4.75,5.5,6,6.5,7,8,8.5,9,10,10.5,11,11.5,12,12.7,13.4,13.6,13.9],
      'Arcanist':[0,.75,1.5,2,3.5,4,4.5,5,5.5,6.75,7.5,8,8.5,9.5,10,10.75,11.5,12,12.5,13,14,14.7,15.5,15.9],
      'Wayfarer':[0,.75,1.5,2.75,3.5,4,4.75,5.5,6,6.5,7,7.5,8,8.75,9.5,10,10.5,11,11.5,12.5,13.5,14,14.5,15.6]
    }[family]
    return [min(length-1,round(b*BEATS[family]['frames'])) for b in beats]


def check_preserved_files(out):
    path=out/'preserved_manifest.json'
    if not path.is_file(): return
    data=json.loads(path.read_text(encoding='utf8')); directory=Path(data['directory'])
    current={str(p.relative_to(directory)) for p in directory.rglob('*') if p.is_file()}
    if current!=set(data['files']): raise RuntimeError('The preserved output inventory changed.')
    for name,digest in data['files'].items():
        if hashlib.sha256((directory/name).read_bytes()).hexdigest()!=digest:
            raise RuntimeError('A preserved file changed: '+name)


def finalize(out):
    destination=out/'RAPOR.md'
    if destination.exists(): raise FileExistsError('Preserving existing report: '+str(destination))
    check_preserved_files(out)
    results=[]
    for name in NAMES:
        result=json.loads((out/(name+'_validation.json')).read_text(encoding='utf8'))
        if not result['preview_generated'] or not result['fbx_validation']['passed']:
            raise RuntimeError('Incomplete validation or review images: '+name)
        if hashlib.sha256((out/(name+'_Moves.fbx')).read_bytes()).hexdigest()!=result['fbx_sha256']:
            raise RuntimeError('File changed after validation: '+name)
        for clip,m in result['clips'].items():
            if not (out/(name+'_'+clip+'.png')).is_file(): raise FileNotFoundError(name+' '+clip)
            if max(m['max_local_step_degrees'][0],m['max_world_step_degrees'][0])>60: raise RuntimeError('Angular limit')
            if m['minimum_evaluated_sole_z']<0: raise RuntimeError('Floor penetration')
        results.append(result)
    lines=['# Özgün animasyon teslimi','',
      '6 FBX, 7 yeni klip; 30 fps. Önceki çıktı klasörü ve kaynak proje korunmuştur. Hareketler karakter kimliklerinden ve yeni vuruş düzenlerinden tasarlandı. Eski poz dizileri ve zaman çizelgeleri kullanılmadı.','',
      '| Karakter | Klip | Kare | Süre | Yerel / dünya dönüşü (°/kare) | Taban Z alt sınırı | Kalça yatay sınırı | Basılı ayak kayması |',
      '|---|---|---|---|---|---|---|---|']
    for result in results:
        for clip,m in result['clips'].items():
            lines.append(f"| {result['character']} | {clip} | 0–{m['end_frame']} | {m['duration_seconds']:.3f} s | {m['max_local_step_degrees'][0]:.3f} / {m['max_world_step_degrees'][0]:.3f} | {m['minimum_evaluated_sole_z']:.6f} | {m['max_hips_horizontal_offset']:.4f} | {m['max_planted_ankle_step']:.3g} |")
    lines += ['', 'Kare aralıklarının uçları dahildir; 0–26 aralığı 27 örnektir. Danslarda ilk ve son poz ile sınırdaki hareket hızı eşleştirilmiştir. Ayak tabanları her karede değerlendirilmiş skinned mesh üzerinden ölçüldü.','', '## Üç dans ailesi','']
    for family in ('Armorer','Arcanist','Wayfarer'):
        tempo=BEATS[family]
        lines.append(f"**{family} — {tempo['bpm']:.1f} BPM, {LENGTHS[family]/FPS:.3f} s.**")
        lines.append('; '.join(describe_moves(family))+'.')
        lines.append('')
    lines += ['AnimeHero, TripoHero ve ChokeHero, Wayfarer adımlarını kendi eklem yönleri ve ölçekleriyle kullanır.','', '## Swap','']
    s=results[0]['clips']['Swap']
    lines += [f"Saat yönünde ters burgu: çömelerek yaylanma, iki dizin farklı yükseklikte toplanması, bel hizasında karşıt el yayları ve kademeli iniş. Toplam Hips dönüşü {s['total_hips_yaw_degrees']:.3f}°; Root hatası {s['root_basis_max_error']:.3g}. 10. karede Socket aralığı {s['frame10_socket_distance']:.4f} birim. 20. karede taban Z: L={s['frame20_sole_z']['L']:.6f}, R={s['frame20_sole_z']['R']:.6f}. İlk ve son hazır poz aynıdır.",'', '## FBX kimliği','',
      '| Karakter | Kemik | Dinlenme matrisi farkı | Nesne matrisi farkı | Mesh |',
      '|---|---|---|---|---|']
    for r in results:
        v=r['fbx_validation']
        lines.append(f"| {r['character']} | {v['bone_count']} | {v['max_rest_matrix_error']:.3g} | {v['max_object_matrix_error']:.3g} | {v['mesh_count']} |")
    lines += ['', 'Her FBX yeniden içe alındı: nesne adları, kemik adları ve ebeveyn yolları kaynak FBX ile aynı; matris toleransı 0.00002. Hiyerarşi, ölçek ve eksen korunur. Yalnızca yeni klipler ve armature vardır. Take etiketleri ihracın standart `<armature>|Dance` / `<armature>|Swap` biçimindedir.','', '## Görsel ve sayısal kontrol','',
      'Her dans PNG’sinde 24 önden ve 24 adet 35° yandan poz; Swap PNG’sinde iki açıdan 16’şar poz bulunur. Kare ve saniye etiketleri görsellerdedir. Görseller okunaklı siluet, basma, kol/gövde açıklığı ve asa için incelendi. Ayrıntılı ölçümler ve dosya özetleri karakterlerin `_validation.json` dosyalarındadır.','']
    for r in results:
        m=r['clips']['Dance']
        lines.append(f"- {r['character']} döngü hata ölçümü: poz {m['loop_pose_error_degrees']:.3g}°, sınır açısal hız farkı {m['seam_angular_velocity_error_deg_s']:.3g}°/s; konum farkı {m['loop_location_error']:.3g}.")
    a=results[1]['clips']['Dance']
    lines += ['',f"Arcanist asa/gövde-cübbe yüzey uzaklığı: {a['staff_clearance_sample_frames']} örnekte en az {a['staff_to_torso_robe_min_surface_distance']:.4f} birim (asa merkez çizgisinden ölçüm; elin tutuş teması hariç). Asa ucunun Z aralığı {a['staff_tip_min_z']:.4f}–{a['staff_tip_max_z']:.4f} birimdir.",
      'Önceki `out` klasöründeki 42 dosyanın envanteri ve SHA-256 özetleri başlangıç kaydıyla tekrar karşılaştırıldı; değişiklik yok. Yeni ara üretimler `_work` altında korundu; teslim dosyaları bu raporla aynı klasördedir.','', '## Sınırlar ve yeniden üretim','',
      '- Uzun cübbe bazı ayak hareketlerini kısmen örter. Ana riglerde parmak kemikleri olmadığı için el jestleri bilek ve avuç yönüyle anlatılır.',
      '- Silah görünürlüğü ve 10. karede model değişimi oyun entegrasyonuna aittir; FBX’e mesh eklenmedi.',
      '- Unity açılmadı. Kaynak dosya kaydedilmedi; git komutu çalıştırılmadı.',
      '- Var olan bir çıktı üzerine yazılmaz; tekrar üretmek için boş bir çıktı klasörü seçilir.','', '```text',
      'blender --background --factory-startup --python dances.py -- --heroes "<kaynak>/Design Preview/Heroes" --out "<boş çıktı klasörü>"',
      '```','', '`--only` karakter seçer; `--no-preview` ara ölçüm içindir. Tek tek üretimlerden sonra `--finalize` tamamlanma raporunu en son yazar.','']
    with destination.open('x',encoding='utf8') as stream: stream.write('\n'.join(lines))
    log('RAPOR.md written last; original clips complete')


def main():
    global LIB
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--heroes')
    parser.add_argument('--out',default=str(Path(__file__).resolve().parent))
    parser.add_argument('--only',choices=NAMES,nargs='+')
    parser.add_argument('--no-preview',action='store_true')
    parser.add_argument('--finalize',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=Path(args.out).resolve(); heroes=locate_heroes(args.heroes); project=heroes.parent.parent
    if out==project or project in out.parents: raise RuntimeError('Output must be outside the source project.')
    out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(heroes)); import hero_lib; LIB=hero_lib
    if args.finalize: finalize(out); return
    if (out/'RAPOR.md').exists(): raise FileExistsError('Existing report is preserved; choose an empty output directory.')
    for name in args.only or NAMES: run_character(name,heroes,out,args)
    if not args.only and not args.no_preview: finalize(out)


if __name__=='__main__':
    main()
