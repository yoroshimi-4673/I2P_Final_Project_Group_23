"""病房物件沿用共用調查面板及物品通知。"""
from mechanisms.chapter2_time import PlantState, pot_asset, curtain_blocks
from managers.interaction_manager import collect_item


def open_flower(ui, game, key):
    room = game.current_space
    t = game.chapter2_time
    if curtain_blocks(game, key) or room not in t.curtains or ui.objects[key].get("space") != room:
        return
    ui.current_object_id = key
    ui.mode = "flower"
    action = None
    icon = None
    if key.endswith("_curtain"):
        icon = ui.game_ui.ui_layout["spaces"][room]["background"]["curtain_asset"]
        opened = t.curtains[room]
        text = "陽光照在窗台上。" if opened else "窗簾擋住了陽光。"
        action = "拉上窗簾" if opened else "拉開窗簾"
    elif key == "watering_can":
        if game.has_item(key):
            ui.close()
            return
        text, action, icon = "一具種植物時會使用的澆水壺", "拾取", ui.objects[key]["ui_asset"]
    elif key == "t3_time_capsule":
        text, action = "鐵盒已經打開了。要從一顆種子重新開始嗎？", "重新種植"
    else:
        state = t.plant_state(room)
        icon = pot_asset(state)
        if game.flower_reward_ready():
            text = "花開了，在花蕊正中心可以看到未來碎片閃閃發光的模樣"
            action = "取得碎片"
        elif state == PlantState.BLOOMED:
            text = "花已經盛開了，不需要再澆水了"
        elif state == PlantState.WILTED:
            text = "花苞枯萎了。"
        elif state == PlantState.EMPTY:
            text = "花盆裡裝著泥土。"
            if room == "T3" and game.has_item("seed_bag"):
                text, action = "種子袋裡有一顆種子。", "種下種子"
        else:
            first = room == "T3"
            text = "土裡埋著種子。" if first else "一個健康的花苞，還沒有綻放。"
            watered = t.watered_t3 if first else t.watered_t0
            if watered:
                text += "泥土還是濕潤的。" if first else ""
            elif not game.has_item("watering_can"):
                text += "需要一把澆水壺。"
            else:
                action = "澆水"
    ui.result = dict(name=ui.objects[key]["name"], description=text, action=action,
                     full_panel=False, flower_icon=icon)


def operate_flower(ui, game):
    key, room = ui.current_object_id, game.current_space
    if curtain_blocks(game, key):
        ui.close()
        return
    if not ui.result.get("action") or ui.objects[key].get("space") != room:
        return
    t = game.chapter2_time
    if key == "t3_time_capsule":
        if ui.mode != "flower_confirm":
            ui.mode = "flower_confirm"
            ui.result.update(description="重置三間病房的窗簾及澆水紀錄，取回一份種子。已取得的碎片會保留。",
                             action="確認重種")
            return
        game.reset_plant()
    elif key.endswith("_curtain"):
        t.set_curtain(room, not t.curtains[room])
    elif key == "watering_can" or game.flower_reward_ready():
        item = "watering_can" if key == "watering_can" else "future_fragment"
        result = collect_item(game, item, ui.objects)
        if result["status"] == "item_found":
            ui.mode = "item_notification"
            ui.current_object_id = item
            ui.result = ui.notification = result
            return
    elif room == "T3" and not t.planted:
        game.plant_seed()
    elif game.has_item("watering_can"):
        t.water(room)
    ui.close()
