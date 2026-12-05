# -*- coding: utf-8 -*-
"""
使用老师上传的 /Game/Claire/M_PrototypeGrid1 ~ M_PrototypeGrid11 材质，
按功能语义为 Lvl_OpenWorld_TimeBlockV4_Summit 的地面、斜坡、室内/外墙、护栏、
掩体、门拱、可破坏物、攀爬滑索、交互目标、炸药桶/火焰、敌人等批量分色，增强关卡可读性。

用法（命令行）：
  UnrealEditor-Cmd.exe KeepWhitebox.uproject -run=pythonscript -script=".../colorize_v4_summit.py" -nullrhi -unattended -nop4 -nosplash
"""
import json
import os
import traceback
from collections import defaultdict

import unreal

LEVEL_PATH = "/Game/ThirdPerson/Lvl_OpenWorld_TimeBlockV4_Summit"
MAT_ROOT = "/Game/Claire"
REPORT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "v4_summit_color_report.json")

MAT_DESCRIPTIONS = {
    "M_PrototypeGrid1": "亮黄 #FFED41 · 交互目标/奖励/封印门（篝火底座火盆、武器补给、宝箱、拉闸、封印铁栅）",
    "M_PrototypeGrid2": "亮橙 #FF7600 · 危险与火焰警戒（炸药桶、篝火与符文火焰、潜行视野警示线）",
    "M_PrototypeGrid3": "鲜红 #E90017 · 敌人占位（Encounter 全部敌人与 Boss）",
    "M_PrototypeGrid4": "中灰 #6C6C68 · 室外城堡墙/塔楼/结构柱/顶棚/窑炉/门拱装饰",
    "M_PrototypeGrid5": "深棕 #733001 · 可破坏障碍与木质道具（可炸碎路障、木箱、货箱、车障、书架、安全残梁）",
    "M_PrototypeGrid6": "亮蓝 #0083FF · 垂直攀爬/滑索/传送位移（攀爬绳索、滑索钢缆与锚柱、登顶传送阵）",
    "M_PrototypeGrid7": "深绿 #397F00 · 主路线可通行门拱（动线引导门框）",
    "M_PrototypeGrid8": "深炭灰 #212220 · 全部可行走地面/平台/桥面/走廊地板",
    "M_PrototypeGrid9": "近黑 #10100F · 大世界底板/山体岩基/深沟/结构基座/永久封死铁栅",
    "M_PrototypeGrid10": "暗灰 #3D3D3A · 全部斜坡/阶梯/上下跑道",
    "M_PrototypeGrid11": "米白 #FEFFF5 · 室内走廊墙/全部护栏女墙/战术掩体/最高城堡尖顶地标",
}


def log(msg):
    print("[COLORIZE] " + str(msg))


def classify_actor(label, folder, rot_pitch, rot_roll, mesh_path):
    """根据 Actor 标签、目录、倾角和网格体返回 (材质短名, 分类原因)。"""
    if "SkySphere" in label or "SM_SkySphere" in str(mesh_path):
        return None, "skip_sky"

    # 1. 敌人占位 -> Grid3 (鲜红，与老师 BP_EnemyPrototype_Cylinder 一致)
    if folder == "Encounter":
        return "M_PrototypeGrid3", "enemy"

    # 2. 爆炸物 / 火焰 / 潜行视野线 -> Grid2 (亮橙)
    if any(k in label for k in ["炸药桶", "焰芯", "符文_火", "视野_边", "视野90", "视野180", "视野240"]):
        return "M_PrototypeGrid2", "hazard_fire_vision"

    # 3. 攀爬绳索 / 滑索 / 传送阵 -> Grid6 (亮蓝，与老师 BP_Ladder 一致)
    if any(k in label for k in ["滑索", "攀爬绳索", "绳索架", "绳索东连梁", "绳索顶梁", "传送阵", "传送落点"]):
        return "M_PrototypeGrid6", "traversal_teleport"

    # 4. 可破坏障碍物 / 木箱 / 货箱 / 车障 / 书架 / 残梁 -> Grid5 (深棕，与老师 BP_DestructibleCube 一致)
    if any(k in label for k in ["可炸碎路障", "木箱", "货箱", "货运箱", "遮挡箱", "掩体箱", "货运车障", "书架", "安全残梁"]):
        return "M_PrototypeGrid5", "destructible_wood_crate"

    # 5. 交互目标 / 奖励 / 需交互解锁门 -> Grid1 (亮黄，与老师“交互后可通行门”一致)
    if any(k in label for k in [
        "篝火", "符文_盆", "步枪", "枪械架", "武器架",
        "补给箱", "补给强化箱", "弹药箱", "最终宝箱", "圣坛圆台",
        "拉闸座", "指引石台",
        "内城主门_铁栏", "内城主门_横梁", "南门封锁铁栅", "南门封锁横梁",
    ]):
        return "M_PrototypeGrid1", "interactive_reward_sealed_gate"

    # 6. 主路线可通行门框/拱门 -> Grid7 (深绿，与老师“可通行门”一致)
    if any(k in label for k in [
        "破损侧门框", "东翼入口拱", "箭窗廊东口拱", "竖井暗门框",
        "单向捷径拱", "爬升塔底拱", "登顶石阶南拱", "Boss大门拱", "Boss北门登顶拱",
    ]):
        return "M_PrototypeGrid7", "passable_door_arch"

    # 7. 大底板 / 山体岩基 / 峡谷深壁沟底 / 实心基座 / 永久封死外城铁栅 -> Grid9 (近黑，与老师 TestRoom 底层大平面一致)
    if folder in ("00_OpenWorldPlane", "Rock"):
        return "M_PrototypeGrid9", "rock_or_baseplane"
    if any(k in label for k in ["峡谷_沟底", "峡谷_东壁", "峡谷_西壁", "峡谷_南壁", "峡谷_北壁", "外城门_铁栅"]):
        return "M_PrototypeGrid9", "canyon_or_dead_gate"
    if label.endswith(("基座", "上基", "转角基", "高台基")) or "下基座" in label:
        return "M_PrototypeGrid9", "structural_foundation"

    # 8. 斜坡 / 阶梯 / 上下跑道 -> Grid10 (暗灰，与老师 TestRoom 全部斜坡一致)
    if (
        abs(rot_pitch) > 10.0
        or abs(rot_roll) > 10.0
        or any(k in label for k in [
            "_一跑", "_二跑", "_三跑", "_四跑",
            "回身坡", "落前庭坡", "备用27度坡", "西回落坡", "缓降坡", "上升坡", "高台坡", "登顶石阶_",
        ])
    ):
        return "M_PrototypeGrid10", "ramp_stair"

    # 9. 终极远景地标尖顶 -> Grid11 (米白高对比地标)
    if label == "主堡_最高城堡尖尖":
        return "M_PrototypeGrid11", "landmark_spire"

    # 10. 屋顶 / 顶棚 / 顶肋 / 穹顶梁 -> Grid4 (中灰)
    if (
        any(k in label for k in ["_顶", "环顶", "顶棚", "顶肋", "廊顶", "穹顶梁", "西顶"])
        and not any(k in label for k in ["塔顶圣坛", "回身坡顶", "顶台", "顶鼓座", "顶南垛", "尖顶"])
    ):
        return "M_PrototypeGrid4", "roof_ceiling"

    # 11. 可行走地面 / 平台 / 廊道地 / 桥面 -> Grid8 (深炭灰，与老师 Metrics 地面一致)
    if (
        any(k in label for k in [
            "地面", "_地", "_主地", "_底地", "_东地", "_西地", "_上层地", "_下层地",
            "断桥_南段", "断桥_北段",
            "哨塔台", "转角台", "折返中台", "中台", "底台", "上台", "下台", "顶台", "南台",
            "主台", "南挑台", "侦察露台", "高栈道", "东栈道_下段", "台面",
            "潜行转台", "观景台_", "门前高台", "东高台", "塔顶圣坛", "_转台", "回身坡顶",
        ])
        and not any(k in label for k in ["栏", "墙", "柱", "基", "垛", "箱", "残石台"])
    ):
        return "M_PrototypeGrid8", "walkable_floor"

    # 12. 05 室内折角石屏 -> Grid4 (中灰，在米白室内走廊中突出掩体边界)
    if "折角石屏" in label:
        return "M_PrototypeGrid4", "indoor_stone_screen_contrast"

    # 13. 护栏 / 女墙 / 战术掩体墙 / 潜行高石屏 -> Grid11 (米白，与老师 Metrics 护栏/墙体一致)
    if any(k in label for k in ["栏", "女墙", "掩体", "矮墙", "低墙", "高石屏", "遮挡墙", "隔断墙", "掩墙", "残石台"]):
        return "M_PrototypeGrid11", "railing_or_tactical_cover"

    # 14. 室内走廊墙 -> Grid11 (米白，与室外城墙形成“室内墙 vs 室外墙”区分)
    if any(label.startswith(p) for p in ["东廊", "箭窗廊_", "档案道_", "捷径_", "西梯_", "侧门夹道_", "爬塔入口_"]) and "墙" in label:
        return "M_PrototypeGrid11", "indoor_wall"

    # 15. 室外城堡外墙 / 塔楼 / 尖顶 / 雉堞 / 柱 / 梁 / 窑炉 / 阻门石 -> Grid4 (中灰)
    if any(k in label for k in ["墙", "塔", "垛", "雉堞", "柱", "梁", "墩", "尖顶", "窑炉_", "阻门石", "鼓座"]):
        return "M_PrototypeGrid4", "outdoor_wall_tower_structure"

    return "M_PrototypeGrid4", "fallback_structure"


def main():
    # 预加载全部 11 个老师材质
    mats = {}
    for i in range(1, 12):
        name = f"M_PrototypeGrid{i}"
        path = f"{MAT_ROOT}/{name}"
        m = unreal.load_asset(path)
        if not m:
            raise RuntimeError(f"无法加载材质: {path}")
        mats[name] = m
    log(f"成功加载 {len(mats)} 个老师 Metrics 材质")

    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ok = les.load_level(LEVEL_PATH)
    if not ok:
        raise RuntimeError(f"无法加载关卡: {LEVEL_PATH}")

    # 强制加载 World Partition 全图 Actor
    wpl = unreal.WorldPartitionBlueprintLibrary
    descs = wpl.get_actor_descs()
    log(f"World Partition ActorDescs 总数: {len(descs)}")
    wpl.load_actors([d.guid for d in descs])

    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    log(f"已加载 Actor 总数: {len(actors)}")

    stats_by_mat = defaultdict(int)
    stats_by_reason = defaultdict(int)
    fallbacks = []
    modified_count = 0
    skipped_count = 0

    for a in actors:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        label = a.get_actor_label()
        folder = str(a.get_folder_path())
        rot = a.get_actor_rotation()
        smc = a.static_mesh_component
        mesh_path = smc.static_mesh.get_path_name() if (smc and smc.static_mesh) else ""

        mat_name, reason = classify_actor(label, folder, rot.pitch, rot.roll, mesh_path)
        if mat_name is None:
            skipped_count += 1
            continue
        if reason == "fallback_structure":
            fallbacks.append(f"{folder}/{label}")

        target_mat = mats[mat_name]
        a.modify()
        smc.modify()
        num_slots = max(1, smc.get_num_materials())
        for slot in range(num_slots):
            smc.set_material(slot, target_mat)
        modified_count += 1
        stats_by_mat[mat_name] += 1
        stats_by_reason[f"{mat_name}:{reason}"] += 1

    log(f"已完成材质替换: {modified_count} 个 StaticMeshActor（跳过 {skipped_count} 个，fallback {len(fallbacks)} 个）")
    if fallbacks:
        log("FALLBACK LIST: " + str(fallbacks))

    # 保存当前关卡与所有脏 ExternalActor 包
    saved_level = les.save_current_level()
    log(f"save_current_level() -> {saved_level}")
    saved_dirty = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log(f"save_dirty_packages(True, True) -> {saved_dirty}")

    report = {
        "level": LEVEL_PATH,
        "actor_descs": len(descs),
        "loaded_actors": len(actors),
        "modified_static_mesh_actors": modified_count,
        "skipped": skipped_count,
        "fallbacks": fallbacks,
        "saved_level": bool(saved_level),
        "saved_dirty": bool(saved_dirty),
        "by_material": dict(sorted(stats_by_mat.items())),
        "by_reason": dict(sorted(stats_by_reason.items())),
        "legend": MAT_DESCRIPTIONS,
    }
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    log("报告已写入: " + REPORT_PATH)


try:
    main()
except Exception:
    log(traceback.format_exc())
    raise
