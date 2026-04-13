"""Status bar spinning circle animation."""

import objc
from AppKit import (
    NSBezierPath,
    NSColor,
    NSImage,
    NSMakePoint,
    NSMakeRect,
    NSMakeSize,
    NSRectFill,
)
from Foundation import NSObject, NSOperationQueue, NSThread, NSTimer

_FRAME_COUNT = 12
_INTERVAL = 0.08   # ~12 fps
_SIZE = 18


def _build_frames() -> list:
    """Generate 12 NSImage frames of a clockwise-spinning arc."""
    frames = []
    cx = cy = _SIZE / 2.0
    r = _SIZE / 2.0 - 2.5
    for i in range(_FRAME_COUNT):
        image = NSImage.alloc().initWithSize_(NSMakeSize(_SIZE, _SIZE))
        image.lockFocus()

        NSColor.clearColor().set()
        NSRectFill(NSMakeRect(0, 0, _SIZE, _SIZE))

        # macOS angle 0 = 3 o'clock, counterclockwise positive.
        # Subtract i * step so the gap travels clockwise each frame.
        start = 90.0 - i * (360.0 / _FRAME_COUNT)
        end = start - 270.0   # 270° arc swept clockwise

        path = NSBezierPath.bezierPath()
        path.setLineWidth_(2.0)
        path.setLineCapStyle_(1)   # NSRoundLineCapStyle
        path.appendBezierPathWithArcWithCenter_radius_startAngle_endAngle_clockwise_(
            NSMakePoint(cx, cy), r, start, end, True
        )
        NSColor.blackColor().set()
        path.stroke()

        image.unlockFocus()
        image.setTemplate_(True)   # auto-adapts to dark / light menu bar
        frames.append(image)
    return frames


class _SpinnerController(NSObject):
    """NSObject subclass so NSTimer can call tick_ as an ObjC selector."""

    def init(self):
        self = objc.super(_SpinnerController, self).init()
        if self is None:
            return None
        self._frames = None
        self._frame_idx = 0
        self._timer = None
        self._rumps_app = None
        self._button = None      # resolved lazily on first start()
        self._idle_image = None  # NSImage to restore on stop
        return self

    @objc.python_method
    def setup(self, rumps_app, idle_icon_path: str | None) -> None:
        self._rumps_app = rumps_app
        if idle_icon_path:
            self._idle_image = NSImage.alloc().initWithContentsOfFile_(idle_icon_path)
        # Pre-generate frames at setup time so first recording starts instantly
        self._frames = _build_frames()

    @objc.python_method
    def _get_button(self):
        if self._button is None:
            # rumps stores NSStatusItem as _nsapp.nsstatusitem (created in run())
            self._button = self._rumps_app._nsapp.nsstatusitem
        return self._button

    # ------------------------------------------------------------------
    # Thread-safe dispatch
    # ------------------------------------------------------------------

    @objc.python_method
    def _on_main(self, func) -> None:
        if NSThread.isMainThread():
            func()
        else:
            NSOperationQueue.mainQueue().addOperationWithBlock_(func)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @objc.python_method
    def start(self) -> None:
        self._on_main(self._start_main)

    @objc.python_method
    def stop(self) -> None:
        self._on_main(self._stop_main)

    # ------------------------------------------------------------------
    # Main-thread work
    # ------------------------------------------------------------------

    @objc.python_method
    def _start_main(self) -> None:
        if self._frames is None:  # fallback if setup() was skipped
            self._frames = _build_frames()
        if self._timer:
            self._timer.invalidate()
        btn = self._get_button()
        self._frame_idx = 0
        btn.setImage_(self._frames[0])
        self._timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            _INTERVAL, self, "tick:", None, True
        )

    @objc.python_method
    def _stop_main(self) -> None:
        if self._timer:
            self._timer.invalidate()
            self._timer = None
        self._get_button().setImage_(self._idle_image)

    # ------------------------------------------------------------------
    # ObjC timer callback — no @objc.python_method
    # ------------------------------------------------------------------

    def tick_(self, timer) -> None:
        self._frame_idx = (self._frame_idx + 1) % _FRAME_COUNT
        self._get_button().setImage_(self._frames[self._frame_idx])


class StatusBarSpinner:
    """Thin wrapper — same interface used by app.py."""

    def __init__(self, rumps_app, idle_icon_path: str | None = None) -> None:
        self._ctrl = _SpinnerController.alloc().init()
        self._ctrl.setup(rumps_app, idle_icon_path)

    def start(self) -> None:
        self._ctrl.start()

    def stop(self) -> None:
        self._ctrl.stop()
