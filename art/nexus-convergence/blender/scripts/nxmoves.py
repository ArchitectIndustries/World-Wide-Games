"""Shared choreography for Nexus Convergence roster fighters (original Architect Industries code).

Every fighter exposes the same 23 Actions the arena runtime expects (Idle, Run, Jump, Fall,
Land, Dash, Light1-3, Heavy, Special, AirAttack, Guard, Hit, Knockdown, GetUp, Pickup, Carry,
Throw, Transform, AscIdle, Victory, KO). This module supplies the body mechanics (torso and
legs) for the generic states; each character script supplies its own stance, arm/weapon
poses per state, attack keyframes and secondary motion (capes, tails, wings, hair), which
is where the fighting style lives.

C (character spec) keys:
  stance(t) -> pose            looping idle, the character's signature stance
  arms(p, mode, t) -> None     arm/weapon/extra bones for a generic state
                                modes: run, crouch, up, fall, dash, hit, kd, pick, carry,
                                       throw0, throw1, gather, burst, asc, victory
  sway(p, t, k) -> None        secondary chains; k = 0 calm .. 2 violent
  attacks: {Light1: keys, ...}  keys = [(frame, pose)] for the 7 combat clips
  hover: float                 metres the fighter floats (energy beings)
  victory(t) / asc_idle(t)     optional overrides
"""
import math
from nxlib import V, make_action, TAU
import nxanim as A

ATTACKS = ('Light1', 'Light2', 'Light3', 'Heavy', 'Special', 'AirAttack', 'Guard')


def lift(p, h, toe=-55):
    """Raise a pose by h metres (hovering fighters keep their feet off the floor)."""
    if not h:
        return p
    if 'hips' in p:
        p['hips'] = dict(p['hips'])
        p['hips']['loc'] = V(*p['hips'].get('loc', (0, 0, 0))) + V(0, 0, h)
    for s in ('L', 'R'):
        t = p.get(f'thigh.{s}')
        if t and 'ik' in t:
            p[f'thigh.{s}'] = dict(t, ik=V(*t['ik']) + V(0, 0, h))
        if f'foot.{s}' in p:
            p[f'foot.{s}'] = {'dir': A.ang_dir(0, toe)}
    return p


def build(rig, poser, C):
    acts = []
    H = C.get('hover', 0.0)
    arms, sway = C['arms'], C['sway']

    def act(name, keys, loop=False):
        acts.append(make_action(rig, poser, name, [(f, lift(dict(p), H)) for f, p in keys], loop))

    def P(mode, t=0.0, k=1.0, **torso):
        p = A.torso(**torso)
        return p, mode, t, k

    def fin(p, mode, t=0.0, k=1.0):
        arms(p, mode, t)
        sway(p, t, k)
        return p

    stance = C['stance']
    idle0 = stance(0)
    act('Idle', [(f, stance(f / 60)) for f in range(0, 61, 10)], True)

    def run_pose(t, mode='run'):
        fl, fr = A.run_feet(t, .38, .22)
        sw = math.sin(TAU * t)
        p = A.torso(hip=(0, 0, -.06 + A.run_bob(t, .04)), lean=16, twist=-9 * sw, nod=-6)
        A.legs(p, fl, fr, toe_l=-12 + 28 * max(0, -sw), toe_r=-12 + 28 * max(0, sw))
        return fin(p, mode, t, 1.6)

    act('Run', [(f, run_pose(f / 20)) for f in range(0, 21, 4)], True)
    jp = A.torso(hip=(0, 0, -.2), lean=18)
    A.legs(jp, (.15, -.1, .10), (-.15, .1, .10))
    fin(jp, 'crouch', 0, .5)
    up = A.torso(hip=(0, 0, .05), lean=-4, nod=8)
    A.legs(up, (.12, -.05, .35), (-.12, .12, .2), toe_l=-50, toe_r=-50)
    fin(up, 'up', 0, 1.2)
    act('Jump', [(0, jp), (6, up), (12, up)])
    fall = A.torso(hip=(0, 0, 0), lean=4)
    A.legs(fall, (.14, -.15, .22), (-.12, .1, .30), toe_l=-35, toe_r=-40)
    fin(fall, 'fall', 0, 1.5)
    fall2 = fin(dict(fall), 'fall', .5, 1.8)
    act('Fall', [(0, fall), (10, fall2), (20, fall)], True)
    land = A.torso(hip=(0, 0, -.22), lean=20)
    A.legs(land, (.17, -.12, .10), (-.17, .1, .10))
    fin(land, 'crouch', 0, 1)
    act('Land', [(0, land), (8, idle0)])
    d0 = A.torso(hip=(0, 0, -.14), lean=30, twist=-10)
    A.legs(d0, (.14, -.3, .10), (-.14, .35, .18), toe_r=10)
    fin(d0, 'dash', 0, 2)
    act('Dash', [(0, idle0), (4, d0), (10, d0), (14, idle0)])
    for name in ATTACKS:
        keys = C['attacks'][name]
        act(name, keys, name == 'Guard')
    hit = A.torso(hip=(0, .08, -.05), lean=-18, twist=15, nod=-15)
    A.legs(hit, (.14, -.05, .10), (-.14, .15, .10))
    fin(hit, 'hit', 0, 1.5)
    act('Hit', [(0, idle0), (3, hit), (12, idle0)])
    kd1 = A.torso(hip=(0, .3, -.55), lean=-70, nod=-20)
    A.legs(kd1, (.18, -.45, .10), (-.15, -.55, .16), toe_l=40, toe_r=40)
    fin(kd1, 'kd', 0, 2)
    kd2 = A.torso(hip=(0, .45, -.82), lean=-88, nod=-5)
    A.legs(kd2, (.2, -.6, .10), (-.16, -.7, .10), toe_l=60, toe_r=60)
    fin(kd2, 'kd', 1, 1)
    act('Knockdown', [(0, hit), (6, kd1), (14, kd2), (24, kd2)])
    gu = A.torso(hip=(0, .15, -.4), lean=30)
    A.legs(gu, (.18, -.2, .10), (-.16, .2, .10))
    fin(gu, 'crouch', 0, 1)
    act('GetUp', [(0, kd2), (10, gu), (20, idle0)])
    pk = A.torso(hip=(0, .05, -.35), lean=40)
    A.legs(pk, (.17, -.15, .10), (-.17, .12, .10))
    fin(pk, 'pick', 0, .6)

    def carry(t):
        if t < 0:
            p = stance(0)
            arms(p, 'carry', 0)
            return p
        return run_pose(t, 'carry')

    act('Pickup', [(0, idle0), (6, pk), (14, carry(-1))])
    act('Carry', [(f, carry(f / 20)) for f in range(0, 21, 4)], True)
    th0 = A.torso(hip=(0, .05, -.05), lean=-12, twist=20)
    A.legs(th0, (.15, -.1, .10), (-.15, .15, .10))
    fin(th0, 'throw0', 0, 1)
    th1 = A.torso(hip=(0, -.05, -.1), lean=22, twist=-15)
    A.legs(th1, (.15, -.3, .10), (-.15, .2, .10))
    fin(th1, 'throw1', 0, 1.5)
    act('Throw', [(0, th0), (5, th1), (14, th1)])
    tr0 = A.torso(hip=(0, 0, -.16), lean=22, nod=-25)
    A.legs(tr0, (.16, -.05, .10), (-.16, .05, .10))
    fin(tr0, 'gather', 0, .5)
    tr1 = A.torso(hip=(0, 0, .16), lean=-10, nod=22)
    A.legs(tr1, (.1, -.02, .28), (-.1, .02, .28), toe_l=-60, toe_r=-60)
    fin(tr1, 'burst', 0, 2)
    act('Transform', [(0, idle0), (14, tr0), (30, tr1), (40, tr1)])

    def asc_idle(t):
        if 'asc_idle' in C:
            return C['asc_idle'](t)
        p = stance(t)
        arms(p, 'asc', t)
        sway(p, t, 1.4)
        return p

    act('AscIdle', [(f, asc_idle(f / 40)) for f in range(0, 41, 8)], True)

    def vic(t):
        if 'victory' in C:
            return C['victory'](t)
        p = A.torso(hip=(0, 0, -.02 + .015 * math.sin(TAU * t)), lean=-4, nod=10)
        A.legs(p, (.16, -.06, .10), (-.16, .08, .10), yaw_l=-15, yaw_r=15)
        return fin(p, 'victory', t, .8)

    act('Victory', [(f, vic(f / 60)) for f in range(0, 61, 10)], True)
    act('KO', [(0, hit), (8, kd1), (20, kd2), (40, kd2)])
    return acts


def atk(hip=(0, 0, -.08), lean=10, twist=0, stride=.25, yaw_l=-8, yaw_r=25, feet=None, nod=0, look=0):
    """Torso + legs for an attack key; character scripts add arms and weapons."""
    p = A.torso(hip=hip, lean=lean, twist=twist, nod=nod, look=look)
    if feet:
        A.legs(p, *feet)
    else:
        A.legs(p, (.15, -stride, .10), (-.15, stride * .7, .10), yaw_l=yaw_l, yaw_r=yaw_r)
    return p
