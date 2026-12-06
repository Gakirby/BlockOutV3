# -*- coding: utf-8 -*-
"""
NewMap_Test2 全新重做版 —— 严格对齐用户俯视红箭头动线 + 生化危机 4 线性箱庭古堡风格 + 低亮度克制布光：

  1. NewBuild_01_EntryDetour :
       入口断桥远景引桥(向南略延展望山顶剪影) + 沿现有桥下白块(CornerPivot28/29/27/22)
       向右下方顺畅绕行 → 贴右侧外崖爬升至广场右门(X=-20, Y=-48)进入广场。
  2. NewBuild_02_PlazaCombat1 :
       保持现有 40m×43m 完整广场尺寸不动，绝不围内墙！
       直接以整座广场作为「战斗 1」场地（中央残破喷泉碑 + 柱/矮墙/货箱/炸药桶/5名敌人），
       广场左墙偏北(X=+20, Y=-33.8)开侧殿入口大门。
  3. NewBuild_03_RE4_WestWing :
       大三角第一边（广场左门 → 向正左 +X 深入）：
       暗沉古堡门厅与掩体柱廊（绝不无遮挡直面对射）→ 无跳跃巨型推箱子机关室（含隐藏奖励高台宝箱）→ 左翼转角储藏室。
  4. NewBuild_04_RE4_Combat2 :
       大三角第二边（左翼转角 → 向正北 +Y 推进）：
       RE4 经典红衣教徒式掩体窄廊 → RE4 水厅/大礼堂式双层柱廊古堡箱庭「侧殿战斗 2」
       （下层掩体对枪 + 对称侧梯 + 二层 U 型回廊压制 + 5 名敌人 + 炸药桶）。
  5. NewBuild_05_RE4_ReturnCallback :
       大三角第三边（左上角二层 Z=+16.0m → 斜向东南回程）：
       高架古堡内廊 → 紧邻 Boss 桥的「三连拱窗 Callback 观桥阁楼」（提前望见 Boss 大桥与主堡）
       → 无缝汇入广场北墙顶现有高架长廊 (Z=+16.0m)。
  6. NewBuild_06_NorthGalleryDrop :
       完善广场北墙顶现有长廊 (X∈[-20,+20], Y∈[-25.8,-21.0], Z=+16.0m)，
       在长廊右侧(-X 端, X∈[-15.5,-10.5])南墙开设跳落缺口 + 单向缓冲檐台，
       玩家直接跳落回广场 → 面向正北 Boss 大门直冲 Boss 仪式大桥！

所有光源严格克制（PointLight intensity 仅 120~260），突出古堡暗调与自然窗光剪影。
"""
import json
import math
import os
import traceback
from collections import defaultdict

import unreal

LEVEL_PATH = "/Game/ThirdPerson/NewMap_Test2"
REPORT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "newmap_test2_build_report.json")

MAT_PATHS = {f"Grid{i}": f"/Game/Claire/M_PrototypeGrid{i}" for i in range(1, 12)}
MESH_PATHS = {
    "cube": "/Engine/BasicShapes/Cube.Cube",
    "cylinder": "/Engine/BasicShapes/Cylinder.Cylinder",
    "cone": "/Engine/BasicShapes/Cone.Cone",
}
BP_PATHS = {
    "enemy": "/Game/Claire/BP_EnemyPrototype_Cylinder",
    "destructible_cube": "/Game/ThirdPerson/Blueprints/BP_DestructibleCube",
    "destructible_door": "/Game/ThirdPerson/Blueprints/BP_DestructibleDoor",
    "ladder": "/Game/ThirdPerson/Blueprints/BP_Ladder",
    "push_box": "/Game/ThirdPerson/Blueprints/BP_PushBox",
}
FONT_PATH = "/Game/Claire/F_NotoSansSC_TextRender"


def log(msg):
    print("[RE4_BUILD] " + str(msg))


class Builder:
    def __init__(self):
        self.eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.mats = {}
        self.meshes = {}
        self.bps = {}
        self.font = unreal.load_asset(FONT_PATH)
        self.stats = defaultdict(int)
        self.spawned = []

        for k, p in MAT_PATHS.items():
            m = unreal.load_asset(p)
            if not m:
                raise RuntimeError(f"Missing material: {p}")
            self.mats[k] = m
        for k, p in MESH_PATHS.items():
            sm = unreal.load_asset(p)
            if not sm:
                raise RuntimeError(f"Missing mesh: {p}")
            self.meshes[k] = sm
        for k, p in BP_PATHS.items():
            bp = unreal.load_asset(p)
            if bp and hasattr(bp, "generated_class"):
                cls = bp.generated_class()
                if cls:
                    self.bps[k] = cls

    def box(self, folder, label, x0, x1, y0, y1, z0, z1, mat="Grid4", shape="cube", rot=(0.0, 0.0, 0.0), no_collision=False):
        cx = (x0 + x1) * 50.0
        cy = (y0 + y1) * 50.0
        cz = (z0 + z1) * 50.0
        sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        if sx < 1e-4 or sy < 1e-4 or sz < 1e-4:
            return None
        a = self.eas.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(cx, cy, cz),
            unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]),
        )
        smc = a.static_mesh_component
        smc.set_static_mesh(self.meshes[shape])
        smc.set_material(0, self.mats[mat])
        a.set_actor_scale3d(unreal.Vector(sx, sy, sz))
        if no_collision:
            smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            smc.set_collision_profile_name("NoCollision")
        a.set_actor_label(label)
        a.set_folder_path(unreal.Name(folder))
        self.stats[folder] += 1
        self.spawned.append(a)
        return a

    def ramp_x(self, folder, label, x0, x1, y0, y1, z_at_x0, z_at_x1, thickness=0.35, mat="Grid10"):
        if x0 > x1:
            x0, x1, z_at_x0, z_at_x1 = x1, x0, z_at_x1, z_at_x0
        dx = x1 - x0
        dz = z_at_x1 - z_at_x0
        length = math.hypot(dx, dz)
        angle_deg = math.degrees(math.atan2(dz, dx))
        rad = math.radians(abs(angle_deg))
        cx = (x0 + x1) * 50.0
        cy = (y0 + y1) * 50.0
        cz = ((z_at_x0 + z_at_x1) * 0.5 - thickness * 0.5 * math.cos(rad)) * 100.0
        rot_pitch = angle_deg
        test_v = unreal.Rotator(pitch=rot_pitch, yaw=0.0, roll=0.0).get_forward_vector()
        if (dz > 0 and test_v.z < 0) or (dz < 0 and test_v.z > 0):
            rot_pitch = -rot_pitch
        a = self.eas.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(cx, cy, cz),
            unreal.Rotator(pitch=rot_pitch, yaw=0.0, roll=0.0),
        )
        smc = a.static_mesh_component
        smc.set_static_mesh(self.meshes["cube"])
        smc.set_material(0, self.mats[mat])
        a.set_actor_scale3d(unreal.Vector(length + 0.18, abs(y1 - y0), thickness))
        a.set_actor_label(label)
        a.set_folder_path(unreal.Name(folder))
        self.stats[folder] += 1
        self.spawned.append(a)
        return a

    def ramp_y(self, folder, label, x0, x1, y0, y1, z_at_y0, z_at_y1, thickness=0.35, mat="Grid10"):
        if y0 > y1:
            y0, y1, z_at_y0, z_at_y1 = y1, y0, z_at_y1, z_at_y0
        dy = y1 - y0
        dz = z_at_y1 - z_at_y0
        length = math.hypot(dy, dz)
        angle_deg = math.degrees(math.atan2(dz, dy))
        rad = math.radians(abs(angle_deg))
        cx = (x0 + x1) * 50.0
        cy = (y0 + y1) * 50.0
        cz = ((z_at_y0 + z_at_y1) * 0.5 - thickness * 0.5 * math.cos(rad)) * 100.0
        rot_roll = -angle_deg
        test_v = unreal.Rotator(pitch=0.0, yaw=0.0, roll=rot_roll).get_right_vector()
        if (dz > 0 and test_v.z < 0) or (dz < 0 and test_v.z > 0):
            rot_roll = -rot_roll
        a = self.eas.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(cx, cy, cz),
            unreal.Rotator(pitch=0.0, yaw=0.0, roll=rot_roll),
        )
        smc = a.static_mesh_component
        smc.set_static_mesh(self.meshes["cube"])
        smc.set_material(0, self.mats[mat])
        a.set_actor_scale3d(unreal.Vector(abs(x1 - x0), length + 0.18, thickness))
        a.set_actor_label(label)
        a.set_folder_path(unreal.Name(folder))
        self.stats[folder] += 1
        self.spawned.append(a)
        return a

    def arch_y(self, folder, prefix, cx, y, z0, clear_w, clear_h, depth=0.85, mat="Grid7"):
        hw, pw = clear_w * 0.5, 0.6
        self.box(folder, f"{prefix}_柱L", cx + hw, cx + hw + pw, y - depth * 0.5, y + depth * 0.5, z0, z0 + clear_h, mat=mat)
        self.box(folder, f"{prefix}_柱R", cx - hw - pw, cx - hw, y - depth * 0.5, y + depth * 0.5, z0, z0 + clear_h, mat=mat)
        self.box(folder, f"{prefix}_梁0", cx - hw - pw, cx + hw + pw, y - depth * 0.55, y + depth * 0.55, z0 + clear_h, z0 + clear_h + 0.48, mat=mat)
        self.box(folder, f"{prefix}_梁1", cx - hw - pw * 0.4, cx + hw + pw * 0.4, y - depth * 0.45, y + depth * 0.45, z0 + clear_h + 0.48, z0 + clear_h + 0.85, mat=mat)

    def arch_x(self, folder, prefix, x, cy, z0, clear_w, clear_h, depth=0.85, mat="Grid7"):
        hw, pw = clear_w * 0.5, 0.6
        self.box(folder, f"{prefix}_柱S", x - depth * 0.5, x + depth * 0.5, cy - hw - pw, cy - hw, z0, z0 + clear_h, mat=mat)
        self.box(folder, f"{prefix}_柱N", x - depth * 0.5, x + depth * 0.5, cy + hw, cy + hw + pw, z0, z0 + clear_h, mat=mat)
        self.box(folder, f"{prefix}_梁0", x - depth * 0.55, x + depth * 0.55, cy - hw - pw, cy + hw + pw, z0 + clear_h, z0 + clear_h + 0.48, mat=mat)
        self.box(folder, f"{prefix}_梁1", x - depth * 0.45, x + depth * 0.45, cy - hw - pw * 0.4, cy + hw + pw * 0.4, z0 + clear_h + 0.48, z0 + clear_h + 0.85, mat=mat)

    def dim_brazier(self, folder, label, x, y, z0, intensity=180.0, radius=750.0):
        """RE4 低亮度克制火盆：显式使用 Lumens 单位 (120~220 lm ≈ 真实微弱火把)，绝不照爆白墙。"""
        self.box(folder, f"{label}_座", x - 0.4, x + 0.4, y - 0.4, y + 0.4, z0, z0 + 0.72, mat="Grid4")
        self.box(folder, f"{label}_盆", x - 0.48, x + 0.48, y - 0.48, y + 0.48, z0 + 0.72, z0 + 0.98, mat="Grid1", shape="cylinder")
        self.box(folder, f"{label}_焰", x - 0.28, x + 0.28, y - 0.28, y + 0.28, z0 + 0.98, z0 + 1.48, mat="Grid2", shape="cone")
        if intensity > 0:
            pl = self.eas.spawn_actor_from_class(
                unreal.PointLight,
                unreal.Vector(x * 100.0, y * 100.0, (z0 + 1.8) * 100.0),
                unreal.Rotator(0.0, 0.0, 0.0),
            )
            if pl:
                lc = pl.point_light_component
                lc.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
                lc.set_intensity(intensity)
                lc.set_light_color(unreal.LinearColor(1.0, 0.52, 0.20, 1.0))
                lc.set_editor_property("attenuation_radius", radius)
                pl.set_actor_label(f"{label}_弱光")
                pl.set_folder_path(unreal.Name(folder))
                self.stats[folder] += 1
                self.spawned.append(pl)

    def bonfire(self, folder, prefix, cx, cy, z0, light_lm=220.0):
        """大型核心篝火交互点（石阶台基 + 亮黄交互座 + 圆形火盆 + 深棕交叉柴木 + 橙黄双层焰芯 + 弱暖光）。"""
        self.box(folder, f"{prefix}_外石台", cx - 1.8, cx + 1.8, cy - 1.8, cy + 1.8, z0, z0 + 0.22, mat="Grid4")
        self.box(folder, f"{prefix}_底座", cx - 1.1, cx + 1.1, cy - 1.1, cy + 1.1, z0 + 0.22, z0 + 0.58, mat="Grid1")
        self.box(folder, f"{prefix}_火盆", cx - 0.775, cx + 0.775, cy - 0.775, cy + 0.775, z0 + 0.58, z0 + 1.00, mat="Grid4", shape="cylinder")
        self.box(folder, f"{prefix}_炭床", cx - 0.66, cx + 0.66, cy - 0.66, cy + 0.66, z0 + 0.96, z0 + 1.08, mat="Grid1", shape="cylinder")
        self.box(folder, f"{prefix}_柴木A", cx - 0.11, cx + 0.11, cy - 0.625, cy + 0.625, z0 + 0.98, z0 + 1.20, mat="Grid5", shape="cylinder", rot=(0.0, 25.0, 72.0))
        self.box(folder, f"{prefix}_柴木B", cx - 0.11, cx + 0.11, cy - 0.625, cy + 0.625, z0 + 0.98, z0 + 1.20, mat="Grid5", shape="cylinder", rot=(0.0, -35.0, -72.0))
        self.box(folder, f"{prefix}_外焰", cx - 0.575, cx + 0.575, cy - 0.575, cy + 0.575, z0 + 1.02, z0 + 2.57, mat="Grid2", shape="cone")
        self.box(folder, f"{prefix}_内焰", cx - 0.325, cx + 0.325, cy - 0.325, cy + 0.325, z0 + 1.08, z0 + 2.13, mat="Grid1", shape="cone")
        pl = self.eas.spawn_actor_from_class(
            unreal.PointLight,
            unreal.Vector(cx * 100.0, cy * 100.0, (z0 + 2.3) * 100.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        if pl:
            lc = pl.point_light_component
            lc.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
            lc.set_intensity(light_lm)
            lc.set_light_color(unreal.LinearColor(1.0, 0.52, 0.18, 1.0))
            lc.set_editor_property("attenuation_radius", 950.0)
            pl.set_actor_label(f"{prefix}_弱光")
            pl.set_folder_path(unreal.Name(folder))
            self.stats[folder] += 1
            self.spawned.append(pl)

    def barrel(self, folder, label, x, y, z0):
        self.box(folder, f"{label}_桶", x - 0.36, x + 0.36, y - 0.36, y + 0.36, z0, z0 + 1.15, mat="Grid2", shape="cylinder")
        self.box(folder, f"{label}_环", x - 0.39, x + 0.39, y - 0.39, y + 0.39, z0 + 1.04, z0 + 1.16, mat="Grid2", shape="cylinder")

    def chest(self, folder, label, x, y, z0):
        self.box(folder, f"{label}_底", x - 0.7, x + 0.7, y - 0.5, y + 0.5, z0, z0 + 0.18, mat="Grid4")
        self.box(folder, f"{label}_箱", x - 0.55, x + 0.55, y - 0.38, y + 0.38, z0 + 0.18, z0 + 0.85, mat="Grid1")
        self.box(folder, f"{label}_盖", x - 0.59, x + 0.59, y - 0.42, y + 0.42, z0 + 0.85, z0 + 1.06, mat="Grid2")

    def enemy(self, folder, label, x, y, z0, yaw=0.0):
        cls = self.bps.get("enemy")
        if cls:
            a = self.eas.spawn_actor_from_class(
                cls,
                unreal.Vector(x * 100.0, y * 100.0, (z0 + 1.0) * 100.0),
                unreal.Rotator(0.0, yaw, 0.0),
            )
            if a:
                a.set_actor_label(label)
                a.set_folder_path(unreal.Name(folder))
                self.stats[folder] += 1
                self.spawned.append(a)
                return a
        return self.box(folder, label, x - 0.35, x + 0.35, y - 0.35, y + 0.35, z0, z0 + 2.0, mat="Grid3", shape="cylinder")

    def destructible_cube(self, folder, label, x, y, z0, scale=1.25):
        cls = self.bps.get("destructible_cube")
        if cls:
            a = self.eas.spawn_actor_from_class(
                cls,
                unreal.Vector(x * 100.0, y * 100.0, z0 * 100.0),
                unreal.Rotator(0.0, 0.0, 0.0),
            )
            if a:
                a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
                a.set_actor_label(label)
                a.set_folder_path(unreal.Name(folder))
                self.stats[folder] += 1
                self.spawned.append(a)
                return a
        return self.box(folder, label, x - 0.6, x + 0.6, y - 0.6, y + 0.6, z0, z0 + 1.25, mat="Grid5")

    def destructible_door(self, folder, label, x, y, z0, yaw=0.0):
        cls = self.bps.get("destructible_door")
        if cls:
            a = self.eas.spawn_actor_from_class(
                cls,
                unreal.Vector(x * 100.0, y * 100.0, (z0 + 1.75) * 100.0),
                unreal.Rotator(0.0, yaw, 0.0),
            )
            if a:
                a.set_actor_label(label)
                a.set_folder_path(unreal.Name(folder))
                self.stats[folder] += 1
                self.spawned.append(a)
                return a
        return None

    def push_box(self, folder, label, x, y, z_floor):
        cls = self.bps.get("push_box")
        if cls:
            a = self.eas.spawn_actor_from_class(
                cls,
                unreal.Vector(x * 100.0, y * 100.0, z_floor * 100.0 + 101.0),
                unreal.Rotator(0.0, 0.0, 0.0),
            )
            if a:
                a.set_actor_label(label)
                a.set_folder_path(unreal.Name(folder))
                self.stats[folder] += 1
                self.spawned.append(a)
                return a
        return self.box(folder, label, x - 1.0, x + 1.0, y - 1.0, y + 1.0, z_floor, z_floor + 2.0, mat="Grid1")

    def turret(self, folder, prefix, cx, cy, z_base, z_top, diam, spire_h, mat_body="Grid4", mat_spire="Grid4"):
        """古堡圆柱角塔：塔身 + 顶部外挑环台 + 8 块环绕垛口 + 高耸锥形尖顶。"""
        r = diam * 0.5
        self.box(folder, f"{prefix}_塔身", cx - r, cx + r, cy - r, cy + r, z_base, z_top, mat=mat_body, shape="cylinder")
        # 顶冠挑檐
        rc = r + 0.35
        self.box(folder, f"{prefix}_顶冠", cx - rc, cx + rc, cy - rc, cy + rc, z_top - 0.5, z_top + 0.3, mat="Grid4", shape="cylinder")
        # 8 块垛口雉堞
        for i in range(8):
            ang = math.radians(i * 45.0)
            mx = cx + (rc - 0.25) * math.cos(ang)
            my = cy + (rc - 0.25) * math.sin(ang)
            self.box(folder, f"{prefix}_垛{i}", mx - 0.38, mx + 0.38, my - 0.38, my + 0.38, z_top + 0.3, z_top + 1.25, mat="Grid4")
        # 锥形尖顶
        rs = rc + 0.35
        self.box(folder, f"{prefix}_尖顶", cx - rs, cx + rs, cy - rs, cy + rs, z_top + 0.3, z_top + 0.3 + spire_h, mat=mat_spire, shape="cone")

    def merlons_x(self, folder, prefix, x0, x1, y, z0, step=2.2, w=0.85, d=0.45, h=0.95, mat="Grid4"):
        """沿 X 轴排列的古堡城垛雉堞。"""
        x = x0 + 0.6
        idx = 0
        while x <= x1 - 0.6:
            self.box(folder, f"{prefix}_{idx}", x - w * 0.5, x + w * 0.5, y - d * 0.5, y + d * 0.5, z0, z0 + h, mat=mat)
            x += step
            idx += 1

    def merlons_y(self, folder, prefix, x, y0, y1, z0, step=2.2, w=0.45, d=0.85, h=0.95, mat="Grid4"):
        """沿 Y 轴排列的古堡城垛雉堞。"""
        y = y0 + 0.6
        idx = 0
        while y <= y1 - 0.6:
            self.box(folder, f"{prefix}_{idx}", x - w * 0.5, x + w * 0.5, y - d * 0.5, y + d * 0.5, z0, z0 + h, mat=mat)
            y += step
            idx += 1

    def sign(self, folder, label, text, x, y, z, yaw=0.0, size=32.0):
        a = self.eas.spawn_actor_from_class(
            unreal.TextRenderActor,
            unreal.Vector(x * 100.0, y * 100.0, z * 100.0),
            unreal.Rotator(0.0, yaw, 0.0),
        )
        if a:
            trc = a.text_render
            trc.set_text(text)
            trc.set_world_size(size)
            trc.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
            if self.font:
                trc.set_font(self.font)
            trc.set_text_render_color(unreal.Color(245, 225, 130, 255))
            a.set_actor_label(label)
            a.set_folder_path(unreal.Name(folder))
            self.stats[folder] += 1
            self.spawned.append(a)
        return a


def cleanup_previous(eas):
    removed = 0
    for a in list(eas.get_all_level_actors()):
        if str(a.get_folder_path()).startswith("NewBuild_"):
            eas.destroy_actor(a)
            removed += 1
    if removed:
        log(f"Cleaned {removed} previous NewBuild_* actors")


def adjust_existing_doorways_and_brush(b, eas):
    """
    按用户红箭头动线，适当微调现有两面广场侧墙的门口 + 处理北墙长廊南侧 Brush 做右侧缺口：
      1. 右墙 CornerPivot19 (X∈[-20.0,-19.5], Y∈[-61.8,-25.8], Z∈[9,16]):
           开广场右入口门 Y∈[-49.5, -46.0], Z∈[9.0, 12.8] (3.5m × 3.8m)
      2. 左墙 CornerPivot18 (X∈[19.55,20.05], Y∈[-61.8,-25.8], Z∈[9,16]):
           开侧殿入口大门 Y∈[-35.5, -32.0], Z∈[9.0, 12.8] (3.5m × 3.8m, 位于广场左上侧，与红箭头一致!)
      3. 北墙长廊南侧 盒体笔刷/盒体笔刷2:
           用精确分段 StaticMesh 南护墙替代，在右侧 X∈[-15.5, -10.5] 留出 5.0m 宽「直接跳下来当回路」缺口!
    """
    F_PLAZA = "NewBuild_02_PlazaCombat1"
    by_label = {a.get_actor_label(): a for a in eas.get_all_level_actors()}

    # 右墙分段 (留出 Y∈[-49.5, -46.0] 门洞)
    w_r = by_label.get("SM_WhiteboxCube_1m_CornerPivot19")
    if w_r:
        w_r.modify()
        # 原北端 Y=-25.8 -> 缩至 Y∈[-46.0, -25.8] (len=20.2m)
        w_r.set_actor_scale3d(unreal.Vector(20.2, 0.5, 7.0))
        log("CornerPivot19 (右墙) 保留北段 Y∈[-46.0,-25.8]")
    b.box(F_PLAZA, "中庭右墙_南段", -20.0, -19.5, -61.8, -49.5, 9.0, 16.0, mat="Grid4")
    b.box(F_PLAZA, "中庭右墙_入口门楣", -20.0, -19.5, -49.5, -46.0, 12.8, 16.0, mat="Grid4")

    # 左墙分段 (留出 Y∈[-35.5, -32.0], Z∈[10.84, 14.6] 侧殿入口大门，与 CornerPivot30 Z=10.80 顶面齐平！)
    w_l = by_label.get("SM_WhiteboxCube_1m_CornerPivot18")
    if w_l:
        w_l.modify()
        # 原北端 Y=-25.8 -> 缩至 Y∈[-32.0, -25.8] (len=6.2m)
        w_l.set_actor_scale3d(unreal.Vector(6.2, 0.5, 7.0))
        log("CornerPivot18 (左墙) 保留北段 Y∈[-32.0,-25.8]")
    b.box(F_PLAZA, "中庭左墙_南段", 19.55, 20.05, -61.8, -35.5, 9.0, 16.0, mat="Grid4")
    b.box(F_PLAZA, "中庭左墙_侧殿门下坎", 19.55, 20.05, -35.5, -32.0, 9.0, 10.84, mat="Grid4")
    b.box(F_PLAZA, "中庭左墙_侧殿门楣", 19.55, 20.05, -35.5, -32.0, 14.6, 16.0, mat="Grid4")

    # 移除北墙长廊南侧原整块 BSP Brush（改为带右侧缺口与观景窗的精确 StaticMesh 墙段）
    for brush_name in ("盒体笔刷", "盒体笔刷2"):
        br = by_label.get(brush_name)
        if br:
            eas.destroy_actor(br)
            log(f"已将 {brush_name} 替换为带右侧跳落缺口的精确长廊南墙")


def build_01_entry_detour(b, eas):
    """
    模块 1：入口远景断桥 + 顺着现有桥下白块向右下方绕行 → 右侧外崖爬升进广场右门。
    完全贴合俯视图下方和右侧的红箭头！
    """
    F = "NewBuild_01_EntryDetour"

    # 1. 入口远景延伸桥段 (Y∈[-113.65, -95.65], 无缝接现有断桥_北段3 Y=-95.65, 让第一帧完整看到城堡剪影)
    b.box(F, "01_远景引桥", -2.5, 2.5, -113.65, -95.65, 8.5, 9.0, mat="Grid8")
    b.box(F, "01_出生台", -4.5, 4.5, -118.65, -113.65, 8.4, 9.0, mat="Grid8")
    b.box(F, "01_出生台基", -4.5, 4.5, -118.65, -113.65, -5.0, 8.4, mat="Grid9")
    b.box(F, "01_出生南栏", -4.5, 4.5, -118.65, -118.35, 9.0, 10.1, mat="Grid11")
    b.box(F, "01_引桥左栏", 2.2, 2.5, -113.65, -95.65, 9.0, 10.1, mat="Grid11")
    b.box(F, "01_引桥右栏", -2.5, -2.2, -113.65, -95.65, 9.0, 10.1, mat="Grid11")
    b.arch_y(F, "01_远景画框拱", 0.0, -112.5, 9.0, clear_w=5.0, clear_h=5.2, depth=1.0, mat="Grid4")
    b.box(F, "01_引桥墩L", 1.5, 2.5, -105.0, -104.0, -5.0, 8.5, mat="Grid9")
    b.box(F, "01_引桥墩R", -2.5, -1.5, -105.0, -104.0, -5.0, 8.5, mat="Grid9")

    # 移动 PlayerStart 至出生台，面向 +Y 直视城堡剪影
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.PlayerStart):
            a.modify()
            a.set_actor_location_and_rotation(
                unreal.Vector(0.0, -11600.0, 995.0),
                unreal.Rotator(0.0, 90.0, 0.0),
                False,
                False,
            )
            log("PlayerStart -> (0, -116.0m, 9.95m) facing +Y")
            break

    # 2. 断桥断口下切 → 顺着现有白色石块 CornerPivot28(Z=5.0) / 29(Z=3.75) → 白色大台 CornerPivot27/22(Z=2.19)
    # 在断桥断口 Y=-82.05 接一道 25° 坍塌石坡直下到 CornerPivot28 (Y=-79.4, Z=5.0) 旁，无跳跃丝滑滑落/走下！
    b.ramp_y(F, "01_断桥残段下坡1", -2.2, 1.8, -82.2, -78.2, 9.0, 5.0, thickness=0.35, mat="Grid10")
    # 桥下白块区过渡台 (覆盖 CornerPivot28 5.0 -> 29 3.75 -> 23/27 2.19，顺着红箭头往右下 -X 走!)
    b.box(F, "01_断口下接台", -2.2, 2.0, -78.2, -75.8, 4.65, 5.02, mat="Grid8")
    b.ramp_x(F, "01_桥下右切坡", -8.8, -2.2, -78.2, -75.2, 2.20, 5.02, thickness=0.35, mat="Grid10")
    # 沿现有白色大台 CornerPivot27/22 (X∈[-25.5,-9.1], Y∈[-90.4,-70.65], Z=2.19) 铺平滑引路桥面指向右侧外崖
    b.box(F, "01_桥下白台通道", -24.5, -8.8, -81.0, -74.5, 1.90, 2.24, mat="Grid8")
    b.box(F, "01_桥下矮护边S", -24.5, -8.8, -81.0, -80.7, 2.24, 3.34, mat="Grid11")

    # 3. 沿右侧外崖向北 (+Y) 绕过现有右南角墩 CornerPivot33 (X∈[-27.05,-17.05], Y∈[-65.05,-55.05]) 爬升至 Z=9.0!
    # 爬升段放在 X∈[-31.5, -27.2], Y∈[-75.0, -59.5] (15.5m 升 6.76m -> 坡度 23.6°, 紧贴角墩外侧，跟红箭头形状一模一样！)
    b.box(F, "01_右崖起坡台", -31.5, -24.5, -78.5, -74.5, 1.90, 2.24, mat="Grid8")
    b.box(F, "01_右崖起坡基", -31.5, -24.5, -78.5, -74.5, -6.0, 1.90, mat="Grid9")
    b.ramp_y(F, "01_右崖外侧爬升阶", -31.2, -27.2, -74.5, -59.0, 2.24, 9.00, thickness=0.40, mat="Grid10")
    b.box(F, "01_右崖爬升外栏", -31.5, -31.2, -74.5, -59.0, 2.24, 10.1, mat="Grid11")
    b.box(F, "01_右崖爬升下基", -31.5, -27.2, -74.5, -59.0, -6.0, 2.24, mat="Grid9")

    # 4. 绕过角墩北端 -> 广场右侧室内哨塔门房 (X∈[-31.5, -20.0], Y∈[-55.0, -45.5], Z=9.0, 带室内顶棚与低光)
    b.box(F, "01_右崖上平台", -31.5, -27.2, -59.0, -54.5, 8.6, 9.0, mat="Grid8")
    b.box(F, "01_右崖上台基", -31.5, -27.2, -59.0, -54.5, -6.0, 8.6, mat="Grid9")
    b.box(F, "01_右门房_地", -31.5, -20.0, -54.5, -45.5, 8.6, 9.0, mat="Grid8")
    b.box(F, "01_右门房_基", -31.5, -20.0, -54.5, -45.5, -6.0, 8.6, mat="Grid9")
    b.box(F, "01_右门房_顶", -31.5, -20.0, -54.5, -45.5, 13.6, 14.1, mat="Grid4")
    b.box(F, "01_右门房_西墙", -31.5, -31.0, -54.5, -45.5, 9.0, 13.6, mat="Grid11")
    b.box(F, "01_右门房_北墙", -31.5, -20.0, -46.0, -45.5, 9.0, 13.6, mat="Grid11")
    b.box(F, "01_右门房_南墙E", -27.2, -20.0, -54.8, -54.3, 9.0, 13.6, mat="Grid11")
    # 室内门房放 1 个折角矮掩体 + 1 个可破坏木箱 + 1 名守门兵 + 弱火盆
    b.box(F, "01_右门房掩体", -26.2, -25.7, -51.8, -48.8, 9.0, 10.1, mat="Grid11")
    b.destructible_cube(F, "01_右门房木箱", -29.2, -47.2, 9.0, scale=1.2)
    b.enemy(F, "01_右门房守卫", -23.5, -48.0, 9.0, yaw=180.0)
    b.dim_brazier(F, "01_右门房火盆", -28.0, -53.2, 9.0, intensity=180.0, radius=750.0)
    b.arch_x(F, "01_进广场绿门拱", -19.75, -47.75, 9.0, clear_w=3.5, clear_h=3.8, depth=0.9, mat="Grid7")


def build_02_plaza_combat1(b):
    """
    模块 2：完整 40m×43m 中庭广场 = 整个「战斗 1」场地！
    严禁在广场中间围内墙！保持视野通透，直望正北 Boss 大门与主堡，
    通过中央残破喷泉碑 + 柱/低墙/货箱/炸药桶组织高可读性的 RE4 广场枪战。
    """
    F = "NewBuild_02_PlazaCombat1"
    z0 = 9.0

    # 1. 广场中央核心篝火 1（开放低石台 + 亮黄交互底座 + 双层橙黄焰芯 + 弱暖光）
    b.bonfire(F, "02_篝火1_广场", 0.0, -43.0, z0, light_lm=220.0)

    # 2. 广场四周古堡立柱（对称列阵，拉出广场空间尺度与掩体节奏，完全不阻断通透性）
    for idx, (px, py) in enumerate([
        (-12.0, -52.0), (12.0, -52.0),
        (-12.0, -43.0), (12.0, -43.0),
        (-12.0, -34.0), (12.0, -34.0),
    ]):
        b.box(F, f"02_广场石柱{idx}", px - 0.75, px + 0.75, py - 0.75, py + 0.75, z0, z0 + 5.2, mat="Grid4")

    # 3. 战术下蹲矮墙掩体 (1.1m 高，适配无跳跃下蹲射击，沿入场→推进→左侧门动线排布)
    b.box(F, "02_广场矮墙_右入场", -15.5, -15.0, -50.2, -46.4, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "02_广场矮墙_南偏右", -9.5, -5.8, -51.5, -51.0, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "02_广场矮墙_南偏左", 5.8, 9.5, -51.5, -51.0, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "02_广场矮墙_北偏右", -10.0, -6.2, -33.2, -32.7, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "02_广场矮墙_北偏左", 6.2, 10.0, -33.2, -32.7, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "02_广场矮墙_左侧门前", 14.5, 15.0, -37.5, -34.0, z0, z0 + 1.1, mat="Grid11")

    # 4. 可破坏货箱 + 炸药桶 + 5 名敌人占位（整场战斗 1）
    b.destructible_cube(F, "02_广场木箱1", -13.5, -45.5, z0, scale=1.3)
    b.destructible_cube(F, "02_广场木箱2", 8.5, -45.5, z0, scale=1.3)
    b.destructible_cube(F, "02_广场木箱3", 13.8, -32.2, z0, scale=1.3)
    b.barrel(F, "02_广场炸药桶1", -7.5, -43.0, z0)
    b.barrel(F, "02_广场炸药桶2", 7.8, -38.5, z0)
    b.barrel(F, "02_广场炸药桶3", 0.0, -33.5, z0)

    b.enemy(F, "02_战斗1_右翼近战", -8.0, -47.5, z0, yaw=180.0)
    b.enemy(F, "02_战斗1_中场巡兵", -1.5, -48.5, z0, yaw=150.0)
    b.enemy(F, "02_战斗1_左翼射手", 8.5, -42.0, z0, yaw=180.0)
    b.enemy(F, "02_战斗1_北中射手", 0.0, -32.0, z0, yaw=-90.0)
    b.enemy(F, "02_战斗1_侧门守卫", 13.5, -35.5, z0, yaw=180.0)

    # 5. 广场左墙偏北：侧殿入口大门 + 广场内侧 21.8° 宽石阶直登 CornerPivot30 (Z=9.0 -> 10.84 零落差!)
    b.ramp_x(F, "02_侧殿门前升坡", 14.8, 19.55, -35.5, -32.0, z0, 10.84, thickness=0.35, mat="Grid10")
    b.box(F, "02_侧殿升坡护栏S", 14.8, 19.55, -35.8, -35.5, z0, 11.4, mat="Grid11")
    b.box(F, "02_侧殿升坡护栏N", 14.8, 19.55, -32.0, -31.7, z0, 11.4, mat="Grid11")
    b.arch_x(F, "02_侧殿入口大门拱", 19.8, -33.75, 10.84, clear_w=3.5, clear_h=3.7, depth=0.9, mat="Grid1")
    b.destructible_door(F, "02_侧殿入口门BP", 19.8, -33.75, 10.84, yaw=0.0)
    b.dim_brazier(F, "02_侧殿门火盆S", 14.2, -36.2, z0, intensity=180.0, radius=700.0)
    b.dim_brazier(F, "02_侧殿门火盆N", 14.2, -31.3, z0, intensity=180.0, radius=700.0)
    b.sign(F, "02_战斗1提示", "战斗 1（完整广场）-> 清敌后从左侧石阶大门进入古堡侧殿", 0.0, -39.5, z0 + 4.4, yaw=-90.0, size=34.0)


def build_03_re4_west_wing(b):
    """
    模块 3：生化危机 4 古堡线性箱庭 · 大三角第一边（从广场左门向正左 +X 深入）：
      ① 暗沉迎宾门厅 (Z=10.84 齐平 CornerPivot30!) + 转角石屏（防直视对射）
      ② 窄柱廊室内遇敌段（交错掩体）
      ③ RE4 古堡推箱子机关室（无跳跃巨型推箱开路 + 垫高拿隐藏小宝箱，挑高 9m 室内）
      ④ 左翼转角储藏休整室（转向正北 +Y 进入侧殿战斗 2）
    """
    F = "NewBuild_03_RE4_WestWing"
    z0 = 10.84

    # --- ① 迎宾门厅 (X∈[20.05, 34.0], Y∈[-36.0, -29.5], Z=10.84 100% 齐平 CornerPivot30!) ---
    b.box(F, "03_入侧殿门厅_地", 20.05, 34.0, -36.0, -29.5, 10.5, z0, mat="Grid8")
    b.box(F, "03_门厅_南墙", 20.05, 34.0, -36.5, -36.0, z0, 16.0, mat="Grid11")
    b.box(F, "03_门厅_北墙", 20.05, 34.0, -29.5, -29.0, z0, 16.0, mat="Grid11")
    b.box(F, "03_门厅_顶棚", 20.05, 34.0, -36.5, -29.0, 15.8, 16.3, mat="Grid4")
    # 顶肋
    for idx, x in enumerate([23.0, 27.0, 31.0]):
        b.box(F, f"03_门厅顶肋{idx}", x - 0.3, x + 0.3, -36.0, -29.5, 15.2, 15.8, mat="Grid4")
    # 门厅交错石屏与矮掩体（绝不无遮挡直面对射！）
    b.box(F, "03_门厅折角屏1", 28.0, 28.5, -36.0, -32.8, z0, z0 + 2.6, mat="Grid4")
    b.box(F, "03_门厅矮掩体", 31.2, 31.7, -32.5, -29.5, z0, z0 + 1.1, mat="Grid11")
    b.enemy(F, "03_门厅暗哨", 32.5, -34.2, z0, yaw=180.0)
    b.dim_brazier(F, "03_门厅弱光火盆", 26.5, -30.3, z0, intensity=160.0, radius=700.0)

    # --- ② RE4 古堡推箱子机关室 (X∈[34.0, 58.0] 宽24m, Y∈[-35.0, -18.0] 深17m, Z地=10.84, Z顶=20.0) ---
    z_puz_roof = 20.0
    b.box(F, "03_解谜室_地", 34.0, 58.0, -35.0, -18.0, 10.5, z0, mat="Grid8")
    b.box(F, "03_解谜室_顶", 33.5, 58.5, -35.5, -17.5, z_puz_roof, z_puz_roof + 0.6, mat="Grid4")
    # 狭长采光天窗肋条（顶面局部留天光缝？在顶棚内加横肋营造哥特节奏）
    for idx, x in enumerate([38.0, 44.0, 50.0, 54.0]):
        b.box(F, f"03_解谜室顶肋{idx}", x - 0.35, x + 0.35, -35.0, -18.0, z_puz_roof - 0.75, z_puz_roof, mat="Grid4")

    # 四面墙（西墙 X=34 留 Y∈[-34.5,-30.5] 入口；东墙 X=58 留 Y∈[-33.5,-29.5] 出口向 +X 左翼）
    b.box(F, "03_解谜室_西墙N", 33.5, 34.0, -29.5, -17.5, z0, z_puz_roof, mat="Grid11")
    b.box(F, "03_解谜室_西墙楣", 33.5, 34.0, -35.5, -29.5, 15.8, z_puz_roof, mat="Grid4")
    b.box(F, "03_解谜室_东墙N", 58.0, 58.5, -29.0, -17.5, z0, z_puz_roof, mat="Grid11")
    b.box(F, "03_解谜室_东墙S", 58.0, 58.5, -35.5, -33.2, z0, z_puz_roof, mat="Grid11")
    b.box(F, "03_解谜室_东墙楣", 58.0, 58.5, -33.2, -29.0, 15.0, z_puz_roof, mat="Grid4")
    b.box(F, "03_解谜室_南墙", 33.5, 58.5, -35.5, -35.0, z0, z_puz_roof, mat="Grid11")
    b.box(F, "03_解谜室_北墙", 33.5, 58.5, -18.0, -17.5, z0, z_puz_roof, mat="Grid11")
    b.arch_x(F, "03_解谜室入口拱", 33.75, -32.2, z0, clear_w=4.0, clear_h=4.2, depth=0.9, mat="Grid7")
    b.arch_x(F, "03_解谜室出口拱", 58.25, -31.1, z0, clear_w=3.8, clear_h=4.0, depth=0.9, mat="Grid7")

    # 厅内四根古堡石柱 + 侧边矮栏
    for idx, (px, py) in enumerate([(40.0, -22.5), (52.0, -22.5), (40.0, -30.5), (52.0, -30.5)]):
        b.box(F, f"03_解谜石柱{idx}", px - 0.6, px + 0.6, py - 0.6, py + 0.6, z0, z_puz_roof, mat="Grid4")

    # 真实可玩推箱子解谜区（使用老师上传的 BP_PushBox，2m×2m×2m，步距 2m，无软锁）：
    # 机关 A（主路双巨箱开东门）：石柱3 封隔墙留 2.30m 槽口，先侧移挡路箱 A2，再东推堵门箱 A1 入前厅绿标位开路
    b.box(F, "03_东门封隔墙_北横", 51.7, 58.0, -27.8, -27.3, z0, 15.8, mat="Grid4")
    b.box(F, "03_东门封隔墙_柱北", 51.7, 52.3, -29.9, -27.8, z0, 15.8, mat="Grid4")
    b.box(F, "03_东门封隔墙_南垛", 51.7, 52.3, -35.0, -33.4, z0, 15.8, mat="Grid4")
    b.box(F, "03_东门封隔墙_门楣", 51.6, 52.4, -33.4, -31.1, 14.6, 15.8, mat="Grid4")
    b.box(F, "03_推箱轨道_主东推", 51.0, 57.0, -33.15, -31.35, z0, z0 + 0.02, mat="Grid10", no_collision=True)
    b.box(F, "03_推箱目标_主东推", 55.0, 57.0, -33.25, -31.25, z0, z0 + 0.03, mat="Grid7", no_collision=True)
    b.box(F, "03_推箱轨道_主侧移", 48.9, 50.7, -33.15, -29.25, z0, z0 + 0.02, mat="Grid10", no_collision=True)
    b.push_box(F, "03_推箱A1_堵门箱", 52.0, -32.25, z0)
    b.push_box(F, "03_推箱A2_挡路箱", 49.8, -32.25, z0)

    # 机关 B（北侧无跳跃推箱搭桥拿隐藏宝箱）：21.8° 坡登西台 (Z=12.84) + 2.30m 断口，推 B 箱西2步北3步填缝搭桥
    z_plat = z0 + 2.00
    b.ramp_x(F, "03_高台升坡", 36.2, 41.2, -20.8, -18.0, z0, z_plat, thickness=0.35, mat="Grid10")
    b.box(F, "03_隐藏西观景台", 41.2, 43.85, -20.8, -18.0, z0, z_plat, mat="Grid4")
    b.box(F, "03_隐藏西台护栏", 41.2, 43.65, -20.8, -20.55, z_plat, z_plat + 0.90, mat="Grid11")
    b.box(F, "03_隐藏奖励高台", 46.15, 50.6, -20.8, -18.0, z0, z_plat, mat="Grid4")
    b.box(F, "03_隐藏东台护栏E", 50.35, 50.6, -20.8, -18.0, z_plat, z_plat + 0.90, mat="Grid11")
    b.chest(F, "03_推箱隐藏宝箱", 48.8, -19.4, z_plat)
    b.box(F, "03_推箱轨道_桥横", 44.1, 49.9, -26.3, -24.5, z0, z0 + 0.02, mat="Grid10", no_collision=True)
    b.box(F, "03_推箱轨道_桥纵", 44.1, 45.9, -26.3, -18.4, z0, z0 + 0.02, mat="Grid10", no_collision=True)
    b.box(F, "03_推箱目标_桥位", 44.0, 46.0, -20.4, -18.4, z0, z0 + 0.03, mat="Grid1", no_collision=True)
    b.push_box(F, "03_推箱B_搭桥箱", 49.0, -25.4, z0)

    b.dim_brazier(F, "03_解谜弱光1", 40.0, -24.0, z0, intensity=200.0, radius=850.0)
    b.dim_brazier(F, "03_解谜弱光2", 52.0, -24.0, z0, intensity=200.0, radius=850.0)
    b.sign(F, "03_解谜提示", "古堡推箱机关室：移开挡路箱再推堵门箱开东门  |  将北箱推入高台缺口搭桥拿隐藏宝箱", 46.0, -21.8, z0 + 4.2, yaw=-90.0, size=30.0)

    # --- ③ 左翼转角储藏室（大三角左下顶点 B，转向正北 +Y）：X∈[58.5, 76.0], Y∈[-35.0, -25.0], Z地=10.84, Z顶=16.5 ---
    b.box(F, "03_左翼转角_地", 58.5, 76.0, -35.0, -25.0, 10.5, z0, mat="Grid8")
    b.box(F, "03_左翼转角_顶", 58.5, 76.5, -35.5, -24.5, 16.2, 16.7, mat="Grid4")
    b.box(F, "03_左翼转角_南墙", 58.5, 76.5, -35.5, -35.0, z0, 16.2, mat="Grid11")
    b.box(F, "03_左翼转角_东墙", 76.0, 76.5, -35.5, -24.5, z0, 16.2, mat="Grid11")
    # 北墙在 X∈[68.0, 74.0] 留宽 6m 通道向正北 (+Y) 进入窄廊与侧殿战斗 2
    b.box(F, "03_左翼转角_北墙W", 58.5, 68.0, -25.0, -24.5, z0, 16.2, mat="Grid11")
    b.box(F, "03_左翼转角_北墙E", 74.0, 76.5, -25.0, -24.5, z0, 16.2, mat="Grid11")
    b.arch_y(F, "03_北上战斗2门拱", 71.0, -24.75, z0, clear_w=4.4, clear_h=4.0, depth=0.9, mat="Grid7")
    # 储藏室补给箱 + 书架/木箱氛围
    b.box(F, "03_储藏书架1", 63.0, 64.2, -26.5, -25.1, z0, z0 + 2.8, mat="Grid5")
    b.box(F, "03_储藏书架2", 65.2, 66.4, -26.5, -25.1, z0, z0 + 2.8, mat="Grid5")
    b.chest(F, "03_战前补给箱", 74.2, -33.2, z0)
    b.dim_brazier(F, "03_转角弱光", 74.0, -27.0, z0, intensity=180.0, radius=750.0)


def build_04_re4_combat2(b):
    """
    模块 4：大三角第二边（向正北 +Y 推进）—— 生化危机 4 经典古堡线性箱庭「侧殿战斗 2」：
      ① 掩体窄长廊遇敌段 (X∈[68.0, 74.5], Y∈[-24.5, -6.0], Z=10.84 -> 12.80 缓升，严禁无遮挡直面对射！)
      ② RE4 水厅/古堡大殿双层箱庭 (X∈[54.0, 76.0] 宽22m, Y∈[-6.0, +24.0] 长30m, 下层 Z=12.80, 二层 U 型回廊 Z=16.00, 挑高 11m)
         - 中央下沉水池/石台 + 两列厚重柱廊 + 长桌/低墙掩体 + 炸药桶 + 可破坏箱
         - 两侧 23° 宽石阶直上二层回廊（强立体感，二楼压制/反打！）
         - 共 5 名敌人 + 极克制暗调火光 + 顶部窄天窗自然光缝
    """
    F = "NewBuild_04_RE4_Combat2"
    z_low = 10.84
    z0 = 12.80
    z1 = 16.00
    z_roof = 23.80

    # --- ① RE4 教徒走廊：宽 6m 柱廊过渡，绝无直面对射 (X∈[68.0, 74.5], Y∈[-24.5, -6.0]) ---
    # 前段水平 Y∈[-24.5,-16.0] Z=10.84 -> 缓升坡 Y∈[-16.0,-11.0] (5m升1.96m -> 21.4°!) -> 后段水平 Y∈[-11.0,-6.0] Z=12.80
    b.box(F, "04_北廊下段_地", 68.0, 74.5, -24.5, -16.0, 10.5, z_low, mat="Grid8")
    b.ramp_y(F, "04_北廊缓升坡", 68.0, 74.5, -16.0, -11.0, z_low, z0, thickness=0.35, mat="Grid10")
    b.box(F, "04_北廊上段_地", 68.0, 74.5, -11.0, -6.0, 12.45, z0, mat="Grid8")
    b.box(F, "04_北廊上段_基", 68.0, 74.5, -11.0, -6.0, 10.8, 12.45, mat="Grid9")
    b.box(F, "04_北廊_西墙", 67.5, 68.0, -24.5, -6.0, z_low, 18.2, mat="Grid11")
    b.box(F, "04_北廊_东墙", 74.5, 75.0, -24.5, -6.0, z_low, 18.2, mat="Grid11")
    b.box(F, "04_北廊_顶棚", 67.5, 75.0, -24.5, -6.0, 18.0, 18.5, mat="Grid4")
    for idx, y in enumerate([-21.5, -16.5, -11.5, -7.5]):
        b.box(F, f"04_北廊顶肋{idx}", 68.0, 74.5, y - 0.3, y + 0.3, 17.4, 18.0, mat="Grid4")
    # 交错掩体 + 2 名巡兵 + 炸药桶（彻底打破走廊直视线）
    b.box(F, "04_北廊掩体1", 71.5, 74.5, -20.5, -20.0, z_low, z_low + 1.1, mat="Grid11")
    b.box(F, "04_北廊石屏", 68.0, 70.8, -17.5, -17.0, z_low, z_low + 2.5, mat="Grid4")
    b.box(F, "04_北廊掩体2", 71.2, 74.5, -9.2, -8.7, z0, z0 + 1.1, mat="Grid11")
    b.destructible_cube(F, "04_北廊木箱", 69.2, -10.0, z0, scale=1.2)
    b.barrel(F, "04_北廊炸药桶", 73.2, -18.5, z_low)
    b.enemy(F, "04_北廊教徒1", 73.0, -19.2, z_low, yaw=-90.0)
    b.enemy(F, "04_北廊教徒2", 70.0, -8.0, z0, yaw=-90.0)
    b.dim_brazier(F, "04_北廊弱光", 68.8, -21.0, z_low, intensity=160.0, radius=700.0)

    # --- ② RE4 古堡双层箱庭「侧殿战斗 2」 (X∈[54.0, 76.0], Y∈[-6.0, +24.0], Z0=12.80, Z1=16.00, 顶=23.80) ---
    b.box(F, "04_战斗2_下层地", 54.0, 76.0, -6.0, 24.0, 12.4, z0, mat="Grid8")
    b.box(F, "04_战斗2_下实基", 54.0, 76.0, -6.0, 24.0, 10.8, 12.4, mat="Grid9")

    # 屋顶（中间沿 Y 轴留两条 1.6m 宽狭长哥特天光缝，透入微弱天光形成 RE4 古堡光柱！）
    b.box(F, "04_战斗2_屋顶W", 53.5, 61.5, -6.5, 24.5, z_roof, z_roof + 0.6, mat="Grid4")
    b.box(F, "04_战斗2_屋顶M", 63.1, 66.9, -6.5, 24.5, z_roof, z_roof + 0.6, mat="Grid4")
    b.box(F, "04_战斗2_屋顶E", 68.5, 76.5, -6.5, 24.5, z_roof, z_roof + 0.6, mat="Grid4")
    for idx, y in enumerate([-2.0, 4.0, 10.0, 16.0, 21.0]):
        b.box(F, f"04_战斗2_顶肋{idx}", 54.0, 76.0, y - 0.4, y + 0.4, z_roof - 0.9, z_roof, mat="Grid4")

    # 四面厚墙
    # 南墙 (Y=-6.0, 留出 X∈[68.0, 74.5] 入口)
    b.box(F, "04_战斗2_南墙W", 53.5, 68.0, -6.5, -6.0, z0, z_roof, mat="Grid11")
    b.box(F, "04_战斗2_南墙楣", 68.0, 75.0, -6.5, -6.0, 18.0, z_roof, mat="Grid4")
    b.arch_y(F, "04_战斗2入口拱", 71.25, -6.0, z0, clear_w=5.0, clear_h=4.4, depth=0.9, mat="Grid7")
    # 东墙 (X=76.0) & 北墙 (Y=+24.0) 全封闭
    b.box(F, "04_战斗2_东墙", 76.0, 76.5, -6.5, 24.5, z0, z_roof, mat="Grid11")
    b.box(F, "04_战斗2_北墙", 53.5, 76.5, 24.0, 24.5, z0, z_roof, mat="Grid11")
    # 西墙 (X=54.0): 在二层北端 Y∈[18.0, 22.5], Z∈[16.0, 20.2] 留出 4.5m×4.2m 出口进入斜向回程走廊!
    b.box(F, "04_战斗2_西墙S", 53.5, 54.0, -6.5, 18.0, z0, z_roof, mat="Grid11")
    b.box(F, "04_战斗2_西墙_出口下", 53.5, 54.0, 18.0, 24.5, z0, z1, mat="Grid11")
    b.box(F, "04_战斗2_西墙N", 53.5, 54.0, 22.5, 24.5, z1, z_roof, mat="Grid11")
    b.box(F, "04_战斗2_西墙_出口楣", 53.5, 54.0, 18.0, 22.5, 20.2, z_roof, mat="Grid4")
    b.arch_x(F, "04_通回程高廊绿拱", 53.75, 20.25, z1, clear_w=4.2, clear_h=4.0, depth=0.9, mat="Grid7")

    # 二层 U 型古堡回廊 (Z=16.00，西廊 + 北廊 + 东廊，环抱中央双层大厅!)
    b.box(F, "04_二层北廊", 54.0, 76.0, 18.0, 24.0, z1 - 0.35, z1, mat="Grid8")
    b.box(F, "04_二层西廊", 54.0, 59.5, 2.0, 18.0, z1 - 0.35, z1, mat="Grid8")
    b.box(F, "04_二层东廊", 70.5, 76.0, 2.0, 18.0, z1 - 0.35, z1, mat="Grid8")
    # 二层护栏（俯瞰下层枪战！）
    b.box(F, "04_二层北栏", 59.5, 70.5, 18.0, 18.3, z1, z1 + 1.1, mat="Grid11")
    b.box(F, "04_二层西栏", 59.2, 59.5, 2.0, 18.0, z1, z1 + 1.1, mat="Grid11")
    b.box(F, "04_二层东栏", 70.5, 70.8, 2.0, 18.0, z1, z1 + 1.1, mat="Grid11")

    # 两侧对称 23.6° 宽石阶直上二层回廊 (Y∈[-5.3, +2.0], 7.3m 升 3.2m -> 23.7°)
    b.ramp_y(F, "04_战斗2_西石阶", 54.5, 58.8, -5.3, 2.0, z0, z1, thickness=0.35, mat="Grid10")
    b.box(F, "04_西石阶内栏", 58.8, 59.1, -5.3, 2.0, z0, z1 + 0.2, mat="Grid11")
    b.ramp_y(F, "04_战斗2_东石阶", 71.2, 75.5, -5.3, 2.0, z0, z1, thickness=0.35, mat="Grid10")
    b.box(F, "04_东石阶内栏", 70.9, 71.2, -5.3, 2.0, z0, z1 + 0.2, mat="Grid11")

    # 8 根高大古堡柱廊
    for idx, (px, py) in enumerate([
        (59.5, 2.0), (59.5, 10.0), (59.5, 18.0),
        (70.5, 2.0), (70.5, 10.0), (70.5, 18.0),
        (63.0, 18.0), (67.0, 18.0),
    ]):
        b.box(F, f"04_古堡大柱{idx}", px - 0.55, px + 0.55, py - 0.55, py + 0.55, z0, z_roof, mat="Grid4")

    # 侧殿战斗 2 中央核心篝火 2（开放低石台 + 亮黄交互底座 + 双层橙黄焰芯 + 弱暖光）
    b.bonfire(F, "04_篝火2_侧殿", 65.0, 9.0, z0, light_lm=220.0)

    # 下层与二层掩体、可破坏箱、炸药桶
    b.box(F, "04_下层长桌掩体1", 62.2, 67.8, 0.2, 0.9, z0, z0 + 1.1, mat="Grid5")
    b.box(F, "04_下层矮墙W", 60.0, 60.5, 7.0, 11.0, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "04_下层矮墙E", 69.5, 70.0, 7.0, 11.0, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "04_下层矮墙N", 63.0, 67.0, 15.6, 16.1, z0, z0 + 1.1, mat="Grid11")
    b.destructible_cube(F, "04_战斗2_木箱1", 61.2, 3.0, z0, scale=1.25)
    b.destructible_cube(F, "04_战斗2_木箱2", 68.8, 14.5, z0, scale=1.25)
    b.destructible_cube(F, "04_战斗2_二层箱", 56.8, 14.0, z1, scale=1.15)
    b.barrel(F, "04_战斗2_炸药桶下", 68.5, 4.0, z0)
    b.barrel(F, "04_战斗2_炸药桶上", 65.0, 19.5, z1)

    # 侧殿战斗 2：5 名敌人（下层 3 名 + 二层 U 型回廊压制 2 名）
    b.enemy(F, "04_战斗2_下层中", 65.0, 2.5, z0, yaw=-90.0)
    b.enemy(F, "04_战斗2_下层西", 60.8, 12.0, z0, yaw=-60.0)
    b.enemy(F, "04_战斗2_下层北", 65.0, 16.8, z0, yaw=-90.0)
    b.enemy(F, "04_战斗2_二层西射手", 57.0, 10.5, z1, yaw=0.0)
    b.enemy(F, "04_战斗2_二层北精英", 65.0, 21.0, z1, yaw=-90.0)

    # 克制微弱火盆（仅 220 强度，营造 RE4 暗古堡氛围）
    b.dim_brazier(F, "04_战斗2_弱光1", 59.5, 3.5, z1, intensity=220.0, radius=900.0)
    b.dim_brazier(F, "04_战斗2_弱光2", 70.5, 3.5, z1, intensity=220.0, radius=900.0)
    b.dim_brazier(F, "04_战斗2_弱光3", 65.0, 22.8, z1, intensity=220.0, radius=900.0)
    b.sign(F, "04_战斗2提示", "侧殿战斗 2（RE4 双层古堡箱庭）-> 登二层西门进入回程观桥长廊", 65.0, 19.5, z1 + 3.2, yaw=-90.0, size=34.0)


def build_05_re4_return_callback(b):
    """
    模块 5：大三角第三边（左上角二层 Z=+16.0m → 斜向东南回程 → 接入广场北墙顶长廊 Z=+16.0m）：
      ① 高架西向室内廊 (X∈[34.0, 54.0], Y∈[17.5, 23.0], Z=16.00)
      ② ★ 观 Boss 桥 Callback 拱窗阁楼 (X∈[22.0, 34.0], Y∈[2.0, 23.0], Z=16.00)
         - 西墙(X=22.0) 开 3 扇高大透光哥特拱窗，正对 14m 外的 B09_GrandStair Boss 仪式大桥与 Boss 主堡！
      ③ 南向收束内廊 (X∈[20.0, 26.5], Y∈[-25.8, +2.0], Z=16.00)
         - 在 X=20.0, Y∈[-25.4, -21.4], Z=16.00 无缝汇入广场北墙正上方的现有长廊！
    """
    F = "NewBuild_05_RE4_ReturnCallback"
    z0 = 16.00
    z_roof = 22.20

    # --- ① 西向高架室内廊 (X∈[36.0, 54.0], Y∈[17.5, 23.0], Z=16.00) ---
    b.box(F, "05_回程西廊_地", 36.0, 54.0, 17.5, 23.0, z0 - 0.4, z0, mat="Grid8")
    b.box(F, "05_回程西廊_支墩1", 40.0, 42.0, 18.0, 22.5, 10.8, z0 - 0.4, mat="Grid9")
    b.box(F, "05_回程西廊_支墩2", 48.0, 50.0, 18.0, 22.5, 10.8, z0 - 0.4, mat="Grid9")
    b.box(F, "05_回程西廊_南墙", 36.0, 54.0, 17.0, 17.5, z0, z_roof, mat="Grid11")
    b.box(F, "05_回程西廊_北墙", 36.0, 54.0, 23.0, 23.5, z0, z_roof, mat="Grid11")
    b.box(F, "05_回程西廊_顶", 36.0, 54.0, 17.0, 23.5, z_roof, z_roof + 0.5, mat="Grid4")
    # 廊内交错低墙/立柱（不留长直空廊）+ 1 名残敌
    b.box(F, "05_西廊掩体1", 46.0, 46.5, 17.5, 20.5, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "05_西廊掩体2", 39.5, 40.0, 20.0, 23.0, z0, z0 + 1.1, mat="Grid11")
    b.enemy(F, "05_回程残兵", 42.5, 19.2, z0, yaw=0.0)
    b.dim_brazier(F, "05_西廊弱光", 49.0, 22.0, z0, intensity=160.0, radius=700.0)

    # --- ② ★ 观 Boss 桥 Callback 拱窗阁楼 (X∈[24.5, 36.0], Y∈[0.0, 23.0], Z=16.00，完全避开主堡东南塔 Xmax=23.0!) ---
    b.box(F, "05_观桥阁楼_地", 24.5, 36.0, 0.0, 23.0, z0 - 0.4, z0, mat="Grid8")
    b.box(F, "05_观桥阁楼_实基", 24.5, 36.0, 0.0, 23.0, 10.8, z0 - 0.4, mat="Grid9")
    b.box(F, "05_观桥阁楼_顶", 24.0, 36.5, -0.5, 23.5, z_roof, z_roof + 0.6, mat="Grid4")
    for idx, y in enumerate([4.0, 9.5, 15.0, 20.0]):
        b.box(F, f"05_阁楼顶肋{idx}", 24.5, 36.0, y - 0.35, y + 0.35, z_roof - 0.7, z_roof, mat="Grid4")

    # 东墙 (留 Y∈[17.5, 23.0] 入口) & 北墙 (全封) & 南墙 (留 X∈[24.5, 29.0] 出口去南行长廊)
    b.box(F, "05_阁楼_东墙S", 36.0, 36.5, -0.5, 17.5, z0, z_roof, mat="Grid11")
    b.box(F, "05_阁楼_北墙", 24.0, 36.5, 23.0, 23.5, z0, z_roof, mat="Grid11")
    b.box(F, "05_阁楼_南墙E", 29.0, 36.5, -0.5, 0.0, z0, z_roof, mat="Grid11")

    # ★ 西墙 (X=24.5, 正对 Boss 仪式大桥 B09_GrandStair 与 Boss 主堡，完全避开东南角塔!): 3 扇高大透光哥特拱窗!
    # 窗洞 Y 区间: [1.8, 5.4], [7.2, 10.8], [12.6, 16.2]（全部正对开阔的 Boss 大桥段，100% 避开 Y≥17.75 的主堡东南塔!）
    b.box(F, "05_观桥西柱0", 24.0, 24.7, -0.5, 1.8, z0, z_roof, mat="Grid4")
    b.box(F, "05_观桥西柱1", 24.0, 24.7, 5.4, 7.2, z0, z_roof, mat="Grid4")
    b.box(F, "05_观桥西柱2", 24.0, 24.7, 10.8, 12.6, z0, z_roof, mat="Grid4")
    b.box(F, "05_观桥西柱3", 24.0, 24.7, 16.2, 23.5, z0, z_roof, mat="Grid4")
    for idx, (wy0, wy1) in enumerate([(1.8, 5.4), (7.2, 10.8), (12.6, 16.2)]):
        b.box(F, f"05_观桥窗栏{idx}", 24.1, 24.5, wy0, wy1, z0, z0 + 1.1, mat="Grid11")
        b.box(F, f"05_观桥窗楣{idx}", 24.0, 24.7, wy0, wy1, z0 + 5.0, z_roof, mat="Grid4")

    b.chest(F, "05_Boss战前强化补给", 34.2, 4.0, z0)
    b.dim_brazier(F, "05_阁楼弱光", 33.8, 11.5, z0, intensity=180.0, radius=800.0)
    b.sign(F, "05_Callback提示", "观桥阁楼（Callback）：透过三扇拱窗提前望见 Boss 大桥与主堡", 29.0, 9.0, z0 + 3.4, yaw=180.0, size=32.0)

    # --- ③ 南向室内连廊 -> 拐接广场北墙顶长廊左口 (X∈[20.0, 29.0], Y∈[-25.8, 0.0], Z=16.00) ---
    b.box(F, "05_回程南廊_地", 24.0, 29.0, -25.8, 0.0, z0 - 0.4, z0, mat="Grid8")
    b.box(F, "05_回程南廊_西接台", 20.0, 24.0, -25.8, -21.0, z0 - 0.4, z0, mat="Grid8")
    for idx, y in enumerate([-20.0, -10.0, -2.0]):
        b.box(F, f"05_回程南廊支墩{idx}", 24.5, 28.5, y - 0.7, y + 0.7, 10.8, z0 - 0.4, mat="Grid9")
    b.box(F, "05_回程南廊_顶", 23.6, 29.3, -25.8, 0.0, 20.4, 20.9, mat="Grid4")
    b.box(F, "05_回程南廊_接台顶", 19.6, 24.0, -25.8, -21.0, 20.4, 20.9, mat="Grid4")
    b.box(F, "05_回程南廊_东墙", 28.8, 29.3, -25.8, 0.0, z0, 20.4, mat="Grid11")
    b.box(F, "05_回程南廊_南封墙", 20.0, 29.3, -26.0, -25.5, z0, 20.4, mat="Grid11")
    b.box(F, "05_回程南廊_接台北墙", 19.6, 24.0, -21.4, -21.0, z0, 20.4, mat="Grid11")
    # 西墙 (X=24.0, Y∈[-21.0, 0.0]) 设 2 扇小窗再瞥一眼 Boss 桥
    b.box(F, "05_南廊西墙_柱0", 23.6, 24.1, -21.4, -15.5, z0, 20.4, mat="Grid11")
    b.box(F, "05_南廊西墙_窗栏1", 23.6, 24.1, -15.5, -11.5, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "05_南廊西墙_窗楣1", 23.6, 24.1, -15.5, -11.5, z0 + 3.6, 20.4, mat="Grid4")
    b.box(F, "05_南廊西墙_柱1", 23.6, 24.1, -11.5, -6.5, z0, 20.4, mat="Grid11")
    b.box(F, "05_南廊西墙_窗栏2", 23.6, 24.1, -6.5, -2.5, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "05_南廊西墙_窗楣2", 23.6, 24.1, -6.5, -2.5, z0 + 3.6, 20.4, mat="Grid4")
    b.box(F, "05_南廊西墙_柱2", 23.6, 24.1, -2.5, 0.0, z0, 20.4, mat="Grid11")
    b.box(F, "05_南廊矮掩体1", 26.2, 28.8, -8.5, -8.0, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "05_南廊矮掩体2", 24.1, 26.7, -16.5, -16.0, z0, z0 + 1.1, mat="Grid11")
    b.arch_x(F, "05_入北墙长廊绿拱", 20.0, -23.4, z0, clear_w=3.8, clear_h=3.8, depth=0.9, mat="Grid7")


def build_06_north_gallery_drop(b):
    """
    模块 6：广场北墙顶现有高架长廊 (X∈[-20,+20], Y∈[-25.8,-21.0], Z=+16.00)
      - 清除原实心 BSP Brush 后，用带观景栏杆的半开放古堡柱廊替代，横穿时可俯瞰整个广场！
      - 沿 40m 大走廊布置 3 段 RE4 风格掩体推进与敌人对峙（石屏+矮墙+可破坏木箱+2个炸药桶+3名敌人），彻底消除空旷感！
      - ★ 在长廊右侧 (-X 端，X∈[-15.5, -10.5]) 南墙与顶棚边缘做出 5.0m 宽完全敞开的「跳落缺口」（0护栏、无顶楣、天光直落）
        + 下方 Z=+12.5m 单向缓冲檐台，玩家清完缺口守卫直接跳落回广场直冲 Boss 大门！
    """
    F = "NewBuild_06_NorthGalleryDrop"
    z0 = 16.00
    z_top = 20.20

    # 1. 长廊顶棚（中段与跳落缺口处留天光开口增强空间节奏，绝不黑成一条直管！）
    b.box(F, "06_北长廊顶棚_东", 4.5, 20.0, -25.8, -21.0, z_top, z_top + 0.5, mat="Grid4")
    b.box(F, "06_北长廊顶棚_中", -10.5, 1.5, -25.8, -21.0, z_top, z_top + 0.5, mat="Grid4")
    b.box(F, "06_北长廊顶棚_西封", -20.0, -15.5, -25.8, -21.0, z_top, z_top + 0.5, mat="Grid4")
    # 哥特拱肋（每隔 6m 一道，增强节奏与纵深）
    for idx, x in enumerate([16.0, 10.0, 4.5, 1.5, -4.5, -10.5, -15.5]):
        b.box(F, f"06_北长廊顶肋{idx}", x - 0.35, x + 0.35, -25.6, -21.2, z_top - 0.65, z_top, mat="Grid4")
    # 西端封墙改为沉稳中灰 Grid4（避免白墙反光过曝）
    b.box(F, "06_北长廊西封墙", -20.0, -19.5, -25.8, -21.0, z0, z_top, mat="Grid4")

    # 2. 长廊南侧柱廊与右侧 5m 跳落大缺口 (Y∈[-25.8, -25.4])
    #   - X∈[-10.5, +20.0]: 1.1m 观景矮栏 + 间隔立柱 + 上楣（俯瞰整个广场战斗 1！）
    #   - ★ X∈[-15.5, -10.5]: 完全敞开的 5.0m 跳落洞口（无护栏、无门楣、上方露空透天光！）
    #   - X∈[-20.0, -15.5]: 最西收口实墙
    b.box(F, "06_北长廊南墙_最右封", -20.0, -15.5, -25.8, -25.4, z0, z_top, mat="Grid4")
    b.box(F, "06_北长廊南栏_中左", -10.5, 20.0, -25.8, -25.4, z0, z0 + 1.1, mat="Grid11")
    b.box(F, "06_北长廊南楣_中左", -10.5, 20.0, -25.8, -25.4, z_top - 0.75, z_top, mat="Grid4")
    for idx, x in enumerate([-10.5, -4.5, 1.5, 7.5, 13.5, 19.5]):
        b.box(F, f"06_北长廊南柱{idx}", x - 0.4, x + 0.4, -25.8, -25.3, z0, z_top, mat="Grid4")

    # 3. 40m 大走廊 RE4 风格三段掩体推进与敌人对峙（杜绝空旷直筒！）
    # Beat 1（进廊首战掩体，X∈[+15, +6]）：
    b.box(F, "06_廊掩体1_入廊矮墙", 14.5, 15.0, -25.3, -23.1, z0, z0 + 1.1, mat="Grid11")
    b.destructible_cube(F, "06_廊木箱1", 16.4, -22.2, z0, scale=1.15)
    b.box(F, "06_廊石屏1_破直视", 10.0, 10.5, -23.3, -21.4, z0, z0 + 2.5, mat="Grid4")
    b.box(F, "06_廊掩体2_前线矮墙", 5.2, 5.7, -25.3, -23.2, z0, z0 + 1.1, mat="Grid11")
    b.enemy(F, "06_长廊敌1_前锋", 6.8, -24.1, z0, yaw=0.0)

    # Beat 2（中段掩体推进 + 红桶破局，X∈[+1, -6]）：
    b.box(F, "06_廊掩体3_中段北矮墙", 0.4, 0.9, -23.4, -21.4, z0, z0 + 1.1, mat="Grid11")
    b.destructible_cube(F, "06_廊木箱2", -1.2, -24.5, z0, scale=1.2)
    b.barrel(F, "06_长廊炸药桶1", -1.6, -22.6, z0)
    b.box(F, "06_廊石屏2_中段遮挡", -3.8, -3.3, -25.3, -23.3, z0, z0 + 2.4, mat="Grid4")
    b.enemy(F, "06_长廊敌2_中段射手", -2.3, -22.5, z0, yaw=0.0)

    # Beat 3（跳落缺口守卫对峙，X∈[-7, -14]）：
    b.box(F, "06_廊掩体4_缺口前矮墙", -7.4, -6.9, -23.4, -21.4, z0, z0 + 1.1, mat="Grid11")
    b.destructible_cube(F, "06_廊木箱3", -9.4, -24.4, z0, scale=1.15)
    b.barrel(F, "06_长廊炸药桶2", -13.6, -22.3, z0)
    b.enemy(F, "06_长廊敌3_缺口守卫", -11.8, -22.4, z0, yaw=0.0)

    # 4. 右侧 5m 宽跳落大缺口视觉引导 + 单向缓冲檐台 (X∈[-15.5, -10.5])
    b.box(F, "06_跳落缺口标记条", -15.5, -10.5, -26.0, -25.1, z0 - 0.05, z0 + 0.14, mat="Grid7")
    b.box(F, "06_跳落残石L", -10.9, -10.2, -26.0, -25.2, z0, z0 + 0.75, mat="Grid4", rot=(0.0, 15.0, 0.0))
    b.box(F, "06_跳落残石R", -15.8, -15.1, -26.0, -25.2, z0, z0 + 0.75, mat="Grid4", rot=(0.0, -15.0, 0.0))

    # 单向落差缓冲檐台（贴北墙外侧 Y∈[-28.5, -25.8], X∈[-15.5, -10.5], Z=12.5m，无跳跃丝滑跳落回广场）
    b.box(F, "06_跳落缓冲檐台", -15.5, -10.5, -28.5, -25.8, 12.1, 12.5, mat="Grid8")
    b.box(F, "06_檐台支托L", -11.0, -10.5, -28.0, -25.8, 11.2, 12.1, mat="Grid4")
    b.box(F, "06_檐台支托R", -15.5, -15.0, -28.0, -25.8, 11.2, 12.1, mat="Grid4")

    b.dim_brazier(F, "06_跳落口弱光", -16.8, -23.4, z0, intensity=160.0, radius=650.0)
    b.sign(F, "06_跳落回路提示", "长廊右侧缺口：清敌后直接跳落回广场 -> 直冲正北 Boss 大门！", -13.0, -22.2, z0 + 2.4, yaw=-90.0, size=32.0)


def build_07_castle_silhouette(b):
    """
    模块 7：古堡建筑层次感与哥特剪影升级（彻底消除平顶方盒子感！）：
      - 战斗 2 主大殿：阶梯收尖坡屋顶 + 抬高采光天窗楼(Clerestory) + 4 座圆柱尖塔(最高主钟塔 Z=44m) + 外墙扶壁
      - 推箱子机关厅：四周城垛雉堞 + 中央抬高采光穹顶亭 + 小尖顶 + 2 座西南/东南圆塔 + 外墙阶梯扶壁
      - 观桥阁楼：北端高挑望楼尖塔(Z=35m) + 双层退台屋顶 + 城垛
      - 左翼转角与全部空中连廊：顶檐城垛雉堞 + 底部古堡石拱桥墩
      - 中央围合小内院 (X∈[35,53], Y∈[-16,+16])：残破修道院钟楼断壁 + 拱廊残垣 + 枯树锥影，拉出极强景深层次！
    """
    F = "NewBuild_07_CastleSilhouette"

    # --- 1. 战斗 2 主大殿 (X∈[54,76], Y∈[-6,24], 屋顶 Z=24.4) -> 哥特阶梯坡顶 + 天窗楼 + 四角尖塔 + 扶壁 ---
    # 东西两侧退台收尖坡屋顶（保留中间 X∈[61.5, 68.5] 天光缝透光！）
    b.box(F, "07_主殿坡顶W1", 54.0, 61.5, -6.5, 24.5, 24.4, 26.2, mat="Grid4")
    b.box(F, "07_主殿坡顶W2", 56.2, 61.5, -6.5, 24.5, 26.2, 28.0, mat="Grid4")
    b.box(F, "07_主殿坡顶E1", 68.5, 76.0, -6.5, 24.5, 24.4, 26.2, mat="Grid4")
    b.box(F, "07_主殿坡顶E2", 68.5, 73.8, -6.5, 24.5, 26.2, 28.0, mat="Grid4")
    # 居中抬高采光屋脊楼 (Clerestory，架在天窗缝上方但两侧开高窗仍透天光！)
    b.box(F, "07_主殿天窗脊顶", 62.6, 67.4, -6.5, 24.5, 29.2, 30.8, mat="Grid4")
    b.box(F, "07_主殿天窗尖脊", 63.8, 66.2, -6.5, 24.5, 30.8, 32.0, mat="Grid11")
    for idx, y in enumerate([-5.5, 0.5, 6.5, 12.5, 18.5, 23.5]):
        b.box(F, f"07_天窗脊柱W{idx}", 63.0, 63.6, y - 0.35, y + 0.35, 24.4, 29.2, mat="Grid4")
        b.box(F, f"07_天窗脊柱E{idx}", 66.4, 67.0, y - 0.35, y + 0.35, 24.4, 29.2, mat="Grid4")
    # 主殿南北山墙三角收尖
    b.box(F, "07_主殿南山墙1", 58.0, 72.0, -6.5, -5.8, 24.4, 27.6, mat="Grid4")
    b.box(F, "07_主殿南山墙2", 61.0, 69.0, -6.5, -5.8, 27.6, 30.4, mat="Grid4")
    b.box(F, "07_主殿北山墙1", 58.0, 72.0, 23.8, 24.5, 24.4, 27.6, mat="Grid4")
    b.box(F, "07_主殿北山墙2", 61.0, 69.0, 23.8, 24.5, 27.6, 30.4, mat="Grid4")

    # 主殿四角哥特圆柱尖塔（东北角设为最高副主钟楼塔 Z=44.5m，拉出高低错落的天际线！）
    b.turret(F, "07_主殿角塔_西南", 53.5, -6.0, 10.8, 28.5, diam=4.8, spire_h=8.0, mat_body="Grid4", mat_spire="Grid4")
    b.turret(F, "07_主殿角塔_东南", 76.5, -6.0, 10.8, 28.5, diam=4.8, spire_h=8.0, mat_body="Grid4", mat_spire="Grid4")
    b.turret(F, "07_主殿角塔_西北", 53.5, 24.5, 10.8, 30.5, diam=5.2, spire_h=9.5, mat_body="Grid4", mat_spire="Grid4")
    b.turret(F, "07_主殿主钟塔_东北", 76.5, 24.5, 10.8, 33.5, diam=6.2, spire_h=11.0, mat_body="Grid4", mat_spire="Grid11")

    # 主殿东西外墙哥特阶梯扶壁（打破光秃大白墙！）
    for idx, y in enumerate([-1.0, 4.5, 10.0, 15.5, 20.5]):
        b.box(F, f"07_主殿东扶壁下{idx}", 76.5, 78.4, y - 0.55, y + 0.55, 10.8, 17.5, mat="Grid4")
        b.box(F, f"07_主殿东扶壁上{idx}", 76.5, 77.6, y - 0.45, y + 0.45, 17.5, 24.4, mat="Grid4")
        if y < 17.0:
            b.box(F, f"07_主殿西扶壁下{idx}", 51.6, 53.5, y - 0.55, y + 0.55, 10.8, 17.5, mat="Grid4")
            b.box(F, f"07_主殿西扶壁上{idx}", 52.4, 53.5, y - 0.45, y + 0.45, 17.5, 24.4, mat="Grid4")
    b.merlons_y(F, "07_主殿东垛", 75.8, -3.5, 22.0, 24.4, step=2.4)
    b.merlons_y(F, "07_主殿西垛", 54.2, -3.5, 22.0, 24.4, step=2.4)

    # --- 2. 推箱子机关厅 (X∈[34,58], Y∈[-35,-18], 屋顶 Z=20.6) -> 城垛 + 采光穹顶亭 + 圆塔 + 外扶壁 ---
    b.merlons_x(F, "07_解谜南垛", 35.0, 57.0, -35.2, 20.6, step=2.3)
    b.merlons_x(F, "07_解谜北垛", 35.0, 57.0, -17.8, 20.6, step=2.3)
    b.merlons_y(F, "07_解谜西垛", 33.8, -34.0, -18.5, 20.6, step=2.3)
    b.merlons_y(F, "07_解谜东垛", 58.2, -34.0, -18.5, 20.6, step=2.3)
    # 居中抬升哥特采光穹顶亭 (Lantern Pavilion, Z=20.6 -> 31.8)
    b.box(F, "07_解谜顶台1", 40.0, 52.0, -31.0, -22.0, 20.6, 22.6, mat="Grid4")
    b.box(F, "07_解谜顶亭身", 42.5, 49.5, -29.5, -23.5, 22.6, 26.8, mat="Grid4")
    b.box(F, "07_解谜顶亭尖", 41.8, 50.2, -30.2, -22.8, 26.8, 32.5, mat="Grid4", shape="cone")
    # 机关厅外南侧双圆塔 + 扶壁
    b.turret(F, "07_解谜角塔_西南", 34.0, -35.5, 10.8, 23.5, diam=4.2, spire_h=6.5, mat_body="Grid4", mat_spire="Grid4")
    b.turret(F, "07_解谜角塔_东南", 58.0, -35.5, 10.8, 23.5, diam=4.2, spire_h=6.5, mat_body="Grid4", mat_spire="Grid4")
    for idx, x in enumerate([39.0, 46.0, 53.0]):
        b.box(F, f"07_解谜北扶壁{idx}", x - 0.5, x + 0.5, -17.5, -16.0, 10.8, 19.5, mat="Grid4")

    # --- 3. 观桥阁楼 (X∈[24.5,36], Y∈[0,23], 顶 Z=22.8) -> 退台坡顶 + 北端瘦高望楼尖塔 + 城垛 ---
    b.box(F, "07_阁楼坡顶1", 25.5, 35.0, 0.5, 22.5, 22.8, 24.8, mat="Grid4")
    b.box(F, "07_阁楼坡顶2", 27.5, 33.0, 1.5, 21.5, 24.8, 26.6, mat="Grid4")
    b.merlons_y(F, "07_阁楼西垛", 24.3, 0.5, 22.0, 22.8, step=2.2)
    b.merlons_y(F, "07_阁楼东垛", 36.2, 0.5, 22.0, 22.8, step=2.2)
    b.turret(F, "07_阁楼北望塔", 35.8, 23.2, 10.8, 29.0, diam=4.6, spire_h=8.5, mat_body="Grid4", mat_spire="Grid4")
    b.turret(F, "07_阁楼南角塔", 36.0, 0.0, 10.8, 25.5, diam=3.8, spire_h=6.2, mat_body="Grid4", mat_spire="Grid4")

    # --- 4. 左翼转角堡 + 全部高架连廊（城垛雉堞 + 门厅角塔）---
    b.turret(F, "07_左翼外角塔", 76.5, -35.2, 10.8, 23.0, diam=4.6, spire_h=7.2, mat_body="Grid4", mat_spire="Grid4")
    b.merlons_x(F, "07_转角南垛", 60.5, 74.0, -35.2, 16.7, step=2.2)
    b.merlons_y(F, "07_转角东垛", 76.2, -33.0, -25.0, 16.7, step=2.2)
    # 高架西廊 & 南廊 & 北廊顶檐城垛
    b.merlons_x(F, "07_西廊南垛", 37.5, 52.0, 17.2, 22.7, step=2.2)
    b.merlons_x(F, "07_西廊北垛", 37.5, 52.0, 23.3, 22.7, step=2.2)
    b.merlons_y(F, "07_南廊西垛", 23.8, -20.5, -0.5, 20.9, step=2.2)
    b.merlons_y(F, "07_南廊东垛", 29.0, -25.0, -0.5, 20.9, step=2.2)
    b.merlons_y(F, "07_北廊西垛", 67.8, -24.0, -7.0, 18.5, step=2.2)
    b.merlons_y(F, "07_北廊东垛", 74.8, -24.0, -7.0, 18.5, step=2.2)
    # 广场北墙顶大长廊顶檐城垛（跳落缺口 X∈[-15.5,-10.5] 留空）
    b.merlons_x(F, "07_北长廊垛E", 5.0, 19.5, -25.6, 20.7, step=2.2)
    b.merlons_x(F, "07_北长廊垛M", -10.0, 1.0, -25.6, 20.7, step=2.2)

    # --- 5. 中央围合古堡小内院景深层 (X∈[36,51], Y∈[-15,+14]，消除中间大片死黑空板！) ---
    # 残破修道院钟塔残垣 + 十字石台 + 三道石拱断廊 + 古柏锥形剪影
    b.box(F, "07_内院台基", 40.0, 48.0, -6.0, 4.0, 10.8, 11.4, mat="Grid4")
    b.box(F, "07_内院残塔下", 42.2, 45.8, -2.8, 0.8, 11.4, 19.5, mat="Grid4")
    b.box(F, "07_内院残塔断顶A", 42.2, 44.0, -2.8, -0.5, 19.5, 22.8, mat="Grid4")
    b.box(F, "07_内院残塔断顶B", 44.2, 45.8, -1.0, 0.8, 19.5, 21.4, mat="Grid4")
    # 断拱柱列（给从回廊望向内院增加古堡废墟剪影层次）
    for idx, y in enumerate([-11.0, -7.0, 7.0, 11.0]):
        b.box(F, f"07_内院残柱{idx}", 43.2, 44.4, y - 0.55, y + 0.55, 10.8, 16.5, mat="Grid4")
    b.box(F, "07_内院残拱梁S", 43.3, 44.3, -11.5, -6.5, 16.2, 17.0, mat="Grid4")
    b.box(F, "07_内院残拱梁N", 43.3, 44.3, 6.5, 11.5, 16.2, 17.0, mat="Grid4")
    # 古堡枯柏树影（深绿/暗灰细高锥体，点缀内院废墟剪影）
    for idx, (tx, ty, th) in enumerate([(38.5, -10.5, 7.5), (49.5, -12.0, 6.8), (39.0, 10.0, 8.2), (49.0, 8.5, 7.0)]):
        b.box(F, f"07_内院树干{idx}", tx - 0.28, tx + 0.28, ty - 0.28, ty + 0.28, 10.8, 13.0, mat="Grid5", shape="cylinder")
        b.box(F, f"07_内院树冠{idx}", tx - 1.4, tx + 1.4, ty - 1.4, ty + 1.4, 12.6, 12.6 + th, mat="Grid7", shape="cone")


def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not les.load_level(LEVEL_PATH):
        raise RuntimeError(f"Failed to load {LEVEL_PATH}")
    wpl = unreal.WorldPartitionBlueprintLibrary
    descs = wpl.get_actor_descs()
    log(f"Loaded {LEVEL_PATH}, ActorDescs={len(descs)}")
    wpl.load_actors([d.guid for d in descs])

    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cleanup_previous(eas)

    b = Builder()
    adjust_existing_doorways_and_brush(b, eas)
    build_01_entry_detour(b, eas)
    build_02_plaza_combat1(b)
    build_03_re4_west_wing(b)
    build_04_re4_combat2(b)
    build_05_re4_return_callback(b)
    build_06_north_gallery_drop(b)
    build_07_castle_silhouette(b)

    # 重建 BSP 几何体，彻底清除已删除 Brush 的残留编译墙面！
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = ues.get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, "MAP REBUILD")
    log("Executed MAP REBUILD to flush deleted BSP brush geometry")

    saved_level = les.save_current_level()
    saved_dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log(f"Spawned total NewBuild actors: {len(b.spawned)}, stats={dict(b.stats)}")
    log(f"save_current_level={saved_level}, save_dirty_packages={saved_dirty}")

    with open(REPORT_PATH, "w", encoding="utf-8") as fp:
        json.dump({
            "level": LEVEL_PATH,
            "spawned_total": len(b.spawned),
            "by_folder": dict(b.stats),
            "saved_level": bool(saved_level),
            "saved_dirty": bool(saved_dirty),
        }, fp, ensure_ascii=False, indent=2)
    log("Report saved -> " + REPORT_PATH)


try:
    main()
except Exception:
    log(traceback.format_exc())
    raise
