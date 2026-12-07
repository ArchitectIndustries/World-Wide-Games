"""Choreography for the six remaining Nexus Convergence roster fighters (original Architect Industries code).

Each fighter is a character spec for nxmoves.build (shared body mechanics for the generic states)
plus its own stance, arm/prop poses, secondary chains and seven combat clips, which is where the
fighting style lives:

  colt-vesper  gunslinger: low two-gun stance, quick-draw shots, fan-the-hammer volley, coat tails
  aegis-9      heavy combat robot: planted guard, slow piston punches, ground slam, no secondary
  hex-volt     drone tech: open-hand casting, three drones that orbit and dive, coat tails
  embermaw     dragon warrior: hunched predator stance, claw rakes, wing buffet, fire breath, tail
  nexis        energy being: hovers, flowing ribbon arms, crystal shards that orbit and fire
  xylar-voss   alien hunter: crouched stalking stance, claw lunges, tail strike, plasma orb, tendrils

All positions are character space (+Z up, faces -Y, left = +X) for a fighter about 1.9 m tall, so the
same specs solve on rigs fitted to image-to-3D meshes (see fit_trellis.py).
"""
import math
from nxlib import V, TAU, Poser, ang_dir
import nxanim as A
import nxmoves as M


def _chain(p, bones, base, t, amp=.25, lag=.15, side=(1, 0, 0)):
    """Hanging/trailing chain: base direction plus a lagged sinusoidal sway."""
    base = V(*base).normalized()
    sd = V(*side)
    for i, b in enumerate(bones):
        a = math.sin(TAU * (t - lag * i)) * amp * (i + 1) / len(bones)
        p[b] = {'dir': (base + sd * a).normalized()}
    return p


def _orbit(p, bones, t, centre, radius, speed=1.0, bob=.05):
    """Floating props (drones, shards, cards) circle a centre; bones are hips-parented."""
    c = V(*centre)
    for i, b in enumerate(bones):
        a = TAU * (t * speed + i / len(bones))
        pos = c + V(math.cos(a) * radius, math.sin(a) * radius * .6, bob * math.sin(TAU * t * 2 + i))
        p[b] = {'dir': V(0, 0, 1), 'loc': pos}
    return p


# ---------------------------------------------------------------- COLT VESPER: gunslinger
def colt(rig):
    def guns(p, r_hand, r_aim, l_hand=None, l_aim=None):
        A.arm(p, 'R', r_hand, (-.6, .4, -.4), hand_dir=r_aim)
        p['weapon'] = {'dir': V(*r_aim), 'z': V(0, 0, 1)}
        if l_hand:
            A.arm(p, 'L', l_hand, (.6, .4, -.4), hand_dir=l_aim)
            p['weapon2'] = {'dir': V(*l_aim), 'z': V(0, 0, 1)}
        return p

    def coat(p, t, k=1.0):
        return _chain(p, ('cape1', 'cape2', 'cape3'), (0, .25 + .2 * k, -1), t, .18 * k)

    def stance(t):
        br = math.sin(TAU * t)
        p = A.torso(hip=(0, 0, -.06 + .005 * br), yaw=-15, lean=4, twist=10, look=12)
        A.legs(p, (.16, -.16, .10), (-.16, .14, .10), yaw_l=-10, yaw_r=30)
        # right gun levelled forward, left gun low and ready, as in the concept
        guns(p, (-.28, -.5, 1.38 + .01 * br), (0, -1, .02), (.3, -.22, 1.0), (.2, -.6, -.75))
        return coat(p, t)

    def arms(p, mode, t):
        if mode in ('run', 'carry'):
            sw = math.sin(TAU * t)
            guns(p, (-.3, -.2 - .1 * sw, 1.05), (0, -.7, -.7), (.3, -.1 + .1 * sw, 1.05), (0, -.7, -.7))
        elif mode in ('up', 'fall'):
            guns(p, (-.4, -.1, 1.3), (-.3, -.6, .5), (.4, -.1, 1.3), (.3, -.6, .5))
        elif mode == 'hit':
            guns(p, (-.35, .1, 1.1), (-.3, .5, -.6), (.35, .1, 1.1), (.3, .5, -.6))
        elif mode == 'kd':
            guns(p, (-.4, .2, .6), (-.4, .6, 0), (.4, .2, .6), (.4, .6, 0))
        elif mode == 'pick':
            guns(p, (-.25, -.3, .5), (0, -.5, -.8), (.25, -.3, .5), (0, -.5, -.8))
        elif mode == 'throw0':
            guns(p, (-.3, .25, 1.5), (0, .3, .9), (.35, -.2, 1.1), (0, -1, 0))
        elif mode == 'throw1':
            guns(p, (-.2, -.55, 1.3), (0, -1, -.1), (.35, -.2, 1.0), (0, -.7, -.6))
        elif mode == 'gather':
            guns(p, (-.2, -.2, .95), (0, -.3, -.9), (.2, -.2, .95), (0, -.3, -.9))
        elif mode in ('burst', 'asc', 'victory'):
            up = .02 * math.sin(TAU * t)
            if mode == 'victory':  # twirl the right gun, left thumb in the belt
                guns(p, (-.38, -.25, 1.25 + up), (math.cos(TAU * t * 2), -math.sin(TAU * t * 2), .1), (.2, -.1, 1.0), (0, -.3, -.9))
            else:
                guns(p, (-.45, -.25, 1.6 + up), (-.3, -.3, .9), (.45, -.25, 1.6 + up), (.3, -.3, .9))
        else:
            guns(p, (-.3, -.3, 1.15), (0, -1, -.2), (.3, -.25, 1.05), (0, -.8, -.6))

    def sway(p, t, k):
        coat(p, t, k)

    def shot(r_hand, r_aim, l_hand, l_aim, **kw):
        p = M.atk(**kw)
        guns(p, r_hand, r_aim, l_hand, l_aim)
        return coat(p, 0, 1.2)

    aim = (0, -1, .02)
    rec = (0, -.8, .6)  # recoil kick
    l1a = shot((-.2, -.62, 1.36), aim, (.3, -.2, 1.0), (.2, -.6, -.75), lean=6, twist=12)
    l1b = shot((-.2, -.5, 1.45), rec, (.3, -.2, 1.0), (.2, -.6, -.75), lean=2, twist=12)
    l2a = shot((-.28, -.3, 1.0), (0, -.6, -.8), (.15, -.62, 1.36), aim, lean=6, twist=-14)
    l2b = shot((-.28, -.3, 1.0), (0, -.6, -.8), (.15, -.5, 1.45), rec, lean=2, twist=-14)
    l3a = shot((-.16, -.6, 1.3), aim, (.1, -.6, 1.3), aim, lean=8, stride=.32)
    l3b = shot((-.16, -.5, 1.4), rec, (.1, -.5, 1.4), rec, lean=4, stride=.32)
    # Heavy: spinning pistol-whip into a point-blank double shot
    hv0 = shot((-.45, .2, 1.4), (-.6, .5, .4), (.4, -.1, 1.1), (0, -.7, -.6), lean=10, twist=70, hip=(0, 0, -.12))
    hv1 = shot((.1, -.6, 1.2), (.9, -.3, 0), (.4, -.1, 1.1), (0, -.7, -.6), lean=16, twist=-50, stride=.35, hip=(0, 0, -.14))
    hv2 = shot((-.12, -.62, 1.15), (0, -1, -.15), (.12, -.62, 1.15), (0, -1, -.15), lean=18, stride=.38, hip=(0, 0, -.16))
    # Special: fan the hammer, left palm slapping the right gun's hammer
    def fan(k):
        p = M.atk(lean=4, twist=20, stride=.28)
        guns(p, (-.18, -.58, 1.3), (0, -1, .03 + .08 * k), (-.1, -.42 + .08 * k, 1.36 + .05 * k), (-.9, .1, -.3))
        return coat(p, 0, 1)
    # AirAttack: twin guns pointed down
    ai0 = shot((-.2, -.35, 1.1), (0, -.5, -.85), (.2, -.35, 1.1), (0, -.5, -.85), lean=20, nod=20)
    ai1 = shot((-.2, -.3, 1.15), (0, -.3, -.6), (.2, -.3, 1.15), (0, -.3, -.6), lean=18, nod=20)
    # Guard: crouch, guns crossed in front of the face
    gd = shot((.05, -.35, 1.45), (.7, -.4, .6), (-.05, -.35, 1.45), (-.7, -.4, .6), lean=8, hip=(0, .05, -.14), stride=.18)
    idle0 = stance(0)
    C = dict(stance=stance, arms=arms, sway=sway, attacks={
        'Light1': [(0, idle0), (3, l1a), (5, l1b), (9, l1a)],
        'Light2': [(0, l1a), (3, l2a), (5, l2b), (9, l2a)],
        'Light3': [(0, l2a), (4, l3a), (6, l3b), (8, l3a), (10, l3b), (16, l3a)],
        'Heavy': [(0, idle0), (6, hv0), (11, hv1), (15, hv2), (18, shot((-.12, -.5, 1.25), rec, (.12, -.5, 1.25), rec, lean=12, stride=.38)), (26, hv2)],
        'Special': [(0, idle0), (4, fan(0)), (6, fan(1)), (8, fan(0)), (10, fan(1)), (12, fan(0)), (14, fan(1)), (22, fan(0))],
        'AirAttack': [(0, ai0), (4, ai1), (7, ai0), (10, ai1), (16, ai0)],
        'Guard': [(0, gd), (20, gd)],
    })
    return M.build(rig, Poser(rig), C)


# ---------------------------------------------------------------- AEGIS-9: heavy combat robot
def aegis(rig):
    def fists(p, r, l, re=(-.8, .3, -.3), le=(.8, .3, -.3)):
        A.arm(p, 'R', r, re, hand_dir=(0, -1, 0))
        A.arm(p, 'L', l, le, hand_dir=(0, -1, 0))
        return p

    def stance(t):
        br = math.sin(TAU * t)
        # wide, planted, fists low and out like the concept; a slow mechanical breathing bob
        p = A.torso(hip=(0, 0, -.08 + .008 * br), lean=6, look=0)
        A.legs(p, (.24, -.06, .10), (-.24, .08, .10), yaw_l=-12, yaw_r=12)
        return fists(p, (-.5, -.12, 1.0 + .01 * br), (.5, -.12, 1.0 + .01 * br))

    def arms(p, mode, t):
        sw = math.sin(TAU * t)
        if mode in ('run', 'carry'):
            fists(p, (-.42, -.25 * sw, 1.05), (.42, .25 * sw, 1.05))
        elif mode in ('up', 'fall'):
            fists(p, (-.55, -.1, 1.35), (.55, -.1, 1.35))
        elif mode == 'hit':
            fists(p, (-.45, .1, 1.15), (.45, .1, 1.15))
        elif mode == 'kd':
            fists(p, (-.6, .2, .6), (.6, .2, .6))
        elif mode == 'pick':
            fists(p, (-.3, -.35, .55), (.3, -.35, .55))
        elif mode == 'throw0':
            fists(p, (-.35, .3, 1.6), (.35, .3, 1.6))
        elif mode == 'throw1':
            fists(p, (-.2, -.65, 1.35), (.2, -.65, 1.35))
        elif mode == 'gather':
            fists(p, (-.2, -.3, 1.2), (.2, -.3, 1.2))
        elif mode == 'victory':  # one fist raised, chest-mounted core forward
            fists(p, (-.3, -.1, 1.95 + .02 * sw), (.5, -.15, 1.0))
        else:  # burst / asc
            fists(p, (-.7, -.1, 1.5 + .02 * sw), (.7, -.1, 1.5 + .02 * sw))

    def sway(p, t, k):
        pass

    def hit(r, l, **kw):
        p = M.atk(**kw)
        return fists(p, r, l)

    idle0 = stance(0)
    # Light: piston jab, cross, hook
    j0 = hit((-.4, -.2, 1.25), (.3, -.25, 1.3), lean=6, twist=-10, stride=.25)
    j1 = hit((-.4, -.2, 1.25), (.12, -.8, 1.35), lean=12, twist=-25, stride=.3)
    c1 = hit((-.12, -.82, 1.35), (.4, -.2, 1.25), lean=14, twist=28, stride=.32)
    h0 = hit((-.6, -.1, 1.3), (.4, -.2, 1.25), lean=10, twist=40, stride=.3)
    h1 = hit((.2, -.6, 1.35), (.4, -.15, 1.2), lean=14, twist=-40, stride=.34)
    # Heavy: double-fist ground slam (shockwave)
    s0 = hit((-.25, .05, 2.0), (.25, .05, 2.0), lean=-14, hip=(0, .05, -.02), stride=.2)
    s1 = hit((-.18, -.6, .45), (.18, -.6, .45), lean=38, hip=(0, -.05, -.3), stride=.38)
    # Special: chest core beam, arms braced wide
    b0 = hit((-.75, -.05, 1.3), (.75, -.05, 1.3), lean=-8, hip=(0, .05, -.12), stride=.3)
    # AirAttack: falling elbow drop
    a0 = hit((-.3, -.1, 1.6), (.3, -.1, 1.6), lean=-10, nod=10)
    a1 = hit((-.2, -.45, .9), (.2, -.45, .9), lean=35, nod=30)
    gd = hit((-.14, -.4, 1.5), (.14, -.4, 1.5), lean=10, hip=(0, .03, -.15), stride=.2)
    C = dict(stance=stance, arms=arms, sway=sway, attacks={
        'Light1': [(0, idle0), (4, j0), (7, j1), (13, j0)],
        'Light2': [(0, j1), (4, c1), (12, c1)],
        'Light3': [(0, c1), (5, h0), (9, h1), (18, h1)],
        'Heavy': [(0, idle0), (10, s0), (16, s1), (30, s1)],
        'Special': [(0, idle0), (8, b0), (30, b0), (36, idle0)],
        'AirAttack': [(0, a0), (6, a1), (16, a1)],
        'Guard': [(0, gd), (20, gd)],
    })
    return M.build(rig, Poser(rig), C)


# ---------------------------------------------------------------- HEX VOLT: tech specialist with drones
def hexvolt(rig):
    DR = ('artifact1', 'artifact2', 'artifact3')

    def hands(p, r, rd, l, ld):
        A.arm(p, 'R', r, (-.6, .4, -.4), hand_dir=rd)
        A.arm(p, 'L', l, (.6, .4, -.4), hand_dir=ld)
        return p

    def coat(p, t, k=1.0):
        return _chain(p, ('cape1', 'cape2', 'cape3'), (0, .2 + .2 * k, -1), t, .2 * k)

    def drones(p, t, mode='orbit'):
        if mode == 'orbit':
            return _orbit(p, DR, t, (0, .05, 1.95), .65, .5)
        if mode == 'strike':  # all three dive at the target in front
            for i, b in enumerate(DR):
                p[b] = {'dir': V(0, 0, 1), 'loc': V(-.3 + .3 * i, -1.4, 1.1 + .15 * (i % 2))}
            return p
        if mode == 'shield':
            for i, b in enumerate(DR):
                p[b] = {'dir': V(0, 0, 1), 'loc': V(-.45 + .45 * i, -.6, 1.35)}
            return p
        return p

    def stance(t):
        br = math.sin(TAU * t)
        p = A.torso(hip=(0, 0, -.04 + .005 * br), yaw=-10, lean=2, twist=8, look=-6)
        A.legs(p, (.17, -.1, .10), (-.17, .12, .10), yaw_l=-12, yaw_r=20)
        # right hand open toward the holo screen, left hand low at the belt, drones orbiting
        hands(p, (-.42, -.42, 1.42 + .01 * br), (-.5, -.8, .2), (.32, -.12, .98), (0, -.3, -.9))
        drones(p, t)
        return coat(p, t)

    def arms(p, mode, t):
        sw = math.sin(TAU * t)
        if mode in ('run', 'carry'):
            hands(p, (-.3, -.25 * sw, 1.0), (0, -.3, -.9), (.3, .25 * sw, 1.0), (0, -.3, -.9))
        elif mode in ('up', 'fall'):
            hands(p, (-.45, -.1, 1.4), (-.5, -.5, .5), (.45, -.1, 1.4), (.5, -.5, .5))
        elif mode == 'hit':
            hands(p, (-.35, .1, 1.15), (0, .5, -.7), (.35, .1, 1.15), (0, .5, -.7))
        elif mode == 'kd':
            hands(p, (-.45, .2, .6), (0, .5, -.5), (.45, .2, .6), (0, .5, -.5))
        elif mode == 'pick':
            hands(p, (-.25, -.3, .5), (0, -.5, -.8), (.25, -.3, .5), (0, -.5, -.8))
        elif mode in ('throw0', 'throw1'):
            y = .25 if mode == 'throw0' else -.55
            hands(p, (-.3, y, 1.45), (0, -1, 0), (.3, y, 1.45), (0, -1, 0))
        elif mode == 'victory':
            hands(p, (-.35, -.3, 1.75 + .02 * sw), (0, -.4, .9), (.35, -.1, 1.0), (0, -.3, -.9))
        else:
            hands(p, (-.55, -.3, 1.5 + .02 * sw), (-.6, -.6, .5), (.55, -.3, 1.5), (.6, -.6, .5))
        drones(p, t)

    def sway(p, t, k):
        coat(p, t, k)

    def cast(r, rd, l, ld, dr='orbit', t=0.0, **kw):
        p = M.atk(**kw)
        hands(p, r, rd, l, ld)
        drones(p, t, dr)
        return coat(p, 0, 1.2)

    idle0 = stance(0)
    fwd = (0, -1, 0)
    # Light: palm strike, back-hand, drone zap (drones line up in front)
    l1 = cast((-.15, -.75, 1.35), fwd, (.3, -.1, 1.0), (0, -.3, -.9), lean=12, twist=20, stride=.3)
    l2 = cast((-.3, -.1, 1.0), (0, -.3, -.9), (.15, -.75, 1.35), fwd, lean=12, twist=-20, stride=.3)
    l3 = cast((-.3, -.6, 1.5), (0, -1, .3), (.3, -.6, 1.5), (0, -1, .3), 'strike', lean=8, stride=.3)
    # Heavy: overload pulse, both palms down, drones slam
    hv0 = cast((-.25, -.2, 1.8), (0, -.3, 1), (.25, -.2, 1.8), (0, -.3, 1), lean=-8, hip=(0, 0, -.02))
    hv1 = cast((-.25, -.55, .7), (0, -.4, -.9), (.25, -.55, .7), (0, -.4, -.9), 'strike', lean=30, hip=(0, 0, -.28), stride=.36)
    # Special: drone swarm, right arm commanding forward
    sp = [(0, idle0)] + [(f, cast((-.2, -.8, 1.45), fwd, (.35, -.2, 1.1), (0, -.5, -.8), 'strike' if f >= 10 else 'orbit', f / 20, lean=10, twist=15, stride=.32)) for f in (6, 10, 16, 24)]
    ai0 = cast((-.3, -.35, 1.2), (0, -.4, -.9), (.3, -.35, 1.2), (0, -.4, -.9), 'strike', lean=22, nod=18)
    gd = cast((-.2, -.45, 1.4), fwd, (.2, -.45, 1.4), fwd, 'shield', lean=6, hip=(0, .04, -.12), stride=.2)
    C = dict(stance=stance, arms=arms, sway=sway, attacks={
        'Light1': [(0, idle0), (4, l1), (11, l1)],
        'Light2': [(0, l1), (4, l2), (11, l2)],
        'Light3': [(0, l2), (6, l3), (16, l3)],
        'Heavy': [(0, idle0), (10, hv0), (16, hv1), (28, hv1)],
        'Special': sp,
        'AirAttack': [(0, ai0), (14, ai0)],
        'Guard': [(0, gd), (20, gd)],
    })
    return M.build(rig, Poser(rig), C)


# ---------------------------------------------------------------- EMBERMAW: dragon warrior
def embermaw(rig):
    def claws(p, r, l, rd=(0, -1, -.3), ld=(0, -1, -.3)):
        A.arm(p, 'R', r, (-.7, .4, -.3), hand_dir=rd)
        A.arm(p, 'L', l, (.7, .4, -.3), hand_dir=ld)
        return p

    def wings(p, t, spread=0.0, beat=0.0):
        """spread 0 folded .. 1 fully open; beat adds a flap."""
        f = math.sin(TAU * t) * beat
        for s, k in (('L', 1), ('R', -1)):
            up = .35 + .6 * spread + .35 * f
            p[f'wing1.{s}'] = {'dir': V(k * (.4 + .6 * spread), .7 - .3 * spread, up).normalized()}
            p[f'wing2.{s}'] = {'dir': V(k * (.3 + .7 * spread), .5 - .2 * spread, up - .4 + .5 * f).normalized()}
        return p

    def tail(p, t, k=1.0):
        return _chain(p, ('tail1', 'tail2', 'tail3'), (0, 1, -.35), t, .3 * k, .2)

    def stance(t):
        br = math.sin(TAU * t)
        # hunched predator: chest forward, claws open and low, wings half open, tail swaying
        p = A.torso(hip=(0, 0, -.12 + .01 * br), yaw=10, lean=16 + 2 * br, twist=-8, look=-6)
        A.legs(p, (.22, -.18, .10), (-.22, .16, .10), yaw_l=-15, yaw_r=25)
        claws(p, (-.45, -.42, 1.25), (.48, -.2, 1.05))
        wings(p, t, .45, .08)
        return tail(p, t)

    def arms(p, mode, t):
        sw = math.sin(TAU * t)
        if mode in ('run', 'carry'):
            claws(p, (-.38, -.3 * sw, 1.05), (.38, .3 * sw, 1.05))
            wings(p, t, .2)
        elif mode in ('up', 'fall'):
            claws(p, (-.5, -.15, 1.3), (.5, -.15, 1.3))
            wings(p, t, 1, .6)
        elif mode == 'hit':
            claws(p, (-.4, .1, 1.15), (.4, .1, 1.15))
            wings(p, t, .1)
        elif mode == 'kd':
            claws(p, (-.55, .2, .6), (.55, .2, .6))
            wings(p, t, .8)
        elif mode == 'pick':
            claws(p, (-.3, -.35, .5), (.3, -.35, .5))
            wings(p, t, .3)
        elif mode == 'throw0':
            claws(p, (-.35, .3, 1.6), (.35, .3, 1.6))
            wings(p, t, .6)
        elif mode == 'throw1':
            claws(p, (-.2, -.65, 1.35), (.2, -.65, 1.35))
            wings(p, t, .9)
        elif mode == 'gather':
            claws(p, (-.25, -.25, 1.1), (.25, -.25, 1.1))
            wings(p, t, 0)
        else:  # burst / asc / victory: roar with wings wide
            claws(p, (-.65, -.2, 1.55 + .02 * sw), (.65, -.2, 1.55 + .02 * sw), (0, -.5, .8), (0, -.5, .8))
            wings(p, t, 1, .25)

    def sway(p, t, k):
        tail(p, t, k)

    def rake(r, l, spread=.45, beat=0.0, rd=(0, -1, -.3), ld=(0, -1, -.3), tl=1.2, **kw):
        p = M.atk(**kw)
        claws(p, r, l, rd, ld)
        wings(p, 0, spread, beat)
        return tail(p, 0, tl)

    idle0 = stance(0)
    # Light: right rake, left rake, rising double rake
    r0 = rake((-.55, .05, 1.7), (.45, -.2, 1.05), lean=8, twist=35, stride=.28)
    r1 = rake((.15, -.7, .95), (.45, -.2, 1.05), rd=(.6, -.6, -.5), lean=22, twist=-35, stride=.36)
    q0 = rake((-.4, -.25, 1.05), (.55, .05, 1.7), lean=8, twist=-35, stride=.28)
    q1 = rake((-.4, -.25, 1.05), (-.15, -.7, .95), ld=(-.6, -.6, -.5), lean=22, twist=35, stride=.36)
    u0 = rake((-.3, -.4, .7), (.3, -.4, .7), lean=28, hip=(0, 0, -.25), stride=.32)
    u1 = rake((-.3, -.55, 1.8), (.3, -.55, 1.8), rd=(0, -.4, .9), ld=(0, -.4, .9), spread=.9, beat=.3, lean=-6, hip=(0, 0, .02), stride=.34)
    # Heavy: tail sweep spin
    t0 = rake((-.5, -.1, 1.2), (.5, -.1, 1.2), lean=14, twist=60, hip=(0, 0, -.2), stride=.3, tl=2)
    t1 = rake((-.5, -.1, 1.2), (.5, -.1, 1.2), lean=14, twist=-80, hip=(0, 0, -.22), stride=.3, tl=-2)
    # Special: fire breath, head forward, wings flared back, claws braced
    fb = rake((-.45, -.1, 1.0), (.45, -.1, 1.0), spread=1, lean=26, nod=-14, hip=(0, .05, -.18), stride=.38)
    # AirAttack: dive with a wing beat and both claws down
    ai0 = rake((-.35, -.3, 1.4), (.35, -.3, 1.4), spread=1, beat=.6, lean=-4)
    ai1 = rake((-.3, -.55, .8), (.3, -.55, .8), spread=.8, lean=30, nod=20)
    # Guard: wings wrapped forward as a shield
    gd = M.atk(lean=10, hip=(0, .04, -.16), stride=.2)
    claws(gd, (-.2, -.35, 1.35), (.2, -.35, 1.35))
    for s, k in (('L', 1), ('R', -1)):
        gd[f'wing1.{s}'] = {'dir': V(k * .7, -.5, .5).normalized()}
        gd[f'wing2.{s}'] = {'dir': V(-k * .3, -.9, -.1).normalized()}
    tail(gd, 0, .5)
    C = dict(stance=stance, arms=arms, sway=sway, attacks={
        'Light1': [(0, idle0), (5, r0), (9, r1), (16, r1)],
        'Light2': [(0, r1), (5, q0), (9, q1), (16, q1)],
        'Light3': [(0, q1), (6, u0), (10, u1), (20, u1)],
        'Heavy': [(0, idle0), (8, t0), (14, t1), (26, t1)],
        'Special': [(0, idle0), (10, fb), (34, fb), (40, idle0)],
        'AirAttack': [(0, ai0), (6, ai1), (16, ai1)],
        'Guard': [(0, gd), (20, gd)],
    })
    return M.build(rig, Poser(rig), C)


# ---------------------------------------------------------------- NEXIS: nexus energy being
def nexis(rig):
    SH = ('artifact1', 'artifact2', 'artifact3')

    def hands(p, r, l, rd=(-.4, -.6, .3), ld=(.4, -.6, .3)):
        A.arm(p, 'R', r, (-.6, .4, -.5), hand_dir=rd)
        A.arm(p, 'L', l, (.6, .4, -.5), hand_dir=ld)
        return p

    def shards(p, t, mode='orbit'):
        if mode == 'orbit':
            return _orbit(p, SH, t, (0, 0, 1.35), .75, .35, .1)
        for i, b in enumerate(SH):  # fired: fan out ahead
            p[b] = {'dir': V(0, -1, 0), 'loc': V(-.5 + .5 * i, -1.5, 1.3 + .2 * (i % 2))}
        return p

    def stance(t):
        br = math.sin(TAU * t)
        # floating, arms open and flowing as in the concept, one leg trailing
        p = A.torso(hip=(0, 0, .02 * br), lean=-2, look=0, nod=4)
        A.legs(p, (.08, -.04, .08), (-.06, .1, .16), toe_l=-50, toe_r=-60)
        hands(p, (-.62, -.25, 1.3 + .04 * br), (.62, -.25, 1.35 - .04 * br))
        return shards(p, t)

    def arms(p, mode, t):
        sw = math.sin(TAU * t)
        if mode in ('run', 'carry'):  # glides: arms swept back
            hands(p, (-.45, .35, 1.1), (.45, .35, 1.1), (0, .7, -.3), (0, .7, -.3))
        elif mode in ('up', 'fall'):
            hands(p, (-.7, -.1, 1.5), (.7, -.1, 1.5))
        elif mode == 'hit':
            hands(p, (-.45, .15, 1.15), (.45, .15, 1.15))
        elif mode == 'kd':
            hands(p, (-.6, .2, .6), (.6, .2, .6))
        elif mode == 'pick':
            hands(p, (-.25, -.35, .6), (.25, -.35, .6))
        elif mode == 'throw0':
            hands(p, (-.35, .3, 1.6), (.35, .3, 1.6))
        elif mode == 'throw1':
            hands(p, (-.2, -.65, 1.35), (.2, -.65, 1.35), (0, -1, 0), (0, -1, 0))
        elif mode == 'gather':
            hands(p, (-.12, -.25, 1.4), (.12, -.25, 1.4), (0, -.3, .9), (0, -.3, .9))
        else:
            hands(p, (-.75, -.1, 1.7 + .03 * sw), (.75, -.1, 1.7 - .03 * sw), (-.5, -.3, .8), (.5, -.3, .8))
        shards(p, t)

    def sway(p, t, k):
        pass

    def cast(r, l, rd=(0, -1, 0), ld=(0, -1, 0), sh='orbit', t=0.0, **kw):
        p = M.atk(**kw)
        hands(p, r, l, rd, ld)
        return shards(p, t, sh)

    idle0 = stance(0)
    l1 = cast((-.2, -.75, 1.4), (.6, -.2, 1.3), lean=8, twist=20, stride=.25)
    l2 = cast((-.6, -.2, 1.3), (.2, -.75, 1.4), lean=8, twist=-20, stride=.25)
    l3a = cast((-.3, -.2, 1.8), (.3, -.2, 1.8), (0, -.3, 1), (0, -.3, 1), lean=-6)
    l3b = cast((-.25, -.7, 1.2), (.25, -.7, 1.2), (0, -1, -.3), (0, -1, -.3), 'fire', lean=14, stride=.3)
    # Heavy: singularity pulse, hands cupped at the core then thrown open
    hv0 = cast((-.12, -.3, 1.35), (.12, -.3, 1.35), (.5, -.5, 0), (-.5, -.5, 0), lean=12, hip=(0, 0, -.1))
    hv1 = cast((-.8, -.3, 1.45), (.8, -.3, 1.45), (-.6, -.5, .3), (.6, -.5, .3), lean=-10, hip=(0, 0, .06))
    sp0 = cast((-.15, -.8, 1.5), (.15, -.8, 1.5), lean=10, stride=.3)
    sp1 = cast((-.15, -.8, 1.5), (.15, -.8, 1.5), sh='fire', lean=10, stride=.3)
    ai0 = cast((-.3, -.4, 1.1), (.3, -.4, 1.1), (0, -.5, -.8), (0, -.5, -.8), 'fire', lean=24, nod=20)
    gd = cast((-.25, -.45, 1.5), (.25, -.45, 1.5), (-.3, -.9, .3), (.3, -.9, .3), lean=4, hip=(0, .03, -.06), stride=.15)
    C = dict(stance=stance, arms=arms, sway=sway, hover=.18, attacks={
        'Light1': [(0, idle0), (4, l1), (11, l1)],
        'Light2': [(0, l1), (4, l2), (11, l2)],
        'Light3': [(0, l2), (6, l3a), (10, l3b), (18, l3b)],
        'Heavy': [(0, idle0), (10, hv0), (16, hv1), (28, hv1)],
        'Special': [(0, idle0), (8, sp0), (12, sp1), (26, sp1)],
        'AirAttack': [(0, ai0), (14, ai0)],
        'Guard': [(0, gd), (20, gd)],
    })
    return M.build(rig, Poser(rig), C)


# ---------------------------------------------------------------- XYLAR VOSS: extraterrestrial hunter
def xylar(rig):
    def claws(p, r, l, rd=(0, -1, -.3), ld=(0, -.3, .9)):
        A.arm(p, 'R', r, (-.7, .4, -.3), hand_dir=rd)
        A.arm(p, 'L', l, (.7, .4, -.3), hand_dir=ld)
        p['artifact1'] = {'dir': V(0, 0, 1)}  # plasma orb rides the left hand
        return p

    def tail(p, t, k=1.0, base=(0, 1, -.2)):
        return _chain(p, ('tail1', 'tail2', 'tail3'), base, t, .35 * k, .2)

    def tendrils(p, t, k=1.0):
        return _chain(p, ('hair1', 'hair2'), (0, .6, -1), t, .2 * k, .2)

    def stance(t):
        br = math.sin(TAU * t)
        # stalking crouch: low hips, head forward, right claw low, left hand raised holding the orb
        p = A.torso(hip=(0, 0, -.16 + .008 * br), yaw=-8, lean=18, twist=6, look=6)
        A.legs(p, (.2, -.2, .10), (-.2, .18, .10), yaw_l=-20, yaw_r=25)
        claws(p, (-.45, -.3, 1.0), (.45, -.25, 1.6 + .02 * br))
        tendrils(p, t)
        return tail(p, t)

    def arms(p, mode, t):
        sw = math.sin(TAU * t)
        if mode in ('run', 'carry'):
            claws(p, (-.35, .3, .95), (.35, .3, .95), (0, .5, -.8), (0, .5, -.8))
        elif mode in ('up', 'fall'):
            claws(p, (-.55, -.15, 1.35), (.55, -.15, 1.35))
        elif mode == 'hit':
            claws(p, (-.4, .1, 1.15), (.4, .1, 1.15))
        elif mode == 'kd':
            claws(p, (-.55, .2, .6), (.55, .2, .6))
        elif mode == 'pick':
            claws(p, (-.3, -.35, .5), (.3, -.35, .5))
        elif mode == 'throw0':
            claws(p, (-.35, .3, 1.6), (.35, .3, 1.6))
        elif mode == 'throw1':
            claws(p, (-.2, -.65, 1.35), (.2, -.65, 1.35))
        elif mode == 'gather':
            claws(p, (-.2, -.3, 1.2), (.2, -.3, 1.2))
        else:
            claws(p, (-.5, -.2, 1.2), (.4, -.3, 1.85 + .03 * sw))

    def sway(p, t, k):
        tail(p, t, k)
        tendrils(p, t, k)

    def strike(r, l, rd=(0, -1, -.3), ld=(0, -.3, .9), tl=(0, 1, -.2), tk=1.2, **kw):
        p = M.atk(**kw)
        claws(p, r, l, rd, ld)
        tendrils(p, 0, 1.2)
        return tail(p, 0, tk, tl)

    idle0 = stance(0)
    l1 = strike((-.15, -.8, 1.2), (.45, -.2, 1.5), lean=24, twist=25, stride=.36, hip=(0, 0, -.16))
    l2 = strike((-.45, -.2, 1.0), (.15, -.8, 1.25), (0, -1, -.3), (-.5, -.8, 0), lean=24, twist=-25, stride=.36, hip=(0, 0, -.16))
    # Light3: tail stab over the shoulder
    l3 = strike((-.4, -.2, 1.1), (.4, -.2, 1.2), tl=(0, -.6, 1), tk=.2, lean=20, stride=.3, hip=(0, 0, -.2))
    # Heavy: pouncing double claw
    hv0 = strike((-.35, -.1, 1.7), (.35, -.1, 1.7), (0, -.5, .8), (0, -.5, .8), lean=-6, hip=(0, .05, -.25), stride=.25)
    hv1 = strike((-.25, -.85, .9), (.25, -.85, .9), (0, -.6, -.8), (0, -.6, -.8), lean=34, hip=(0, -.1, -.3), stride=.45)
    # Special: hurl the plasma orb from the left hand
    sp0 = strike((-.4, -.2, 1.1), (.45, .3, 1.7), lean=-4, twist=30, stride=.3)
    sp1 = strike((-.4, -.2, 1.1), (.2, -.8, 1.45), (0, -1, -.3), (0, -1, 0), lean=18, twist=-25, stride=.38)
    ai0 = strike((-.3, -.45, .9), (.3, -.45, .9), (0, -.5, -.8), (0, -.5, -.8), lean=30, nod=20)
    gd = strike((-.15, -.4, 1.45), (.15, -.4, 1.45), (.6, -.6, .4), (-.6, -.6, .4), tl=(.6, -.6, .3), tk=.2, lean=12, hip=(0, .04, -.2), stride=.2)
    C = dict(stance=stance, arms=arms, sway=sway, attacks={
        'Light1': [(0, idle0), (4, l1), (11, l1)],
        'Light2': [(0, l1), (4, l2), (11, l2)],
        'Light3': [(0, l2), (6, l3), (16, l3)],
        'Heavy': [(0, idle0), (8, hv0), (14, hv1), (26, hv1)],
        'Special': [(0, idle0), (8, sp0), (13, sp1), (24, sp1)],
        'AirAttack': [(0, ai0), (14, ai0)],
        'Guard': [(0, gd), (20, gd)],
    })
    return M.build(rig, Poser(rig), C)


BUILDERS = {'colt-vesper': colt, 'aegis-9': aegis, 'hex-volt': hexvolt, 'embermaw': embermaw,
            'nexis': nexis, 'xylar-voss': xylar}


def add_actions(rig, key):
    return BUILDERS[key](rig)
