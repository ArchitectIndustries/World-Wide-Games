"""ARCANON choreography (original Architect Industries code).

Aim/IK pose specs in character space, so the same actions solve correctly on any rig that
uses the shared bone names, including rigs fitted to image-to-3D meshes with a different
rest pose (see rig_generated.py).
"""
import math
from mathutils import Vector
from nxlib import V, TAU, Poser, make_action, ang_dir
import nxanim as A


def add_actions(rig):
    poser = Poser(rig)
    FW = A.fwd(0)


    def staff_upright(p, hand=(-.36, -.22, 1.02), tilt_deg=6, elbow=(-.7, .4, -.4)):
        A.arm(p, 'R', hand, elbow, hand_dir=(-.1, -.3, -.9))
        p['weapon'] = {'dir': ang_dir(-90, 90 - tilt_deg), 'z': V(0, -1, 0)}
        return p


    def cape_hang(p, sway=0.0, flare=0.0):
        p['cape1'] = {'dir': V(math.sin(sway) * .2, .25 + flare * .5, -1)}
        p['cape2'] = {'dir': V(math.sin(sway * 1.3) * .25, .2 + flare * .9, -1)}
        p['cape3'] = {'dir': V(math.sin(sway * 1.6) * .3, .15 + flare * 1.3, -1)}
        return p


    def artifacts(p, t, radius=1.0, lift=0.0):
        for i, n in enumerate(('artifact1', 'artifact2', 'artifact3')):
            a = TAU * (t + i / 3)
            p[n] = {'loc': V(math.cos(a) * .12 * radius, math.sin(a) * .12 * radius, .06 * math.sin(a * 2) + lift), 'dir': V(math.sin(a) * .3, 0, 1)}
        return p


    def idle_pose(t, s=1.0):
        breathe = math.sin(TAU * t)
        p = A.torso(hip=(0, 0, -.025 + .006 * breathe), yaw=-8, lean=3 + 1.2 * breathe, twist=6, look=10, nod=-2)
        A.legs(p, (.16, -.06, .10), (-.13, .07, .10), yaw_l=-12, yaw_r=10)
        staff_upright(p)
        # concept pose: staff planted, free hand open and extended, palm up, channelling
        A.arm(p, 'L', (.5, -.27, 1.31 + .02 * breathe), (.8, .1, -.5), hand_dir=(.55, -.35, .75))
        cape_hang(p, .25 * breathe)
        artifacts(p, t)
        return p


    def run_pose(t):
        fl, fr = A.run_feet(t, .36, .22)
        bob = A.run_bob(t, .04)
        sw = math.sin(TAU * t)
        p = A.torso(hip=(0, 0, -.06 + bob), yaw=0, lean=14, twist=-8 * sw, nod=-6)
        A.legs(p, fl, fr, toe_l=-12 + 25 * max(0, -math.sin(TAU * t)), toe_r=-12 + 25 * max(0, math.sin(TAU * t)))
        # staff carried diagonally, trailing; left arm swings
        A.arm(p, 'R', (-.30, -.10 + .05 * sw, 1.05), (-.6, .5, -.3), hand_dir=(0, -.3, -.9))
        p['weapon'] = {'dir': ang_dir(-150, 35), 'z': V(-1, 0, 0)}
        A.arm(p, 'L', (.30, -.25 * sw, 1.02 + .05 * abs(sw)), (.6, .5, -.3), hand_dir=(.2, -.4 * sw, -.8))
        cape_hang(p, .3 * sw, .7)
        artifacts(p, t * .5, .8, .05)
        return p


    def cast_pose(hand_l, lean=8, twist=-20, hip=(0, 0, -.06), staff_dir=None, stride=.2, look=0):
        p = A.torso(hip=hip, lean=lean, twist=twist, look=look)
        A.legs(p, (.15, -stride, .10), (-.15, stride * .8, .10), yaw_l=-10, yaw_r=20)
        A.arm(p, 'L', hand_l, (.7, .3, -.4), hand_dir=(.1, -1, .2))
        if staff_dir is None:
            staff_upright(p, (-.34, -.18, 1.08))
        else:
            A.arm(p, 'R', (-.28, -.36, 1.12), (-.7, .3, -.3), hand_dir=(0, -1, 0))
            p['weapon'] = {'dir': V(*staff_dir), 'z': V(0, 0, 1)}
        cape_hang(p, 0, .2)
        return p


    ACT = []


    def act(name, keys, loop=False):
        ACT.append(make_action(rig, poser, name, keys, loop))


    act('Idle', [(f, idle_pose(f / 60)) for f in range(0, 61, 10)], True)
    act('Run', [(f, run_pose(f / 20)) for f in range(0, 21, 4)], True)
    # Jump: crouch-load, rise with staff overhead
    jp = A.torso(hip=(0, 0, -.2), lean=18)
    A.legs(jp, (.15, -.1, .10), (-.15, .1, .10))
    staff_upright(jp, (-.33, -.2, .92))
    A.arm(jp, 'L', (.3, -.1, .9), (.6, .4, -.3))
    cape_hang(jp)
    up = A.torso(hip=(0, 0, .05), lean=-4, nod=8)
    A.legs(up, (.12, -.05, .35), (-.12, .12, .2), toe_l=-50, toe_r=-50)
    staff_upright(up, (-.3, -.2, 1.35))
    A.arm(up, 'L', (.45, -.1, 1.55), (.6, .4, -.3), hand_dir=(.3, 0, 1))
    cape_hang(up, 0, -.3)
    act('Jump', [(0, jp), (6, up), (12, up)])
    fall = A.torso(hip=(0, 0, 0), lean=4)
    A.legs(fall, (.14, -.15, .22), (-.12, .1, .30), toe_l=-35, toe_r=-40)
    staff_upright(fall, (-.34, -.2, 1.2))
    A.arm(fall, 'L', (.5, -.05, 1.35), (.6, .4, -.3))
    cape_hang(fall, 0, .9)
    fall2 = dict(fall)
    fall2 = cape_hang(dict(fall), .2, 1.1)
    act('Fall', [(0, fall), (10, fall2), (20, fall)], True)
    land = A.torso(hip=(0, 0, -.22), lean=20)
    A.legs(land, (.17, -.12, .10), (-.17, .1, .10))
    staff_upright(land, (-.34, -.25, .85))
    A.arm(land, 'L', (.38, -.2, .85), (.6, .4, -.3))
    cape_hang(land, 0, .3)
    act('Land', [(0, land), (8, idle_pose(0))])
    # Dash / teleport blink: compress, vanish-lean, reform
    d0 = A.torso(hip=(0, 0, -.12), lean=30, twist=-10)
    A.legs(d0, (.14, -.3, .10), (-.14, .35, .18), toe_r=10)
    staff_upright(d0, (-.3, -.1, 1.0), 25)
    A.arm(d0, 'L', (.25, .2, 1.0), (.5, .6, 0))
    cape_hang(d0, 0, 1.2)
    act('Dash', [(0, idle_pose(0)), (4, d0), (10, d0), (14, idle_pose(0))])
    # Light combo: staff jab, backhand sweep, overhead crack
    def strike(staff_dir, hand_r, hand_l, lean=10, twist=0, stride=.25, zr=(0, 0, 1)):
        p = A.torso(hip=(0, 0, -.07), lean=lean, twist=twist)
        A.legs(p, (.15, -stride, .10), (-.15, stride * .7, .10), yaw_l=-8, yaw_r=25)
        A.arm(p, 'R', hand_r, (-.6, .4, -.3), hand_dir=(0, -1, 0))
        A.arm(p, 'L', hand_l, (.6, .4, -.3), hand_dir=(0, -1, 0))
        p['weapon'] = {'dir': V(*staff_dir), 'z': V(*zr)}
        cape_hang(p, 0, .25)
        return p


    wind = strike((0, .6, .8), (-.25, .05, 1.15), (.1, -.1, 1.05), 0, 25, .15)
    jab = strike((-.05, -1, .15), (-.18, -.48, 1.15), (.05, -.30, 1.12), 14, -10, .32)
    act('Light1', [(0, idle_pose(0)), (4, wind), (7, jab), (12, jab)])
    sweep_a = strike((-1, -.3, .3), (-.42, -.2, 1.1), (-.1, -.2, 1.05), 8, 35, .25)
    sweep_b = strike((1, -.4, .1), (.15, -.45, 1.08), (.32, -.25, 1.0), 12, -40, .3)
    spin = strike((-.2, -.2, 1), (-.25, -.3, 1.25), (.05, -.3, 1.2), 6, 0, .28, (1, 0, 0))
    act('Light2', [(0, jab), (3, sweep_a), (5, spin), (8, sweep_b), (12, sweep_b)])
    over_a = strike((0, .4, 1), (-.12, -.05, 1.62), (.08, -.05, 1.55), -8, 0, .2)
    over_b = strike((0, -1, -.35), (-.1, -.5, 1.0), (.08, -.4, .95), 26, 0, .42)
    act('Light3', [(0, sweep_b), (6, over_a), (10, over_b), (18, over_b)])
    # Heavy: Rune Burst, staff slammed into the ground
    h0 = strike((0, .2, 1), (-.15, -.2, 1.55), (.12, -.15, 1.5), -10, 0, .1)
    h0['hips']['loc'] = V(0, 0, .03)
    h1 = strike((0, -.25, -1), (-.08, -.42, .82), (.08, -.4, .8), 34, 0, .38)
    h1['hips']['loc'] = V(0, 0, -.25)
    act('Heavy', [(0, idle_pose(0)), (10, h0), (15, h1), (28, h1)])
    # Special: Arcane Bolt, left palm thrust with staff raised
    s0 = cast_pose((.22, .05, 1.3), 0, 30)
    s1 = cast_pose((.02, -.62, 1.36), 12, -25, stride=.32)
    sg = cast_pose((.1, -.22, 1.22), 4, 10)
    act('Special', [(0, idle_pose(0)), (4, sg), (8, s0), (12, s1), (26, s1)])
    # Air attack: downward staff spike
    a0 = strike((0, -.6, -.8), (-.12, -.35, 1.0), (.1, -.3, .95), 25, 0, .1)
    A.legs(a0, (.12, -.1, .40), (-.12, .1, .30), toe_l=-40, toe_r=-40)
    act('AirAttack', [(0, fall), (5, a0), (14, a0)])
    # Barrier: staff horizontal before body
    b0 = strike((1, 0, .05), (-.25, -.35, 1.25), (.25, -.35, 1.25), 4, 0, .2, (0, -1, 0))
    act('Guard', [(0, b0), (10, b0)], True)
    # Hit reactions
    hit = A.torso(hip=(0, .08, -.05), lean=-18, twist=15, nod=-15)
    A.legs(hit, (.14, -.05, .10), (-.14, .15, .10))
    staff_upright(hit, (-.38, -.1, 1.0), 18)
    A.arm(hit, 'L', (.4, .05, 1.1), (.6, .4, 0))
    cape_hang(hit, 0, -.4)
    act('Hit', [(0, idle_pose(0)), (3, hit), (12, idle_pose(0))])
    kd1 = A.torso(hip=(0, .3, -.55), lean=-70, nod=-20)
    A.legs(kd1, (.18, -.45, .10), (-.15, -.55, .16), toe_l=40, toe_r=40)
    staff_upright(kd1, (-.45, .2, .5), 70)
    A.arm(kd1, 'L', (.5, .3, .55), (.6, .4, 0))
    cape_hang(kd1, 0, 1.5)
    kd2 = A.torso(hip=(0, .45, -.82), lean=-88, nod=-5)
    A.legs(kd2, (.2, -.6, .10), (-.16, -.7, .10), toe_l=60, toe_r=60)
    staff_upright(kd2, (-.55, .3, .25), 85)
    A.arm(kd2, 'L', (.55, .45, .25), (.6, .4, 0))
    cape_hang(kd2, 0, 1.8)
    act('Knockdown', [(0, hit), (6, kd1), (14, kd2), (24, kd2)])
    gu = A.torso(hip=(0, .15, -.4), lean=30)
    A.legs(gu, (.18, -.2, .10), (-.16, .2, .10))
    staff_upright(gu, (-.35, -.2, .7), 10)
    A.arm(gu, 'L', (.3, -.2, .5), (.6, .4, 0))
    cape_hang(gu)
    act('GetUp', [(0, kd2), (10, gu), (20, idle_pose(0))])
    # Object interaction: pick up, carry overhead (telekinetic + hand), throw
    pk = A.torso(hip=(0, .05, -.35), lean=40)
    A.legs(pk, (.17, -.15, .10), (-.17, .12, .10))
    staff_upright(pk, (-.35, -.25, .8), 15)
    A.arm(pk, 'L', (.12, -.45, .45), (.6, .3, -.2), hand_dir=(0, -.3, -1))
    cape_hang(pk, 0, .4)


    def carry_pose(t):
        p = run_pose(t) if t >= 0 else idle_pose(0)
        A.arm(p, 'L', (.12, -.08, 1.85), (.7, .3, .1), hand_dir=(0, 0, 1))
        return p


    act('Pickup', [(0, idle_pose(0)), (6, pk), (14, carry_pose(-1))])
    act('Carry', [(f, carry_pose(f / 20)) for f in range(0, 21, 4)], True)
    th0 = carry_pose(-1)
    th0 = A.torso(th0, hip=(0, .05, -.05), lean=-12, twist=20)
    A.arm(th0, 'L', (.18, .15, 1.9), (.7, .4, .1), hand_dir=(0, 0, 1))
    th1 = A.torso(dict(th0), hip=(0, -.05, -.1), lean=22, twist=-15)
    A.arm(th1, 'L', (.12, -.6, 1.3), (.7, .2, -.2), hand_dir=(0, -1, -.2))
    A.legs(th1, (.15, -.3, .10), (-.15, .2, .10))
    act('Throw', [(0, th0), (5, th1), (14, th1)])
    # Transformation into the Astral Archmage: rise and spread arms
    tr0 = A.torso(hip=(0, 0, -.15), lean=20, nod=-25)
    A.legs(tr0, (.15, -.05, .10), (-.15, .05, .10))
    staff_upright(tr0, (-.25, -.2, 1.0), 0)
    A.arm(tr0, 'L', (.18, -.25, 1.05), (.6, .3, -.3))
    cape_hang(tr0)
    artifacts(tr0, 0, .6)
    tr1 = A.torso(hip=(0, 0, .18), lean=-10, nod=25)
    A.legs(tr1, (.1, -.02, .30), (-.1, .02, .30), toe_l=-60, toe_r=-60)
    A.arm(tr1, 'R', (-.62, -.05, 1.75), (-.6, .3, -.3), hand_dir=(0, 0, 1))
    tr1['weapon'] = {'dir': V(-.3, 0, 1)}
    A.arm(tr1, 'L', (.62, -.05, 1.75), (.6, .3, -.3), hand_dir=(0, 0, 1))
    cape_hang(tr1, 0, 1.4)
    artifacts(tr1, .3, 2.2, .3)
    act('Transform', [(0, idle_pose(0)), (14, tr0), (30, tr1), (40, tr1)])


    def asc_idle(t):
        p = idle_pose(t)
        hover = .12 + .03 * math.sin(TAU * t)
        p['hips']['loc'] = V(0, 0, hover)
        A.legs(p, (.10, -.04, .10 + hover + .06), (-.10, .05, .10 + hover + .02), toe_l=-55, toe_r=-50)
        A.arm(p, 'L', (.48, -.18, 1.42 + .04 * math.sin(TAU * t)), (.6, .3, -.6), hand_dir=(.3, -.4, .8))
        cape_hang(p, .3 * math.sin(TAU * t), .5)
        artifacts(p, t * 2, 1.8, .15)
        return p


    act('AscIdle', [(f, asc_idle(f / 40)) for f in range(0, 41, 8)], True)
    # Victory: floating meditation
    def vic(t):
        p = A.torso(hip=(0, 0, .02 + .04 * math.sin(TAU * t)), lean=-2, nod=12)
        A.legs(p, (.26, -.22, .62 + .04 * math.sin(TAU * t)), (-.26, -.2, .60 + .04 * math.sin(TAU * t)), knee_l=V(.8, -.6, 0), knee_r=V(-.8, -.6, 0), toe_l=-10, toe_r=-10, yaw_l=60, yaw_r=-60)
        A.arm(p, 'L', (.25, -.25, 1.05), (.7, .2, -.3), hand_dir=(0, -.4, .9))
        A.arm(p, 'R', (-.25, -.25, 1.05), (-.7, .2, -.3), hand_dir=(0, -.4, .9))
        p['weapon'] = {'dir': V(.1, 0, 1)}
        cape_hang(p, .2 * math.sin(TAU * t), .2)
        artifacts(p, t, 2.5, .3)
        return p


    act('Victory', [(f, vic(f / 60)) for f in range(0, 61, 10)], True)
    act('KO', [(0, hit), (8, kd1), (20, kd2), (40, kd2)])
    return ACT
