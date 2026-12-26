import pygame


PHOTO_BACK = "assets/素材庫/第四章/物件/床頭相片_過場背面.png"


def draw_photo_back(ui, screen, area, *, dents):
    image = ui.load_image(PHOTO_BACK)
    if image is None:
        return
    fitted = ui.get_fitted_image_rect(image, area)
    ui.draw_asset(screen, PHOTO_BACK, fitted)
    # 以紙面顏色遮住原圖的固定兩點
    def point(x, y):
        return fitted.x + round(x * fitted.width), fitted.y + round(y * fitted.height)
    left, top = point(.484, .531)
    right, bottom = point(.554, .570)
    pygame.draw.rect(screen, image.get_at((202, 145)), (left, top, right - left, bottom - top))
    if dents:
        for x, y in ((.447, .614), (.560, .601)):
            pygame.draw.circle(screen, (93, 72, 54), point(x, y), max(2, round(fitted.width * .008)))


def draw_dials(screen, ui, digits, *, center_x, top, spacing=52):
    buttons = {}
    for index, digit in enumerate(digits):
        x = center_x + round((index - (len(digits) - 1) / 2) * spacing)
        for direction, label, y in ((1, "▲", top), (-1, "▼", top + 84)):
            area = pygame.Rect(x - 22, y, 44, 30)
            ui.draw_button(screen, label, area)
            buttons[(index, direction)] = area
        text = ui.font_large.render(str(digit), True, (241, 246, 252))
        screen.blit(text, text.get_rect(center=(x, top + 57)))
    return buttons


def draw_coordinates(ui, screen, mouse, state, error):
    screen.fill((18, 26, 38))
    cx, cy = screen.get_rect().center
    ui.draw_shared_ui_asset(screen, "frames.console", pygame.Rect(cx - 88, 75, 176, 138))
    ui.draw_item_asset(screen, "c_terminal", pygame.Rect(cx - 55, 83, 110, 115))
    for label, y in (("當前計數：99", 42), ("請輸入下一個世界座標", cy - 9), (error, cy + 126)):
        text = ui.font_ui.render(label, True, (235, 240, 245))
        screen.blit(text, text.get_rect(center=(cx, y)))
    buttons = draw_dials(screen, ui, state.digits, center_x=cx, top=cy + 6)
    # 兩個操作按鈕與撥盤保留獨立熱區
    for action, text, x in (("back", "返回實驗室", cx - 199), ("submit", "確認座標", cx + 19)):
        area = pygame.Rect(x, cy + 158, 180, 40)
        ui.draw_button(screen, text, area, area.collidepoint(mouse))
        buttons[action] = area
    return buttons
