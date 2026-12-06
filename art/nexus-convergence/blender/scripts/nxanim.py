"""Pose-building helpers shared by Nexus Convergence fighters (original code).

All positions are in character space (Blender: +Z up, fighter faces -Y, left = +X).
Legs and arms use two-bone IK targets; torso and head use aim directions.
"""
import math
from mathutils import Vector
from nxlib import V, ang_dir

UP = V(0, 0, 1)


def fwd(yaw):
    return ang_dir(yaw, 0)


def tilt(yaw, lean, side=0.0):
    """Up vector tilted forward by `lean` degrees (and sideways by `side`), for heading yaw."""
    f = fwd(yaw)
    r = V(-f.y, f.x, 0)  # character's left for this heading
    lr, sr = math.radians(lean), math.radians(side)
    return (UP * math.cos(lr) + f * math.sin(lr) + r * math.sin(sr)).normalized()


def torso(pose=None, hip=(0, 0, 0), yaw=0.0, lean=0.0, twist=0.0, side=0.0, look=0.0, nod=0.0, s=1.0):
    p = dict(pose or {})
    p['hips'] = {'dir': tilt(yaw, lean * .4, side * .5), 'z': fwd(yaw), 'loc': V(*hip) * s}
    p['spine'] = {'dir': tilt(yaw + twist * .4, lean * .8, side), 'z': fwd(yaw + twist * .4)}
    p['chest'] = {'dir': tilt(yaw + twist, lean, side), 'z': fwd(yaw + twist)}
    p['neck'] = {'dir': tilt(yaw + twist + look * .5, lean * .5 + nod * .5), 'z': fwd(yaw + twist + look * .5)}
    p['head'] = {'dir': tilt(yaw + twist + look, nod), 'z': fwd(yaw + twist + look)}
    return p


def legs(p, left, right, knee_l=None, knee_r=None, toe_l=-12, toe_r=-12, yaw_l=0, yaw_r=0, s=1.0):
    """left/right ankle targets (character space, unscaled meters)."""
    p['thigh.L'] = {'ik': V(*left) * s, 'pole': knee_l or ang_dir(yaw_l + 8, -10)}
    p['thigh.R'] = {'ik': V(*right) * s, 'pole': knee_r or ang_dir(yaw_r - 8, -10)}
    p['foot.L'] = {'dir': ang_dir(yaw_l + 6, toe_l)}
    p['foot.R'] = {'dir': ang_dir(yaw_r - 6, toe_r)}
    return p


def arm(p, side, hand, elbow=None, hand_dir=None, hand_z=None, s=1.0, shoulder=None):
    k = 1 if side == 'L' else -1
    p[f'upper_arm.{side}'] = {'ik': V(*hand) * s, 'pole': V(*elbow) if elbow else V(.6 * k, .6, -.4)}
    if hand_dir is not None:
        p[f'hand.{side}'] = {'dir': V(*hand_dir)}
        if hand_z is not None:
            p[f'hand.{side}']['z'] = V(*hand_z)
    if shoulder is not None:
        p[f'shoulder.{side}'] = {'dir': V(*shoulder)}
    return p


def stand_feet(width=.13, stagger=0.0, z=.10, bend=0.0):
    return (.11 + width - .13, -stagger, z), (-(.11 + width - .13), stagger, z)


def run_feet(t, stride=.34, lift=.2, width=.11, z=.10):
    """Ankle targets for a run cycle phase t in [0,1)."""
    out = []
    for ph, k in ((0.0, 1), (0.5, -1)):
        a = math.tau * (t + ph)
        y = -math.sin(a) * stride
        h = z + max(0.0, math.cos(a)) * lift + max(0.0, -math.sin(a)) * .04
        out.append((width * k, y, h))
    return out


def run_bob(t, amp=.035):
    return -abs(math.sin(math.tau * t)) * amp


def secondary(p, chain, base_dir, phase, amp=12.0, lag=.12):
    """Swinging chain (cape, hair) hanging along base_dir with lagged sinusoidal sway."""
    for i, bone in enumerate(chain):
        a = math.sin(math.tau * (phase - lag * i)) * amp * (i + 1) / len(chain)
        d = (V(*base_dir) + V(0, 0, 0)).normalized()
        sway = V(math.sin(math.radians(a)), 0, 0)
        p[bone] = {'dir': (d + sway).normalized()}
    return p
