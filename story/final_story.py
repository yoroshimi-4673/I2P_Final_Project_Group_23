from game_states import COORDINATES, DIALOGUE, SPACE, SUCCESS, ZERO_SILENCE
from mechanisms.chapter4.lab_investigation import CROSSROADS, lab_target_available
from mechanisms.chapter4.world_coordinates import WorldCoordinates
from mechanisms.chapter4.zero_investigation import PHOTO, ZERO_SCENE, ZERO_SPACE, ZeroInvestigation


C_NINETY = "scene_23_c"
C_COORDINATES = "chapter_4_c_coordinates"
C_GOODBYE = "scene_24_c"
C_TRUE_END = "true_end_01"
C_COMPLETE = "chapter_4_c_complete"
D_ZERO = "scene_24_d"
D_WAKE = "scene_25_d"
D_PHOTO = "scene_26_d_photo"
D_DOOR = "scene_27_d"
D_SILENCE = "chapter_4_d_silence"
D_HIDDEN_END = "hidden_end_01"
D_COMPLETE = "chapter_4_d_complete"
TRUE_SCENES = {C_GOODBYE, C_TRUE_END, C_COMPLETE}
ZERO_SCENES = {D_ZERO, D_WAKE, ZERO_SCENE, D_PHOTO, D_DOOR, D_SILENCE, D_HIDDEN_END, D_COMPLETE}
FINAL_SCENES = {C_NINETY, C_COORDINATES, *TRUE_SCENES, *ZERO_SCENES}
FINAL_DIALOGUES = FINAL_SCENES - {C_COORDINATES, ZERO_SCENE, D_SILENCE, C_COMPLETE, D_COMPLETE}
ENDINGS_BY_SCENE = {C_COMPLETE: "one_hundred_one", D_COMPLETE: "world_zero"}


class FinalStory:
    def __init__(self, chapter):
        self.chapter = chapter
        self.game = chapter.game

    @property
    def error(self):
        state = self.game.world_coordinates
        return "座標不符。請重新輸入三位數。" if state and state.invalid_attempt else ""

    def start(self):
        game = self.game
        if (not lab_target_available(game, "c_terminal") or not game.has_item("c4_last_record")
                or (game.echo_branch and not game.echo_branch.completed)):
            return False
        state = game.world_coordinates
        if state is None:
            game.world_coordinates = WorldCoordinates()
            self.play(C_NINETY)
        elif state.can_return():
            self.show(C_COORDINATES, COORDINATES)
        else:
            return False
        return True

    def play(self, scene):
        self.chapter._play(scene, "chapter4_final_dialogue")
        if scene == D_PHOTO:
            self.game.current_space = ZERO_SPACE  # 保留翻照片時的角色位置

    def show(self, scene, mode, space=None):
        game = self.game
        game.current_scene, game.game_state, game.current_space = scene, mode, space
        self.chapter.story.dialogue_after_action = None
        self.chapter.story.dialogue_controller.start(scene, [])

    def coordinate_action(self, action):
        game = self.game
        if game.chapter4_route != "C" or game.current_scene != C_COORDINATES or game.game_state != COORDINATES:
            return False
        state = game.world_coordinates
        if isinstance(action, tuple) and len(action) == 2:
            return state.turn_digit(*action)
        elif action == "back" and state.can_return():
            self.chapter._show_c(CROSSROADS)
            state.invalid_attempt = False
            return "chapter4_coordinate_return"
        elif action == "submit":
            coordinate = state.submit()
            if coordinate:
                self.play(C_GOODBYE if coordinate == "101" else D_ZERO)
                return True
        return False

    def can_inspect(self):
        game = self.game
        return (game.chapter4_route == "C" and game.current_scene == ZERO_SCENE and game.game_state == SPACE
                and game.current_space == ZERO_SPACE and game.world_coordinates
                and game.world_coordinates.submitted_coordinate == "000" and game.zero_investigation
                and not game.zero_investigation.door_opened)

    def inspect(self, target):
        return bool(self.can_inspect() and self.game.zero_investigation.inspect(target))

    def zero_action(self, target, action):
        if not self.can_inspect():
            return None
        state = self.game.zero_investigation
        if target != state.station:
            return None
        if target == "d_photo" and action == "flip" and state.flip_photo():
            if state.photo_phase == "playing":
                self.play(D_PHOTO)
                return "close"
            return "refresh"
        if (target == "d_door" and action == "operate" and self.game.has_item(PHOTO) and state.open_door()):
            self.play(D_DOOR)
            return "close"
        return None

    def update_silence(self, dt):
        if self.game.current_scene != D_SILENCE or self.game.game_state != ZERO_SILENCE:
            return False
        state = self.game.zero_investigation
        state.silence = min(3.0, state.silence + max(0., dt))
        if state.silence < 3:
            return False
        self.game.complete_event("zero_observation_cue")
        self.play(D_HIDDEN_END)
        return True

    def finish(self):
        game = self.game
        scene = game.current_scene
        coords = game.world_coordinates
        if (game.chapter4_route != "C" or coords is None
                or (scene in TRUE_SCENES and coords.submitted_coordinate != "101")
                or (scene in ZERO_SCENES and coords.submitted_coordinate != "000")):
            return None
        if scene == C_NINETY:
            game.world_coordinates.intro_completed = True
            self.show(C_COORDINATES, COORDINATES)
        elif scene == C_GOODBYE:
            self.play(C_TRUE_END)
        elif scene == D_ZERO:
            self.play(D_WAKE)
        elif scene == D_WAKE:
            game.remove_item("d_palm")
            game.zero_investigation = ZeroInvestigation()
            self.show(ZERO_SCENE, SPACE, ZERO_SPACE)
        elif scene == D_PHOTO and game.zero_investigation.finish_photo():
            game.add_item(PHOTO)
            game.complete_event("zero_photo_obtained")
            self.show(ZERO_SCENE, SPACE, ZERO_SPACE)
            return "chapter4_zero_photo"
        elif scene == D_DOOR:
            self.show(D_SILENCE, ZERO_SILENCE)
        elif scene in (C_TRUE_END, D_HIDDEN_END):
            if scene == D_HIDDEN_END and (not game.zero_investigation or not game.zero_investigation.door_opened
                                          or game.zero_investigation.silence < 3):
                return None
            game.complete_chapter(4)
            game.complete_event("chapter_4_completed")
            destination = C_COMPLETE if scene == C_TRUE_END else D_COMPLETE
            self.show(destination, SUCCESS)
            return ENDINGS_BY_SCENE[destination]
        return None

    def restore(self, saved_dialogue):
        scene = self.game.current_scene
        if scene in FINAL_DIALOGUES:
            self.play(scene)
            self.chapter._restore_dialogue_position(scene, saved_dialogue)
        elif scene == ZERO_SCENE:
            self.show(scene, SPACE, ZERO_SPACE)
        else:
            self.show(scene, {C_COORDINATES: COORDINATES, D_SILENCE: ZERO_SILENCE}.get(scene, SUCCESS))
        return True
