"""Small helpers that run inside Blender: the graphics card, and clean pictures without background."""
import os
import bpy


def use_gpu(scene):
    """the best graphics card way this computer has; without one, or with S2M_DEVICE=CPU, the processor does it (slow, but it works)"""
    pr = bpy.context.preferences.addons["cycles"].preferences
    for kind in () if os.environ.get("S2M_DEVICE", "").upper() == "CPU" else ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            pr.compute_device_type = kind
            pr.get_devices()
        except (TypeError, RuntimeError):
            continue
        if any(d.type == kind for d in pr.devices):
            for d in pr.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            print("device", kind, [d.name for d in pr.devices if d.use], flush=True)
            return True
    scene.cycles.device = "CPU"
    print("device CPU: the processor makes the pictures, this will take long", flush=True)
    return False


def no_background(scene):
    """transparent film. The noise filter of Cycles cleans only the colours, so the cover (alpha) gets its own one: otherwise soft edges are grainy."""
    r = scene.render
    r.film_transparent = True
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.compression = "PNG", "RGBA", 15
    t = bpy.data.node_groups.new("clear", "CompositorNodeTree")
    t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layer, clean, join, out = (t.nodes.new(n) for n in ("CompositorNodeRLayers", "CompositorNodeDenoise", "CompositorNodeSetAlpha", "NodeGroupOutput"))
    layer.scene = scene
    for s in join.inputs:
        if s.name == "Type":
            s.default_value = "Replace Alpha"
    t.links.new(layer.outputs["Alpha"], clean.inputs["Image"])
    t.links.new(layer.outputs["Image"], join.inputs["Image"])
    t.links.new(clean.outputs[0], join.inputs["Alpha"])
    t.links.new(join.outputs[0], out.inputs[0])
    scene.compositing_node_group = t
    r.use_compositing = True
    if scene.cycles.device == "CPU":
        r.compositor_device = "CPU"                                  # without a graphics card this step must not look for one either: Blender would crash
