"""Materials built from a style pack."""
import bpy


def linear(hex_color):
    h = hex_color.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def luminance(hex_color):
    r, g, b = linear(hex_color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _principled(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    return mat, mat.node_tree.nodes["Principled BSDF"]


def plastic(name, hex_color, style, rough=None, coat=None):
    mat, bsdf = _principled(name)
    m = style["materials"]
    bsdf.inputs["Base Color"].default_value = (*linear(hex_color), 1)
    bsdf.inputs["Roughness"].default_value = m["plastic_roughness"] if rough is None else rough
    bsdf.inputs["Coat Weight"].default_value = m["coat"] if coat is None else coat
    bsdf.inputs["Coat Roughness"].default_value = 0.12
    bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def metal(name, hex_color, style):
    mat, bsdf = _principled(name)
    bsdf.inputs["Base Color"].default_value = (*linear(hex_color), 1)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = style["materials"]["metal_roughness"]
    return mat


def part_material(name, hex_color, style, kind):
    if kind == "metal":
        return metal(name, hex_color, style)
    if kind == "housing":
        return plastic(name, hex_color, style, rough=style["materials"]["housing_roughness"], coat=0.05)
    return plastic(name, hex_color, style)


def set_glow(mat, hex_color, level):
    """Highlight pulse: the part lights up in its own colour (or hex_color if given)."""
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        return
    if hex_color:
        bsdf.inputs["Emission Color"].default_value = (*linear(hex_color), 1)
        strength = 0.5
    else:
        base = bsdf.inputs["Base Color"].default_value
        bsdf.inputs["Emission Color"].default_value = (*base[:3], 1)
        strength = 0.6
    bsdf.inputs["Emission Strength"].default_value = strength * level


def emissive(name, hex_color, strength=1.0, flat_alpha=1.0):
    """Unlit colour for text, plates and lines. Fades with the object's colour alpha."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*linear(hex_color), 1)
    emit.inputs["Strength"].default_value = strength
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = flat_alpha
    nt.links.new(info.outputs["Alpha"], mul.inputs[0])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs[0], mix.inputs["Fac"])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(emit.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    mat.use_transparency_overlap = False
    return mat


def backdrop(style, spacing=0.5):
    """Matte backdrop; the paper style adds a faint blueprint grid."""
    pal = style["palette"]
    mat = bpy.data.materials.new("backdrop")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = style["backdrop"]["roughness"]
    base = (*linear(pal["backdrop"]), 1)
    if not style["backdrop"].get("grid"):
        bsdf.inputs["Base Color"].default_value = base
        return mat
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])  # world space: grid size independent of plane scale
    lines = []
    for axis in ("X", "Z"):
        scaled = nt.nodes.new("ShaderNodeMath"); scaled.operation = "MULTIPLY"; scaled.inputs[1].default_value = 1.0 / spacing
        nt.links.new(sep.outputs[axis], scaled.inputs[0])
        frac = nt.nodes.new("ShaderNodeMath"); frac.operation = "PINGPONG"; frac.inputs[1].default_value = 0.5
        nt.links.new(scaled.outputs[0], frac.inputs[0])
        edge = nt.nodes.new("ShaderNodeMath"); edge.operation = "LESS_THAN"; edge.inputs[1].default_value = 0.025
        nt.links.new(frac.outputs[0], edge.inputs[0])
        lines.append(edge)
    both = nt.nodes.new("ShaderNodeMath"); both.operation = "MAXIMUM"
    nt.links.new(lines[0].outputs[0], both.inputs[0])
    nt.links.new(lines[1].outputs[0], both.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.0
    fac = nt.nodes.new("ShaderNodeMath"); fac.operation = "MULTIPLY"; fac.inputs[1].default_value = 0.35
    nt.links.new(both.outputs[0], fac.inputs[0])
    nt.links.new(fac.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = base
    mix.inputs["B"].default_value = (*linear(pal.get("grid", pal["primary"])), 1)
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat
