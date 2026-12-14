"""Involute gear geometry and meshing math (pure Python, also used inside Blender)."""
import math

PRESSURE = math.radians(20)


def pitch_radius(teeth, module):
    return module * teeth / 2


def tip_radius(teeth, module):
    return pitch_radius(teeth, module) + module


def center_distance(teeth_a, teeth_b, module):
    """Distance between the axes of two meshing gears."""
    return module * (teeth_a + teeth_b) / 2


def outline(teeth, module, steps=8):
    """Closed involute tooth outline [(x, y)], one tooth centred on angle 0 (from scenes/gears.py)."""
    pitch = pitch_radius(teeth, module)
    base = pitch * math.cos(PRESSURE)
    tip, root = pitch + module, pitch - 1.25 * module
    inv = lambda a: math.tan(a) - a

    def half_angle(r):
        a = math.acos(min(1, base / r))
        return math.pi / (2 * teeth) * 0.96 + inv(PRESSURE) - inv(a)

    start = max(base, root)
    flank = [(start + (tip - start) * i / steps) for i in range(steps + 1)]
    pts = []
    for t in range(teeth):
        mid = 2 * math.pi * t / teeth
        pts.append((root, mid - half_angle(start)))
        pts += [(r, mid - half_angle(r)) for r in flank]
        pts += [(r, mid + half_angle(r)) for r in reversed(flank)]
        pts.append((root, mid + half_angle(start)))
    return [(r * math.cos(a), r * math.sin(a)) for r, a in pts]


def circle(x, y, r, n=64):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def holes(teeth, module, bore):
    """Lightening holes for big gears (same look as scenes/gears.py)."""
    pitch = pitch_radius(teeth, module)
    out = []
    if teeth > 24:
        hole_r = pitch * 0.2
        ring = pitch * 0.56
        if ring - hole_r > bore * 1.4:
            out = [circle(ring * math.cos(a), ring * math.sin(a), hole_r)
                   for a in (2 * math.pi * k / 6 for k in range(6))]
    return out


def follower_angle(driver_angle, teeth_driver, teeth_follower, phi):
    """Angle of a follower gear that meshes with a driver.

    Both gears have a tooth centred on local angle 0 and spin about their own axis.
    phi is the direction (radians, in the gears' plane) from the driver's centre to the
    follower's centre. A driver tooth at the contact point always faces a follower gap,
    and the follower turns teeth_driver/teeth_follower times as fast, the other way.
    """
    return (phi + math.pi - math.pi / teeth_follower
            + (teeth_driver / teeth_follower) * (phi - driver_angle))


def tooth_phase(angle_of_point, gear_angle, teeth):
    """Fraction of a tooth pitch (0 = tooth centre, 0.5 = gap centre) at a direction."""
    return ((angle_of_point - gear_angle) * teeth / (2 * math.pi)) % 1.0
