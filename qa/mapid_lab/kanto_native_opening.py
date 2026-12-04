"""Drive the authored Pallet opening through native Windows input."""
import os
import time

from kanto_reindexed_continue import physical_key, physical_space

ARROWS = {2: (0x28, 0x50), 4: (0x25, 0x4B), 6: (0x27, 0x4D), 8: (0x26, 0x48)}


class Opening:
    def __init__(self, job, pid, game, saves, proof, nonce, *, cherryhill=77):
        self.job, self.pid, self.game = job, pid, game
        self.cherryhill = cherryhill
        self.slot, self.proof, self.nonce = saves / "File A.rxdata", proof, nonce
        self.serial = 0

    def cue(self, name):
        file = self.proof / (name + ".txt")
        if file.is_file():
            line = file.read_text(encoding="utf-8").strip()
            if line.startswith(self.nonce + ","):
                return line.split(",", 1)[1]
        return None

    def checkpoint(self, name, *, seconds=20, advance=False):
        deadline = time.monotonic() + seconds
        key_at = time.monotonic() + .4
        while time.monotonic() < deadline:
            value = self.cue(name)
            if value is not None:
                print(f"MAPID_QA_KANTO_OPENING {name}={value}", flush=True)
                return value
            self.check_process()
            if advance and time.monotonic() >= key_at:
                self.press()
                key_at = time.monotonic() + .38
            time.sleep(.08)
        raise RuntimeError(f"Opening checkpoint absent: {name}")

    def check_process(self):
        error = self.proof / "error.txt"
        if error.is_file():
            raise RuntimeError(error.read_text(encoding="utf-8", errors="replace"))
        if self.job.poll(0) is not None:
            raise RuntimeError("Game.exe stopped during the opening")

    def press(self, direction=None, *, duration=.095):
        args = self.job, self.pid, self.game, self.slot
        if direction is None:
            physical_space(*args)
        else:
            vk, scancode = ARROWS[direction]
            physical_key(*args, vk=vk, scancode=scancode, extended=True, duration=duration)
        time.sleep(.14)

    def request(self, mid, eid, action):
        self.serial += 1
        message = f"request-{self.serial}"
        tmp = self.proof / (message + ".tmp")
        tmp.write_text(f"{self.nonce}|{mid}|{eid}|{action}", encoding="ascii")
        tmp.rename(self.proof / (message + ".txt"))
        response = self.proof / f"response-{self.serial}.txt"
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if response.is_file():
                nonce, mid, x, y, facing, event, steps, final = response.read_text(encoding="utf-8").split("|")
                if nonce != self.nonce:
                    raise RuntimeError("Unrecognized opening proof response")
                route = ([int(d) for d in steps.split(",") if d], int(final)) if final else None
                return {"position": [int(mid), int(x), int(y)], "direction": int(facing),
                        "map_event": event, "path": route}
            self.check_process()
            time.sleep(.05)
        raise RuntimeError(f"Field did not settle for map {mid}, event {eid}")

    def approach(self, mid, eid, action):
        prior = None
        stalls = 0
        for step in range(70):
            data = self.request(mid, eid, action)
            if step == 0:
                print(f"MAPID_QA_KANTO_WALK {action} {data}", flush=True)
            if not data["path"]:
                raise RuntimeError(f"Native route unavailable to map {mid}, event {eid}: {data}")
            route, toward = data["path"]
            if not route:
                if action == "touch" or data["direction"] != toward:
                    self.press(toward, duration=.24 if action == "touch" else .095)
                if action == "use":
                    self.press()
                return
            if data["position"] == prior:
                stalls += 1
                if stalls == 3:
                    raise RuntimeError(f"No movement toward map {mid}, event {eid}: {data}")
            else:
                stalls = 0
            prior = data["position"]
            # The field first turns and waits 75 ms before moving. Leave
            # time for the native runner to sample another frame while held.
            self.press(route[0], duration=.24)
        raise RuntimeError(f"Movement budget exceeded on map {mid}, event {eid}")

    def name(self):
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            self.check_process()
            cursor = self.cue("name_cursor")
            if cursor is not None:
                if cursor != "0":
                    raise RuntimeError("Unexpected initial cursor in the native name screen: " + cursor)
                time.sleep(.5)
                self.press(8)
                self.press(4)
                self.press()
                return
            if self.cue("name_keyboard") is not None:
                time.sleep(.5)
                physical_key(self.job, self.pid, self.game, self.slot, vk=0x41, scancode=0x1E)
                physical_key(self.job, self.pid, self.game, self.slot, vk=0x0D, scancode=0x1C)
                return
            self.press()
            time.sleep(.4)
        raise RuntimeError("The native trainer-name screen did not open")

    def through_starter(self):
        self.checkpoint("profile")
        self.checkpoint("character")
        self.name()
        self.checkpoint("profile_done")
        self.approach(278, 4, "touch")
        self.checkpoint("mom", advance=True)
        self.checkpoint("mom_done", advance=True)
        self.checkpoint("downstairs")
        self.approach(278, 1, "touch")
        self.checkpoint("pallet")
        self.approach(276, 3, "touch")
        self.checkpoint("oak_lab")
        self.checkpoint("oak", advance=True)
        self.checkpoint("oak_done", advance=True)
        self.approach(277, 19, "use")
        self.checkpoint("starter_ball")
        proof = self.checkpoint("starter", advance=True)
        if proof != "species=SQUIRTLE level=5 party=1 badges=0":
            raise RuntimeError("Unexpected native starter proof: " + proof)

    def travel(self, mid, departure, destination):
        self.approach(mid, "agent", "use")
        self.checkpoint("agent_" + departure)
        index = int(self.checkpoint("agent_choice_" + departure, advance=True))
        kalos_itinerary = os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-regional-travel-kalos"
        if kalos_itinerary:
            # Observing the command list isn't proof that its native window is ready.
            self.checkpoint(f"agent_cursor_{departure}_0")
            for target in range(1, index + 1):
                self.press(2)
                self.checkpoint(f"agent_cursor_{departure}_{target}", seconds=6)
        else:
            time.sleep(.45)
            for _ in range(index):
                self.press(2)
        self.press()
        if kalos_itinerary:
            chosen = self.checkpoint("agent_selected_" + departure)
            if chosen != str(index):
                raise RuntimeError(f"Native agent in {departure} selected {chosen}, expected {index}")
        self.checkpoint("travel_" + destination)
        self.checkpoint("arrived_" + destination, advance=True)

    def play_rival(self):
        deadline = time.monotonic() + 185
        turn = 1
        while time.monotonic() < deadline:
            verdict = self.cue("rival_return")
            if verdict is not None:
                return self.checkpoint("rival_return")
            self.check_process()
            value = self.cue(f"battle_turn_{turn}")
            if value is None:
                self.press()
            else:
                hp, total, potions, menu = map(int, value.split(","))
                use_potion = hp * 2 <= total and potions > 0
                print(f"MAPID_QA_KANTO_RIVAL_TURN {turn} hp={hp}/{total} potions={potions} use_potion={int(use_potion)}", flush=True)
                target = int(use_potion)
                self.checkpoint(f"battle_cursor_{turn}_{menu}", seconds=10)
                if menu != target:
                    for _ in range(3):
                        self.press(6 if use_potion else 4, duration=.23)
                        if self.cue(f"battle_cursor_{turn}_{target}") is not None:
                            break
                    self.checkpoint(f"battle_cursor_{turn}_{target}", seconds=6)
                self.press()
                if self.checkpoint(f"battle_selected_{turn}") != str(target):
                    raise RuntimeError("The native battle command did not match the observed cursor")
                if use_potion:
                    if self.checkpoint(f"battle_item_{turn}", seconds=12) != "POTION":
                        raise RuntimeError("The native battle bag did not highlight a Potion")
                    time.sleep(.5)
                    self.press()
                else:
                    self.use_tackle(turn)
                turn += 1
            time.sleep(.36)
        raise RuntimeError("Native rival battle exceeded its input budget")

    def use_tackle(self, turn):
        attack = int(self.checkpoint(f"battle_attack_{turn}"))
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            self.check_process()
            positions = [i for i in range(4) if self.cue(f"battle_move_{turn}_{i}")]
            if positions:
                cursor = positions[0]
                break
            time.sleep(.08)
        else:
            raise RuntimeError("The native Fight menu did not show its cursor")
        if cursor & 2 != attack & 2:
            self.press(2 if attack & 2 else 8, duration=.23)
        if cursor & 1 != attack & 1:
            self.press(6 if attack & 1 else 4, duration=.23)
        self.checkpoint(f"battle_move_{turn}_{attack}", seconds=8)
        self.press()

    def through_travel(self):
        self.approach(277, 36, "touch")
        self.checkpoint("rival_start")
        verdict = self.play_rival()
        if verdict != "victory":
            raise RuntimeError("The actual Oak Lab battle did not yield victory: " + verdict)
        self.approach(277, 1, "touch")
        self.checkpoint("pallet_return")
        branch = os.getenv("GITHUB_REF")
        if branch in ("refs/heads/qa/mapid-regional-travel-johto", "refs/heads/qa/mapid-regional-travel-hoenn",
                      "refs/heads/qa/mapid-regional-travel-sinnoh", "refs/heads/qa/mapid-regional-travel-unova", "refs/heads/qa/mapid-regional-travel-kalos"):
            self.travel(276, "KANTO", "JOHTO")
            self.checkpoint("johto_available_KANTO")
            self.checkpoint("johto_arrival")
            if branch != "refs/heads/qa/mapid-regional-travel-johto":
                self.travel(1002, "JOHTO", "HOENN")
                self.checkpoint("hoenn_available_JOHTO")
                self.checkpoint("hoenn_arrival")
                if branch in ("refs/heads/qa/mapid-regional-travel-sinnoh",
                              "refs/heads/qa/mapid-regional-travel-unova",
                              "refs/heads/qa/mapid-regional-travel-kalos"):
                    self.travel(2000, "HOENN", "SINNOH")
                    self.checkpoint("sinnoh_arrival")
                    if branch.endswith(("-unova", "-kalos")):
                        self.travel(3002, "SINNOH", "UNOVA")
                        self.checkpoint("unova_arrival")
                        if branch.endswith("-kalos"):
                            self.travel(4002, "UNOVA", "KALOS")
                            self.checkpoint("kalos_arrival")
                    return
                self.travel(2000, "HOENN", "DECADES")
            else:
                self.travel(1002, "JOHTO", "DECADES")
            self.travel(self.cherryhill, "DECADES", "KANTO")
            self.checkpoint("johto_available_DECADES")
        else:
            self.travel(276, "KANTO", "DECADES")
            self.travel(self.cherryhill, "DECADES", "KANTO")

    def save(self, field="276,18,8", *, replace=False):
        if self.checkpoint("round_trip_field") != field:
            raise RuntimeError(f"The settled field differs from the audited save point {field}")
        time.sleep(.45)
        physical_key(self.job, self.pid, self.game, self.slot, vk=0x5A, scancode=0x2C)
        self.checkpoint("pause_open")
        for step in range(18):
            choice = self.checkpoint(f"pause_{step}")
            if choice == "Save":
                if replace:
                    # Release as soon as the game enters the real save screen.
                    # A foreground change or dialog still aborts the key proof.
                    physical_key(self.job, self.pid, self.game, self.slot, vk=0x20, scancode=0x39,
                                 accepted=lambda: self.cue("save_screen") == "File A")
                else:
                    self.press()
                break
            vk, code = ARROWS[6]
            physical_key(self.job, self.pid, self.game, self.slot, vk=vk, scancode=code,
                         extended=True, duration=.035)
            time.sleep(.22)
        else:
            raise RuntimeError("Save was not reached in the native pause menu")
        if replace:
            self.checkpoint("save_screen", seconds=10)
        deadline = time.monotonic() + 20
        fallback_at = time.monotonic() + 1
        while True:
            self.check_process()
            selected = self.cue("save_slot")
            active = self.cue("save_active_slot") if replace else None
            if replace and active is None and time.monotonic() >= fallback_at:
                active = self.cue("save_message_slot")
            if selected is not None:
                if selected != "File A":
                    raise RuntimeError("The save selector did not highlight File A")
                time.sleep(.45)
                self.press()
                break
            if active is not None:
                slot, cursor = active.split(",")
                if slot != "File A" or cursor not in ("0", "1", "2"):
                    raise RuntimeError("The native save menu has an unexpected active slot")
                time.sleep(.45)
                for _ in range(int(cursor)):
                    self.press(8)
                self.press()
                break
            if time.monotonic() >= deadline:
                details = [self.cue(f"save_dialog_{idx}") for idx in range(8)]
                raise RuntimeError(f"No native File A selector or active-slot menu appeared: {details}")
            time.sleep(.08)
        if replace:
            deadline = time.monotonic() + 20
            prompt = 0
            while self.cue("saved") is None and time.monotonic() < deadline:
                self.check_process()
                choice = self.cue(f"save_confirmation_{prompt}")
                if choice is not None:
                    time.sleep(.35)
                    if choice == "1":
                        self.press(8)
                    self.press()
                    prompt += 1
                time.sleep(.08)
        if replace and self.cue("saved") is None:
            details = [self.cue(f"save_dialog_{idx}") for idx in range(8)]
            raise RuntimeError(f"Native overwrite did not save File A: {details}; "
                               f"screen returned {self.cue('save_screen_result')}")
        self.checkpoint("saved")
        return self.slot
