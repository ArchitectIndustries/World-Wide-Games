"""RAIJIN KADE choreography (original Architect Industries code).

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


    def grip(p, W, bdir, z=(0, 0, 1), elbow_r=(-.7, .4, -.4), elbow_l=(.7, .4, -.4), one_hand=False, left=None):
        bdir = V(*bdir).normalized()
        W = V(*W)
        A.arm(p, 'R', W, elbow_r, hand_dir=bdir)
        p['weapon'] = {'dir': bdir, 'z': V(*z)}
        if not one_hand:
            A.arm(p, 'L', W - bdir * .14, elbow_l, hand_dir=bdir)
        elif left:
            A.arm(p, 'L', *left)
        return p


    def hair(p, sway=0.0, lift=0.0):
        p['hair1'] = {'dir': V(math.sin(sway) * .3, .7 + lift * .4, -.7 + lift * .5)}
        p['hair2'] = {'dir': V(math.sin(sway * 1.4) * .4, .3 + lift, -1 + lift * .6)}
        return p


    def stance(t=0.0, s=1.0):
        br = math.sin(TAU * t)
        # waki-gamae low guard from the concept: blade held low at the right side, tip forward and down,
        # left hand resting on the saya, weight sunk into a wide stance
        p = A.torso(hip=(0, .02, -.13 + .006 * br), yaw=20, lean=9 + br, twist=-16, look=-8)
        A.legs(p, (.17, -.27, .10), (-.17, .2, .10), yaw_l=-8, yaw_r=45)
        grip(p, (-.37, -.14, .93 + .01 * br), (-.32, -.72, -.6), (0, 0, 1), one_hand=True,
             left=((.17, -.2, .99), (.6, .4, -.3), (0, -1, -.3)))
        hair(p, .2 * br)
        return p


    def run_pose(t):
        fl, fr = A.run_feet(t, .4, .24)
        sw = math.sin(TAU * t)
        p = A.torso(hip=(0, 0, -.08 + A.run_bob(t, .045)), lean=22, twist=-10 * sw, nod=-10)
        A.legs(p, fl, fr, toe_l=-12 + 30 * max(0, -math.sin(TAU * t)), toe_r=-12 + 30 * max(0, math.sin(TAU * t)))
        grip(p, (-.28, .05, .95), (-.25, .9, -.35), (0, 0, 1), one_hand=True, left=((.28, -.28 * sw, 1.05 + .06 * abs(sw)), (.6, .5, -.3), (.1, -.4 * sw, -.8)))
        hair(p, .4 * sw, .8)
        return p


    ACT = []


    def act(name, keys, loop=False):
        ACT.append(make_action(rig, poser, name, keys, loop))


    act('Idle', [(f, stance(f / 50)) for f in range(0, 51, 10)], True)
    act('Run', [(f, run_pose(f / 18)) for f in range(0, 19, 3)], True)
    jp = A.torso(hip=(0, 0, -.24), lean=20)
    A.legs(jp, (.16, -.12, .10), (-.16, .12, .10))
    grip(jp, (-.2, -.1, .85), (-.2, .6, -.6), one_hand=True, left=((.3, -.1, .9), (.6, .4, -.3), None))
    hair(jp)
    up = A.torso(hip=(0, 0, .06), lean=-6, nod=6)
    A.legs(up, (.12, -.08, .4), (-.12, .1, .22), toe_l=-55, toe_r=-50)
    grip(up, (-.25, -.05, 1.2), (-.3, .5, .8), one_hand=True, left=((.42, -.05, 1.45), (.6, .4, -.3), None))
    hair(up, 0, -.4)
    act('Jump', [(0, jp), (6, up), (12, up)])
    fall = A.torso(hip=(0, 0, 0), lean=8)
    A.legs(fall, (.14, -.16, .26), (-.12, .1, .32), toe_l=-40, toe_r=-40)
    grip(fall, (-.3, -.1, 1.1), (-.4, .4, .5), one_hand=True, left=((.45, -.05, 1.25), (.6, .4, -.3), None))
    hair(fall, 0, 1)
    act('Fall', [(0, fall), (10, hair(dict(fall), .3, 1.2)), (20, fall)], True)
    land = A.torso(hip=(0, 0, -.26), lean=24)
    A.legs(land, (.18, -.14, .10), (-.18, .12, .10))
    grip(land, (-.25, -.2, .8), (-.3, -.3, -.9), one_hand=True, left=((.35, -.25, .75), (.6, .4, -.3), None))
    hair(land, 0, .4)
    act('Land', [(0, land), (8, stance(0))])
    # Lightning dash: low lunge, blade trailing
    dl = A.torso(hip=(0, -.05, -.25), lean=40, twist=10)
    A.legs(dl, (.15, -.45, .10), (-.15, .42, .2), toe_r=15)
    grip(dl, (-.3, .1, .85), (-.3, .9, .05), (0, 0, 1), one_hand=True, left=((.3, -.35, .9), (.6, .5, 0), (0, -1, 0)))
    hair(dl, 0, 1.5)
    act('Dash', [(0, stance(0)), (3, dl), (10, dl), (14, stance(0))])


    def cut(W, bdir, z=(0, 0, 1), lean=10, twist=0, stride=.3, hip=-.12, yaw=0):
        p = A.torso(hip=(0, 0, hip), yaw=yaw, lean=lean, twist=twist)
        A.legs(p, (.16, -stride, .10), (-.15, stride * .75, .10), yaw_l=-5, yaw_r=35)
        grip(p, W, bdir, z)
        hair(p, -twist / 60, .3)
        return p


    # Light1: horizontal slash right->left
    l1a = cut((-.35, -.15, 1.2), (-.95, .2, .1), (0, 0, 1), 6, 45, .25)
    l1b = cut((.2, -.4, 1.1), (.9, -.45, 0), (0, 0, 1), 14, -45, .35)
    l1c = cut((.28, -.28, 1.0), (.72, .45, -.3), (0, 0, 1), 12, -62, .36)
    act('Light1', [(0, stance(0)), (3, l1a), (6, l1b), (9, l1c), (12, l1c)])
    # Light2: rising diagonal
    l2a = cut((.2, -.2, .85), (.6, -.3, -.75), (-1, 0, 0), 14, -30, .3)
    l2b = cut((-.25, -.35, 1.45), (-.6, -.4, .7), (1, 0, 0), 2, 35, .32, -.06)
    act('Light2', [(0, l1b), (4, l2a), (7, l2b), (12, l2b)])
    # Light3: vertical cleave
    l3a = cut((-.05, -.05, 1.62), (0, .45, .9), (0, -1, 0), -10, 0, .22, -.04)
    l3b = cut((-.02, -.45, .95), (0, -.7, -.7), (0, -1, 0), 30, 0, .45, -.24)
    l3c = cut((-.04, -.4, .82), (0, -.45, -.9), (0, -1, 0), 34, 0, .47, -.27)
    act('Light3', [(0, l2b), (6, l3a), (9, l3b), (12, l3c), (18, l3c)])
    # Heavy: spinning rising launcher
    hv0 = cut((.25, .1, .8), (.5, .5, -.7), (0, 0, 1), 18, -70, .28, -.22)
    hv1 = cut((-.3, -.3, 1.25), (-.7, -.5, .5), (0, 0, 1), 0, 90, .3, -.1, yaw=180)
    hv2 = cut((-.05, -.3, 1.7), (-.1, -.3, 1), (1, 0, 0), -14, 0, .2, .02)
    act('Heavy', [(0, stance(0)), (8, hv0), (13, hv1), (17, hv2), (28, hv2)])
    # Special: iai thrust (Lightning Dash attack)
    sp0 = cut((-.15, .05, 1.0), (-.2, .95, .1), (0, 0, 1), 18, 30, .3, -.2)
    sp1 = A.torso(hip=(0, -.05, -.3), lean=30, twist=-25)
    A.legs(sp1, (.16, -.6, .10), (-.15, .5, .14), toe_r=20)
    grip(sp1, (-.05, -.62, 1.15), (0, -1, .05), (0, 0, 1), one_hand=True, left=((.35, .25, 1.1), (.6, .5, 0), (0, 1, 0)))
    hair(sp1, 0, 1.6)
    act('Special', [(0, stance(0)), (8, sp0), (12, sp1), (26, sp1)])
    aa = cut((-.05, -.35, 1.0), (0, -.55, -.85), (0, -1, 0), 25, 0, .1, 0)
    A.legs(aa, (.12, -.1, .42), (-.12, .1, .3), toe_l=-40, toe_r=-40)
    act('AirAttack', [(0, fall), (5, aa), (14, aa)])
    # Guard / parry: blade vertical across centerline
    gd = cut((-.05, -.32, 1.2), (.05, -.1, 1), (0, -1, 0), 4, -10, .25, -.14)
    act('Guard', [(0, gd), (10, gd)], True)
    hit = A.torso(hip=(0, .08, -.08), lean=-20, twist=18, nod=-12)
    A.legs(hit, (.15, -.06, .10), (-.15, .16, .10))
    grip(hit, (-.35, -.05, 1.0), (-.4, -.3, -.8), one_hand=True, left=((.4, .1, 1.15), (.6, .4, 0), None))
    hair(hit, .5, 0)
    act('Hit', [(0, stance(0)), (3, hit), (12, stance(0))])
    kd1 = A.torso(hip=(0, .3, -.55), lean=-70, nod=-20)
    A.legs(kd1, (.18, -.45, .10), (-.15, -.55, .16), toe_l=40, toe_r=40)
    grip(kd1, (-.45, .2, .55), (-.6, -.5, -.3), one_hand=True, left=((.5, .3, .55), (.6, .4, 0), None))
    hair(kd1, 0, 1.2)
    kd2 = A.torso(hip=(0, .45, -.82), lean=-88, nod=-5)
    A.legs(kd2, (.2, -.6, .10), (-.16, -.7, .10), toe_l=60, toe_r=60)
    grip(kd2, (-.55, .3, .25), (-.7, -.6, 0), one_hand=True, left=((.55, .45, .25), (.6, .4, 0), None))
    hair(kd2, 0, 1.4)
    act('Knockdown', [(0, hit), (6, kd1), (14, kd2), (24, kd2)])
    gu = A.torso(hip=(0, .15, -.4), lean=30)
    A.legs(gu, (.18, -.2, .10), (-.16, .2, .10))
    grip(gu, (-.35, -.2, .7), (-.3, -.3, -.9), one_hand=True, left=((.3, -.2, .5), (.6, .4, 0), None))
    hair(gu)
    act('GetUp', [(0, kd2), (10, gu), (20, stance(0))])
    pk = A.torso(hip=(0, .05, -.38), lean=42)
    A.legs(pk, (.17, -.16, .10), (-.17, .12, .10))
    grip(pk, (-.3, .0, .85), (-.3, .9, -.3), one_hand=True, left=((.12, -.45, .42), (.6, .3, -.2), (0, -.3, -1)))
    hair(pk, 0, .5)


    def carry_pose(t):
        p = run_pose(t) if t >= 0 else stance(0)
        if t < 0:
            grip(p, (-.3, .0, .95), (-.3, .9, -.3), one_hand=True)
        A.arm(p, 'L', (.12, -.08, 1.85), (.7, .3, .1), hand_dir=(0, 0, 1))
        return p


    act('Pickup', [(0, stance(0)), (6, pk), (14, carry_pose(-1))])
    act('Carry', [(f, carry_pose(f / 18)) for f in range(0, 19, 3)], True)
    th0 = A.torso(carry_pose(-1), hip=(0, .05, -.06), lean=-12, twist=22)
    A.arm(th0, 'L', (.18, .15, 1.9), (.7, .4, .1), hand_dir=(0, 0, 1))
    th1 = A.torso(dict(th0), hip=(0, -.05, -.12), lean=24, twist=-15)
    A.arm(th1, 'L', (.12, -.6, 1.3), (.7, .2, -.2), hand_dir=(0, -1, -.2))
    A.legs(th1, (.16, -.32, .10), (-.15, .22, .10))
    act('Throw', [(0, th0), (5, th1), (14, th1)])
    # Transform: blade raised to the storm
    t0 = cut((-.05, -.2, .95), (0, -.2, -1), (0, -1, 0), 25, 0, .2, -.2)
    t1 = A.torso(hip=(0, 0, .02), lean=-12, nod=25)
    A.legs(t1, (.2, -.1, .10), (-.2, .1, .10))
    grip(t1, (-.05, -.05, 1.9), (0, 0, 1), (0, -1, 0))
    hair(t1, 0, 1.4)
    act('Transform', [(0, stance(0)), (14, t0), (30, t1), (40, t1)])


    def asc_idle(t):
        p = stance(t)
        p['hips']['loc'] = V(0, .02, -.16 + .01 * math.sin(TAU * t))
        A.legs(p, (.2, -.3, .10), (-.19, .22, .10), yaw_l=-5, yaw_r=45)
        hair(p, .5 * math.sin(TAU * t), .9)
        return p


    act('AscIdle', [(f, asc_idle(f / 30)) for f in range(0, 31, 6)], True)


    def vic(t):
        p = A.torso(hip=(0, 0, -.02), lean=2, twist=-10, look=-25, nod=-6)
        A.legs(p, (.14, -.04, .10), (-.14, .06, .10))
        grip(p, (.08, -.14, 1.0), (.95, .15, 0), (0, 0, 1), one_hand=True, left=((.14, -.08, 1.0), (.6, .4, -.3), (0, .3, -1)))
        hair(p, .3 * math.sin(TAU * t), .3 + .2 * math.sin(TAU * t))
        return p


    act('Victory', [(f, vic(f / 60)) for f in range(0, 61, 15)], True)
    act('KO', [(0, hit), (8, kd1), (20, kd2), (40, kd2)])
    return ACT
