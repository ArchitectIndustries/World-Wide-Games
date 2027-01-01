"""Hand-keyed gait and action curves shared by the Viridia humans."""
import bpy, math
from mathutils import Euler, Matrix, Vector, Quaternion

FPS = 30
R = math.radians


def curve(keys, t):
    """Periodic Catmull-Rom through evenly spaced keys."""
    n = len(keys)
    x = (t % 1) * n
    i = int(x)
    f = x - i
    a, b, c, d = (keys[(i + k - 1) % n] for k in range(4))
    return .5 * ((2 * b) + (-a + c) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (-a + 3 * b - 3 * c + d) * f ** 3)


# eight keys from right-foot contact; degrees; + = forward/flex
WALK = dict(thigh=[24, 20, 8, -6, -16, -6, 14, 25], knee=[4, 14, 12, 6, 12, 42, 56, 22], foot=[10, 0, -4, -8, -2, 18, 4, -4])
RUN = dict(thigh=[36, 24, 4, -18, -24, 2, 34, 46], knee=[18, 36, 28, 14, 34, 86, 98, 52], foot=[6, -6, -12, 6, 24, 20, 6, -2])


def animate(rig, who, j):
    bpy.context.scene.render.fps = FPS
    pb = rig.pose.bones
    rest = {b.name: b.bone.matrix_local.to_3x3() for b in pb}
    for b in pb:
        b.rotation_mode = 'QUATERNION'

    def pose(d, loc=(0, 0, 0)):
        """d: bone -> (rx, ry, rz) degrees in character axes (x right-hand pitch, y roll, z yaw)."""
        for b in pb:
            e = d.get(b.name, (0, 0, 0))
            q = e if isinstance(e, Quaternion) else Euler([R(a) for a in e], 'XYZ').to_quaternion()
            M = rest[b.name]
            b.rotation_quaternion = (M.inverted() @ q.to_matrix() @ M).to_quaternion()
            b.location = (0, 0, 0)
        pb['hips'].location = rest['hips'].inverted() @ Vector(loc)

    # bring the A-pose legs and arms to natural rest
    def stance(legs=1., armin=1.):
        d = {}
        for s, k in (('L', 1), ('R', -1)):
            lean = math.degrees(math.atan2(j['an'].x - j['hip'].x, j['hip'].z - j['an'].z))
            d['thigh.' + s] = [0, k * (lean - 2.5) * legs, 0]
            d['shin.' + s] = [0, 0, 0]
            d['foot.' + s] = [0, 0, k * 4]
            d['arm.' + s] = [0, k * 15 * armin, 0]
            d['fore.' + s] = [-14, k * 4, 0]
            d['hand.' + s] = [0, 0, 0]
            d['fing.' + s] = [-14, 0, 0]
            d['clav.' + s] = [0, 0, 0]
        for n in ('hips', 'spine', 'chest', 'neck', 'head'):
            d[n] = [0, 0, 0]
        return d

    acts = []

    def clip(name, frames, fn):
        a = bpy.data.actions.new(name)
        a.use_fake_user = True
        rig.animation_data_create()
        rig.animation_data.action = a
        for f in range(frames + 1):
            d, loc = fn(f / frames)
            pose(d, loc)
            for b in pb:
                if b.name != 'root':
                    b.keyframe_insert('rotation_quaternion', frame=f + 1)
            pb['hips'].keyframe_insert('location', frame=f + 1)
        for fc in a.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'
        tr = rig.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 1, a)
        tr.mute = True
        rig.animation_data.action = None
        acts.append(name)

    S = lambda t, h=1, p=0: math.sin((t * h + p) * math.tau)

    def leg_drop(d, k=1):
        """Lower the pelvis so the longer leg stays planted."""
        L1 = (j['hip'] - j['kn']).length
        L2 = (j['kn'] - j['an']).length
        best = 0
        for s in 'LR':
            th = R(-d['thigh.' + s][0])
            kn = R(d['shin.' + s][0])
            best = max(best, L1 * math.cos(th) + L2 * math.cos(th - kn))
        return (best - (L1 + L2)) * k

    def gait(tab, arm, elbow, lean, twist, bob, crouch=0, step=1., carry=0):
        def f(t):
            d = stance(.9)
            for s, ph, k in (('R', 0, -1), ('L', .5, 1)):
                th = curve(tab['thigh'], t + ph) * step + crouch * 46
                kn = curve(tab['knee'], t + ph) * (1 if not crouch else .7) + crouch * 84
                ft = curve(tab['foot'], t + ph) - crouch * 30
                d['thigh.' + s][0] = -th
                d['shin.' + s][0] = kn
                d['foot.' + s][0] = ft
                sw = curve(tab['thigh'], t + ph + .5) / 25 * arm
                d['arm.' + s][0] = -sw - lean * .4
                d['fore.' + s][0] = -elbow - max(0, sw) * .55
                d['hand.' + s][0] = -4
            tw = S(t, 1, .25) * twist
            d['hips'] = [lean * .25, S(t, 1, .0) * twist * .35, tw * .6]
            d['spine'] = [lean * .4 + crouch * 14, -S(t, 1, 0) * twist * .3, -tw * .8]
            d['chest'] = [lean * .4 + crouch * 14, 0, -tw * .9]
            d['neck'] = [-lean * .4 - crouch * 13, 0, tw * .5]
            d['head'] = [-lean * .5 - crouch * 13, 0, tw * .5]
            z = leg_drop(d) + bob * (S(t, 2, .1))
            return d, (S(t, 1, .0) * .012, 0, z)
        return f

    def idle(t):
        d = stance()
        br = S(t)
        d['chest'] = [br * 1.1 - .5, 0, S(t, 1, .2) * .8]
        d['spine'] = [br * .6, S(t, 1, .3) * .7, 0]
        d['head'] = [-br * .7, 0, S(t, 1, .45) * 3.5]
        d['hips'] = [0, S(t, 1, .1) * .8, 0]
        for s, k in (('L', 1), ('R', -1)):
            d['clav.' + s] = [0, -k * br * .9, 0]
            d['arm.' + s][0] = br * .9 + 2
            d['thigh.' + s][1] += -S(t, 1, .1) * .8
        d['thigh.R'][0], d['shin.R'][0], d['foot.R'][0] = -6, 9, -3
        return d, (S(t, 1, .1) * .006, 0, leg_drop(d))

    if who == 'player':
        clip('Idle', 120, idle)
        clip('Walk', 32, gait(WALK, 22, 18, 3, 7, .012))
        clip('Run', 21, gait(RUN, 42, 72, 13, 12, .03))
        clip('SneakWalk', 40, gait(WALK, 14, 48, 8, 6, .006, crouch=1, step=.62))

        def sneak(t):
            d, l = gait(WALK, 0, 48, 8, 0, 0, crouch=1, step=.35)(.06)
            br = S(t)
            d['chest'][0] += br * 1.2
            d['head'][2] += S(t, 1, .3) * 7
            return d, l
        clip('SneakIdle', 100, sneak)

        ez = lambda x: x * x * (3 - 2 * x)

        def pulse(t):
            d, l = idle(0)
            # raise (0-.18), recoil (.18-.34), hold, settle
            up = ez(min(1, t / .16)) * (1 - ez(max(0, min(1, (t - .62) / .38))))
            kick = math.exp(-((t - .24) / .07) ** 2)
            d['arm.R'] = [-82 * up + kick * 16, -14 * (1 - up) - 6 * up, 10 * up]
            d['fore.R'] = [-14 - 10 * up - kick * 24, 0, 0]
            d['hand.R'] = [26 * up, 0, 0]
            d['fing.R'] = [-10, 0, 0]
            d['arm.L'] = [-38 * up, 12, -18 * up]
            d['fore.L'] = [-14 - 62 * up, 0, -16 * up]
            d['chest'] = [3 * up - kick * 5, 0, 15 * up]
            d['spine'] = [2 * up, 0, 7 * up]
            d['head'] = [0, 0, -18 * up]
            return d, l
        clip('Pulse', 18, pulse)

        def parry(t):
            d, l = idle(0)
            up = ez(min(1, t / .14)) * (1 - ez(max(0, min(1, (t - .6) / .4))))
            for s, k in (('L', 1), ('R', -1)):
                d['arm.' + s] = [-58 * up, k * (15 - 30 * up), -k * 26 * up]
                d['fore.' + s] = [-14 - 96 * up, 0, -k * 28 * up]
            d['chest'] = [9 * up, 0, 0]
            d['head'] = [-6 * up, 0, 0]
            d['thigh.R'][0], d['shin.R'][0], d['foot.R'][0] = -6 - 12 * up, 9 + 22 * up, -3 - 10 * up
            d['thigh.L'][0], d['shin.L'][0], d['foot.L'][0] = -18 * up, 26 * up, -8 * up
            return d, (0, 0, leg_drop(d))
        clip('Parry', 16, parry)
    else:
        def read(lift):
            def f(t):
                d, l = idle(t)
                br = S(t)
                for s, k in (('L', 1), ('R', -1)):
                    d['arm.' + s] = [-8 - 6 * lift + br * .6, k * 14, -k * 4]
                    d['fore.' + s] = [-58 - 10 * lift, 0, -k * 44]
                    d['hand.' + s] = [-4, k * 6, 0]
                    d['fing.' + s] = [-26, 0, 0]
                d['neck'] = [4 - 4 * lift, 0, 0]
                d['head'] = [6 - 7 * lift - br * .6, S(t, 1, .2) * 1.2, S(t, 1, .45) * (5 - 2 * lift)]
                return d, l
            return f
        clip('Idle', 130, read(0))
        clip('Attend', 110, read(1))

        def talk(t):
            d, l = read(1)(t)
            g = .5 - .5 * math.cos(t * math.tau)
            d['arm.R'] = [-24 - 26 * g, -10 - 8 * g, 8 + 10 * S(t, 2)]
            d['fore.R'] = [-74 + 12 * S(t, 2, .1) * g, 0, 30 - 44 * g]
            d['hand.R'] = [-6 - 18 * g, -20 - 24 * g, 0]
            d['head'] = [-2 + 3 * S(t, 2), 2 * S(t), 4 * S(t, 1, .3)]
            d['chest'][2] += 4 * S(t, 1, .1)
            return d, l
        clip('Talk', 90, talk)
    pose(stance())
    return acts
