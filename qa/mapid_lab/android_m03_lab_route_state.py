"""Pure QA path witness for the six synthetic Lab doors.

No ADB, device or filesystem access. The caller owns native input/focus,
capture order, and independent East-facing evidence. A room index is a count
of witnessed transitions, not a MapID. No save, tree, or pause operation.
"""
from dataclasses import dataclass
from enum import Enum


DOORS = 6
MAX_MOVE = 1 + 5 * 8 + 2
MAX_ACTION = MAX_MOVE + DOORS


class RouteRefused(ValueError):
    """A missing or unexpected witness stops this route attempt."""


class Expected(Enum):
    EAST_STEP = "east-step"
    EAST_DOOR = "east-door"
    AT_TREE_TILE = "at-tree-tile"


@dataclass(frozen=True)
class Capture:
    serial: int                 # independently acquired host capture counter
    fixture: object             # FixtureObservation; geometry only


def _stable(previous, a, b):
    if (type(a) is not Capture or type(b) is not Capture or
            type(a.serial) is not int or type(b.serial) is not int or
            not 0 <= previous < a.serial < b.serial or
            a.fixture is None or b.fixture is None or a.fixture != b.fixture):
        raise RouteRefused("two distinct captures with matching stable geometry are required")
    return b.fixture


def _layout(obs, doors, x):
    if (type(obs.x) is not int or type(obs.y) is not int or (obs.x, obs.y) != (x, 6)
            or type(obs.east_visible) is not bool or type(obs.west_visible) is not bool):
        return False
    if doors == 0:
        return obs.layout in ("first-layout", "first-or-intermediate") and obs.east_visible and not obs.west_visible
    if doors == DOORS:
        # At x3/x4, east can be out of view. At x5 the witness must have
        # proved the roof/canopy slot is really bare floor, not an overlay.
        return obs.west_visible and not obs.east_visible and (
            obs.layout == "last-layout" or x < 5 and obs.layout == "intermediate-or-last"
        )
    if x in (3, 4):
        return obs.west_visible and (
            (obs.east_visible and obs.layout == "intermediate-layout")
            or (not obs.east_visible and obs.layout == "intermediate-or-last")
        )
    if not obs.east_visible:
        return False
    if x <= 9:
        return obs.west_visible and obs.layout == "intermediate-layout"
    # The west tree can be off-screen at x10/x11 even in a middle room.
    return (obs.west_visible and obs.layout == "intermediate-layout") or (
        not obs.west_visible and obs.layout == "first-or-intermediate"
    )


@dataclass(frozen=True)
class LabRoute:
    crossed_doors: int
    x: int
    steps: int
    last_capture: int

    @classmethod
    def start(cls, first, second):
        f = _stable(0, first, second)
        if not _layout(f, 0, 10):
            raise RouteRefused("expected stable first-door geometry at (10,6)")
        return cls(0, 10, 0, second.serial)

    def expected(self):
        if self.crossed_doors == DOORS and self.x == 5:
            return Expected.AT_TREE_TILE
        if self.crossed_doors < DOORS and self.x == 11:
            return Expected.EAST_DOOR
        return Expected.EAST_STEP

    def observe_next(self, action, first, second, *, east_facing_verified=False, max_step=1):
        """Record one already isolated action and its required post-state.

        The parent MUST have used expected() and checked facing *before*
        sending an east-door interaction. No retries/no movement can be
        authorized by this pure module.
        """
        if (self.steps >= MAX_MOVE and action is Expected.EAST_STEP or
                self.steps + self.crossed_doors >= MAX_ACTION or
                action is Expected.AT_TREE_TILE or action is not self.expected()):
            raise RouteRefused("wrong action or route bounds exceeded")
        obs = _stable(self.last_capture, first, second)
        doors, steps = self.crossed_doors, self.steps
        if action is Expected.EAST_DOOR:
            if east_facing_verified is not True:
                raise RouteRefused("exact east-facing input is not witnessed independently")
            doors += 1
            x = 3
        else:
            if type(max_step) is not int or max_step not in (1,2) or (max_step==2 and not (1 <= doors <= 5 and 3 <= self.x <= 9)):
                raise RouteRefused("unexpected east movement budget")
            x = obs.x
            if type(x) is not int or not self.x+1 <= x <= self.x+max_step:
                raise RouteRefused("step out of bounded east interval")
            steps += x-self.x
            if steps > MAX_MOVE or (x > 11 if doors < DOORS else x > 5):
                raise RouteRefused("fixed route boundary exceeded")
        if not _layout(obs, doors, x):
            raise RouteRefused("required geometric response to exact route action not observed")
        return LabRoute(doors, x, steps, second.serial)
