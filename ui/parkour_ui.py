from pathlib import Path
import pygame

from mechanisms.chapter4.parkour_manager import PHYSICS, SECTIONS


PAPER_LABELS = {"closed": "紙頁收起", "moving": "紙頁開合中", "flat": "紙頁完全平放"}


class ParkourUI:
    def __init__(self, game_ui):
        self.game_ui = game_ui
        self.surface = pygame.Surface((PHYSICS["width"], PHYSICS["height"]))
        self.project_root = Path(__file__).resolve().parent.parent

        # 載入三段關卡的動畫影格，並自動修補底圖中預繪的靜止主角
        self._section_frames = {
            0: self._load_sequence(
                "assets/素材庫/第四章/追上回音/動畫影格/平台逐次亮起",
                target_width=SECTIONS[0]["length"],
                target_height=PHYSICS["height"],
                patch_src_ratio=(0.145, 0.56, 0.055, 0.195),
                patch_dst_ratio=(0.092, 0.56),
            ),
            1: self._load_sequence(
                "assets/素材庫/第四章/追上回音/動畫影格/警告燈與推車",
                target_width=SECTIONS[1]["length"],
                target_height=PHYSICS["height"],
                expected_count=17,
                repair_cart=True,
            ),
            2: self._load_sequence(
                "assets/素材庫/第四章/追上回音/動畫影格/第六頁攤開與收合",
                target_width=SECTIONS[2]["length"],
                target_height=PHYSICS["height"],
                patch_src_ratio=(0.165, 0.57, 0.052, 0.19),
                patch_dst_ratio=(0.218, 0.57),
                expected_count=19,
            ),
        }
        self._char_animations = self._load_character_animations()
        # 640×416 原圖以 (320, 408) 為腳底，四種姿勢共用縮放比例。
        self._slide_frames = {}
        for direction, folder in ((1, "右"), (-1, "左")):
            for index in range(4):
                path = f"assets/素材庫/第四章/追上回音/動畫影格/跑酷滑鏟/{folder}/slide_{index:02d}.png"
                image = self.game_ui.load_image(path)
                if image is not None:
                    self._slide_frames[direction, index] = pygame.transform.smoothscale(image, (48, 31))

    def _load_sequence(
        self,
        rel_dir,
        target_width,
        target_height,
        patch_src_ratio=None,
        patch_dst_ratio=None,
        *,
        expected_count=None,
        repair_cart=False,
    ):
        folder = self.project_root / rel_dir
        if not folder.exists():
            return []
        paths = sorted(folder.glob("影格_*.png"))
        # 紙橋影格缺漏時避免階段索引位移
        if expected_count is not None and [path.stem for path in paths] != [
            f"影格_{index:03d}" for index in range(expected_count)
        ]:
            return []
        frames = []
        if repair_cart:
            # 第 010 格的完整車身已離開預繪主角，可用第 000 格分離背景。
            reference, clear_cart = [
                self.game_ui.load_image(paths[i].relative_to(self.project_root).as_posix())
                for i in (0, 10)
            ]
            if reference is None or clear_cart is None:
                return []
            cart_area = pygame.Rect(202, 241, 87, 68)
            cart_pixels = clear_cart.subsurface(cart_area)
            mask = pygame.mask.from_threshold(cart_pixels, (0, 0, 0), (2, 2, 2, 255),
                                              reference.subsurface(cart_area))
            mask.invert()
            sprite = pygame.Surface(cart_area.size, pygame.SRCALPHA)
            sprite.blit(cart_pixels, (0, 0))
            mask.to_surface(sprite, setcolor=None, unsetcolor=(0, 0, 0, 0))
            actor_area = pygame.Rect(283, 232, 41, 71)
            clean_patch = reference.subsurface((389, 232, *actor_area.size))
        for index, path in enumerate(paths):
            rel_path = str(path.relative_to(self.project_root)).replace("\\", "/")
            img = self.game_ui.load_image(rel_path)
            if img is not None:
                if repair_cart:
                    img = img.copy()
                    img.set_clip(actor_area)
                    img.blit(clean_patch, actor_area)
                    # 007～010 格的推車與補景區交疊，將原本被主角遮住的車身補回。
                    if 7 <= index <= 10:
                        offset = (97, 65, 32, 0)[index - 7]
                        img.blit(sprite, cart_area.move(offset, 0))
                    img.set_clip(None)
                scaled = pygame.transform.smoothscale(img, (target_width, target_height))
                if patch_src_ratio and patch_dst_ratio:
                    w, h = scaled.get_size()
                    sx, sy, sw, sh = patch_src_ratio
                    dx, dy = patch_dst_ratio
                    src_rect = pygame.Rect(int(w * sx), int(h * sy), int(w * sw), int(h * sh))
                    dst_pos = (int(w * dx), int(h * dy))
                    scaled.blit(scaled.subsurface(src_rect).copy(), dst_pos)
                frames.append(scaled)
            elif expected_count is not None:
                return []
        return frames

    def _load_character_animations(self):
        """與 player.py 完全一致的 4x4 精靈圖切割（col 1 向右、col 3 向左）。"""
        sheet = self.game_ui.load_image("assets/素材庫/角色/main_character.png")
        if sheet is None:
            return {}
        cols, rows = 4, 4
        w, h = sheet.get_size()
        if w < cols or h < rows or w % cols or h % rows:
            return {}
        fw, fh = w // cols, h // rows
        animations = {col: [] for col in range(cols)}
        for col in range(cols):
            for row in range(rows):
                rect = pygame.Rect(col * fw, row * fh, fw, fh)
                animations[col].append(sheet.subsurface(rect).copy())
        return animations

    def _get_section_background(self, run):
        frames = self._section_frames.get(run.section, [])
        if not frames:
            return None
        total = len(frames)

        # 第 1 關：依平台逐次亮起進度切換影格（000~003 亮1段、004~006 亮2段、007 全亮）
        if run.section == 0:
            solid_count = sum(1 for _, state in run.platforms() if state == "solid")
            tick = int(run.time * 6)
            if solid_count <= 1:
                idx = tick % min(4, total)
            elif solid_count == 2 and total >= 7:
                idx = 4 + (tick % 3)
            else:
                idx = total - 1
            return frames[min(idx, total - 1)]

        # 第 2 關：依護理推車週期切換警告燈（000~002）、輪影（003~006）、推車滑行（007~016）
        if run.section == 1:
            cart = run.level.get("cart")
            if not cart:
                return frames[0]
            cycle = run.time % cart["period"]
            if cycle < 1.1:
                idx = int((cycle / 1.1) * 3)
            elif cycle < cart["start"]:
                idx = 3 + int(((cycle - 1.1) / max(0.01, cart["start"] - 1.1)) * 4)
            elif cycle <= cart["end"]:
                idx = 7 + int(((cycle - cart["start"]) / max(0.01, cart["end"] - cart["start"])) * 9)
            else:
                idx = total - 1
            return frames[min(max(0, idx), total - 1)]

        if run.section == 2:
            paper = run.level.get("paper")
            if not paper:
                return frames[0]
            cycle = run.time % paper["period"]
            # 採用物理階段時間分配原始影格
            closing = paper["closing"]
            transition = min(.10, (paper["period"] - closing) / 4)
            start = 0
            for end, first, last in (
                (paper["opening"], 0, 2),
                (paper["opened"], 3, 5),
                (closing, 6, 14),
                (closing + transition, 15, 15),
                (paper["period"], 16, 18),
            ):
                if cycle < end:
                    index = first + int((cycle - start) / (end - start) * (last - first + 1))
                    return frames[min(index, last)]
                start = end

        return None

    def _slide_frame(self, run):
        if run.slide_changed_at is None or not run.grounded:
            return None
        elapsed = run.time - run.slide_changed_at
        if run.sliding:
            index = 0 if elapsed < .070 else 1 if elapsed < .145 else 2
        elif elapsed < .085:
            index = 3
        else:
            return None
        return self._slide_frames.get((run.facing, index))

    def _draw_player(self, canvas, run, body_rect):
        slide = self._slide_frame(run)
        if slide is not None:
            canvas.blit(slide, slide.get_rect(midbottom=(body_rect.centerx, body_rect.bottom + 1)))
            return
        if not self._char_animations:
            pygame.draw.rect(canvas, (223, 239, 249), body_rect, border_radius=4)
            return

        col = 3 if run.facing < 0 else 1
        frames = self._char_animations[col]

        if not run.grounded:
            frame_idx = 1
        elif abs(run.vx) > 5:
            frame_idx = 1 if int(run.time * 8) % 2 == 0 else 3
        else:
            frame_idx = 0
        frame = frames[frame_idx % len(frames)]

        # 滑鏟素材缺失時沿用原先的縮小角色。
        draw_h = max(
            body_rect.height + (2 if run.sliding else 14),
            int(body_rect.height * (1.05 if run.sliding else 1.38)),
        )
        ratio = draw_h / max(1, frame.get_height())
        draw_w = max(1, int(frame.get_width() * ratio))
        sprite = pygame.transform.scale(frame, (draw_w, draw_h))
        sprite_rect = sprite.get_rect(midbottom=(body_rect.centerx, body_rect.bottom + 2))
        canvas.blit(sprite, sprite_rect)

    def _write_shadow(self, text, at, *, large=False, color=(240, 246, 244)):
        font = self.game_ui.font_large if large else self.game_ui.font_small
        shadow = font.render(text, True, (10, 16, 22))
        fg = font.render(text, True, color)
        self.surface.blit(shadow, (at[0] + 1, at[1] + 1))
        self.surface.blit(fg, at)

    def draw(self, screen, run):
        canvas = self.surface
        camera = run.camera
        bg_frame = self._get_section_background(run)
        if bg_frame is not None:
            canvas.blit(bg_frame, (-round(camera), 0))
        else:
            canvas.fill((16, 27, 44))

        def display_rect(rect):
            return pygame.Rect(round(rect.x - camera), round(rect.y), round(rect.w), round(rect.h))

        # 1. 平台與第六頁狀態微光導引（不遮蓋背景美術）
        for rect, state in run.platforms():
            d_rect = display_rect(rect)
            if bg_frame is not None:
                if run.section == 0:
                    if state == "solid":
                        pygame.draw.line(canvas, (175, 240, 210), (d_rect.left, d_rect.top), (d_rect.left, d_rect.top + 8), 2)
                        pygame.draw.line(canvas, (175, 240, 210), (d_rect.right - 1, d_rect.top), (d_rect.right - 1, d_rect.top + 8), 2)
                    elif state == "warning":
                        pygame.draw.rect(canvas, (245, 220, 160), d_rect, 1)
                elif run.section == 2 and state in ("flat", "moving"):
                    color = (155, 240, 195) if state == "flat" else (245, 210, 145)
                    pygame.draw.line(canvas, color, d_rect.topleft, d_rect.topright, 2)
                continue

            if state in ("solid", "flat"):
                pygame.draw.rect(
                    canvas,
                    (159, 212, 198) if state == "flat" else (79, 130, 142),
                    d_rect,
                    border_radius=3,
                )
            elif state in ("warning", "moving"):
                pygame.draw.rect(canvas, (245, 213, 156), d_rect, 2, border_radius=3)

        # 2. 有影格底圖時不畫實心紅塊，僅在無底圖時顯示備援方塊
        if bg_frame is None:
            for label, rect in run.hazards().items():
                area = display_rect(rect)
                pygame.draw.rect(canvas, (162, 93, 91), area, border_radius=3)
                self._write_shadow(label, (area.x + 4, area.y + 3))

        # 3. 終點位置金色光柱提示
        goal = round(run.level["goal"] - camera)
        beam = pygame.Surface((6, PHYSICS["ground"] - 210), pygame.SRCALPHA)
        beam.fill((255, 225, 145, 105))
        canvas.blit(beam, (goal - 3, 210))

        # 4. 繪製主角
        self._draw_player(canvas, run, display_rect(run.body()))

        # 5. 頂部與底部 HUD 提示
        top_bar = pygame.Surface((PHYSICS["width"], 72), pygame.SRCALPHA)
        top_bar.fill((10, 18, 26, 155))
        canvas.blit(top_bar, (0, 0))

        self._write_shadow(f"追上回音 · {run.section + 1}/3 · {run.level['name']}", (20, 10), large=True)
        self._write_shadow("A/D 或 ←/→ 移動   Space 跳躍   S/↓ 滑行   Esc 設定", (20, 46))

        status = PAPER_LABELS.get(run.paper_state()) or run.cart_warning()
        if run.preview_remaining > 0:
            status = "觀察一次紙頁開合 · " + status
        if status:
            self._write_shadow(status, (20, 76), color=(255, 225, 145))

        bottom_bar = pygame.Surface((PHYSICS["width"], 56), pygame.SRCALPHA)
        bottom_bar.fill((10, 18, 26, 165))
        canvas.blit(bottom_bar, (0, PHYSICS["height"] - 56))
        self._write_shadow(run.message or run.level["hint"], (20, PHYSICS["height"] - 48))
        self._write_shadow(
            f"本段失敗 {run.failures[run.section]} 次",
            (20, PHYSICS["height"] - 25),
            color=(255, 175, 175) if run.failures[run.section] > 0 else (200, 220, 215),
        )

        # 畫布縮放不回寫任何世界座標
        screen.fill((10, 15, 24))
        target = self.game_ui.get_fitted_image_rect(canvas, screen.get_rect())
        screen.blit(pygame.transform.smoothscale(canvas, target.size), target)

    def _write(self, text, at, *, large=False):
        self._write_shadow(text, at, large=large)
