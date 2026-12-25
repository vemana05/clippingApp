"""render settings, glow and colour grade shared by every shot"""
import bpy
def setup(w=1080, h=1920, samples=48, exposure=0, blur=True):
    s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100; s.render.fps = 30
    e = s.eevee; e.taa_render_samples = samples; e.use_raytracing = True; e.use_shadows = True; e.shadow_pool_size = '1024'; e.shadow_ray_count = 2; e.shadow_step_count = 6
    e.volumetric_tile_size = '4'; e.volumetric_samples = 64; e.volumetric_end = 80; e.motion_blur_steps = 2
    s.render.use_motion_blur = blur; s.render.motion_blur_shutter = .45
    s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'
    return s
