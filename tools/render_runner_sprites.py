"""Render a CC0 animated character's actions to transparent side-view PNG frames for bot/bg_gags.py.
Model: "Animated Human" by Quaternius (CC0 1.0), https://opengameart.org/content/animated-human-low-poly
Run once on a PC with Blender (frames are committed to media/toons/<name>/):
  blender -b --disable-autoexec "Animated Human.blend" --python tools/render_runner_sprites.py -- OUT_DIR Run:run Death:fall
"""
import sys, math, os
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
out_dir, jobs = argv[0], [a.split(":") for a in argv[1:]]
sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.data.objects if o.type == "MESH")

# the .blend expects its textures next to it; they ship in Textures/
for im in bpy.data.images:
    if im.filepath.startswith("//") and not os.path.exists(bpy.path.abspath(im.filepath)):
        alt = bpy.path.abspath("//Textures/" + os.path.basename(im.filepath[2:]))
        if os.path.exists(alt):
            im.filepath = alt
            im.reload()

# render setup: transparent EEVEE, 512x512
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = 1600
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"
w = sc.world or bpy.data.worlds.new("W")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.75, 0.8, 0.9, 1)
bg.inputs[1].default_value = 0.9
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(o)
def light(name, rot, energy):
    l = bpy.data.lights.new(name, "SUN"); l.energy = energy
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.rotation_euler = rot
light("key", (math.radians(50), math.radians(-20), math.radians(40)), 3.5)
light("rim", (math.radians(60), 0, math.radians(200)), 2.0)

# bounding height of the mesh in rest pose to frame the camera
h = max((mesh.matrix_world @ v.co).z for v in mesh.data.vertices) - min((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)
cam_d = bpy.data.cameras.new("cam"); cam_d.type = "ORTHO"; cam_d.ortho_scale = h * 2.4
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (h * 4, 0, h * 0.5)
cam.rotation_euler = (math.radians(90), 0, math.radians(90))   # looks along -X: side view

for act_name, tag in jobs:
    act = bpy.data.actions[act_name]
    arm.animation_data_create()
    arm.animation_data.action = act
    try:
        slot = act.slots[0] if hasattr(act, "slots") and len(act.slots) else None
        if slot is not None:
            arm.animation_data.action_slot = slot
    except Exception:
        pass
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    os.makedirs(os.path.join(out_dir, tag), exist_ok=True)
    for i, f in enumerate(range(f0, f1)):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out_dir, tag, f"{i:03d}.png")
        bpy.ops.render.render(write_still=True)
    print("RENDERED", tag, f0, f1)
