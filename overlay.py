"""Floating GIF overlay shown during recording and transcription."""

import objc
from AppKit import (
    NSBackingStoreBuffered,
    NSImage,
    NSImageView,
    NSMakeRect,
    NSPanel,
    NSScreen,
    NSStatusWindowLevel,
    NSTextField,
    NSTextAlignmentCenter,
    NSVisualEffectView,
    NSWindowCollectionBehaviorCanJoinAllSpaces,
    NSWindowCollectionBehaviorFullScreenAuxiliary,
    NSWindowCollectionBehaviorStationary,
)
from Foundation import NSObject, NSOperationQueue, NSThread, NSTimer

SPINNER_FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
PANEL_W = 300
PANEL_H = 220
DOCK_CLEARANCE = 80

# Raw AppKit constants (avoids importing deprecated symbol names)
_MATERIAL_DARK = 3       # NSVisualEffectMaterialDark
_BLENDING_BEHIND = 0     # NSVisualEffectBlendingModeBehindWindow
_SCALE_PROP_UP_DOWN = 3  # NSImageScaleProportionallyUpOrDown
_VE_STATE_ACTIVE = 1     # NSVisualEffectStateActive


class _OverlayController(NSObject):
    """NSObject subclass that owns the panel.

    NSTimer requires the target to be an Objective-C object, so all
    panel logic lives here. RecordingOverlay is a thin Python wrapper.
    """

    def init(self):
        self = objc.super(_OverlayController, self).init()
        if self is None:
            return None
        self._gif_path = ""
        self._panel = None
        self._image_view = None
        self._label = None
        self._spinner_timer = None
        self._spinner_idx = 0
        self._dismiss_timer = None
        return self

    # ------------------------------------------------------------------
    # One-time setup (called after alloc().init())
    # ------------------------------------------------------------------

    @objc.python_method
    def setup(self, gif_path: str) -> None:
        self._gif_path = gif_path

    # ------------------------------------------------------------------
    # Thread-safe dispatch to main thread
    # ------------------------------------------------------------------

    @objc.python_method
    def _on_main(self, func) -> None:
        if NSThread.isMainThread():
            func()
        else:
            NSOperationQueue.mainQueue().addOperationWithBlock_(func)

    # ------------------------------------------------------------------
    # Public API (called from any thread)
    # ------------------------------------------------------------------

    @objc.python_method
    def show_recording(self) -> None:
        self._on_main(self._show_recording_main)

    @objc.python_method
    def show_processing(self) -> None:
        self._on_main(self._show_processing_main)

    @objc.python_method
    def show_done(self) -> None:
        self._on_main(self._show_done_main)

    @objc.python_method
    def show_error(self) -> None:
        self._on_main(self._show_error_main)

    @objc.python_method
    def hide(self) -> None:
        self._on_main(self._hide_main)

    # ------------------------------------------------------------------
    # Panel construction (main thread only)
    # ------------------------------------------------------------------

    @objc.python_method
    def _ensure_panel(self) -> bool:
        if self._panel is not None:
            return True
        try:
            sf = NSScreen.mainScreen().visibleFrame()
            x = sf.origin.x + (sf.size.width - PANEL_W) / 2
            y = sf.origin.y + DOCK_CLEARANCE

            panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
                NSMakeRect(x, y, PANEL_W, PANEL_H),
                0,  # NSWindowStyleMaskBorderless
                NSBackingStoreBuffered,
                False,
            )
            panel.setLevel_(NSStatusWindowLevel)
            panel.setOpaque_(False)
            panel.setBackgroundColor_(objc.lookUpClass("NSColor").clearColor())
            panel.setHasShadow_(True)
            panel.setCollectionBehavior_(
                NSWindowCollectionBehaviorCanJoinAllSpaces
                | NSWindowCollectionBehaviorStationary
                | NSWindowCollectionBehaviorFullScreenAuxiliary
            )

            # Blurred dark background
            effect_view = NSVisualEffectView.alloc().initWithFrame_(
                NSMakeRect(0, 0, PANEL_W, PANEL_H)
            )
            effect_view.setMaterial_(_MATERIAL_DARK)
            effect_view.setBlendingMode_(_BLENDING_BEHIND)
            effect_view.setState_(_VE_STATE_ACTIVE)
            effect_view.setWantsLayer_(True)
            panel.setContentView_(effect_view)
            # Layer is valid after setContentView_
            effect_view.layer().setCornerRadius_(16.0)
            effect_view.layer().setMasksToBounds_(True)

            # Animated GIF — upper portion
            image_view = NSImageView.alloc().initWithFrame_(
                NSMakeRect(10, PANEL_H - 150, PANEL_W - 20, 140)
            )
            image_view.setImageScaling_(_SCALE_PROP_UP_DOWN)
            image_view.setAnimates_(True)
            gif_img = NSImage.alloc().initWithContentsOfFile_(self._gif_path)
            if gif_img:
                image_view.setImage_(gif_img)
            effect_view.addSubview_(image_view)

            # Status label — lower portion
            label = NSTextField.alloc().initWithFrame_(
                NSMakeRect(10, 10, PANEL_W - 20, 40)
            )
            label.setEditable_(False)
            label.setSelectable_(False)
            label.setBezeled_(False)
            label.setDrawsBackground_(False)
            label.setTextColor_(objc.lookUpClass("NSColor").whiteColor())
            label.setAlignment_(NSTextAlignmentCenter)
            label.setFont_(objc.lookUpClass("NSFont").systemFontOfSize_(16.0))
            effect_view.addSubview_(label)

            self._panel = panel
            self._image_view = image_view
            self._label = label
            return True

        except Exception as exc:
            import traceback
            print(f"[overlay] _ensure_panel error: {exc}")
            traceback.print_exc()
            return False

    # ------------------------------------------------------------------
    # State transitions (main thread only)
    # ------------------------------------------------------------------

    @objc.python_method
    def _show_recording_main(self) -> None:
        self._stop_timers()
        if not self._ensure_panel():
            return
        self._image_view.setHidden_(False)
        self._label.setStringValue_("● Recording")
        self._panel.orderFrontRegardless()

    @objc.python_method
    def _show_processing_main(self) -> None:
        self._stop_timers()
        if not self._ensure_panel():
            return
        self._image_view.setHidden_(True)
        self._spinner_idx = 0
        self._label.setStringValue_(f"{SPINNER_FRAMES[0]} Transcribing & Refining…")
        self._panel.orderFrontRegardless()
        self._spinner_timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.1, self, "tickSpinner:", None, True
        )

    @objc.python_method
    def _show_done_main(self) -> None:
        self._stop_timers()
        if not self._ensure_panel():
            return
        self._image_view.setHidden_(True)
        self._label.setStringValue_("✓ Done")
        self._panel.orderFrontRegardless()
        self._dismiss_timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            1.5, self, "autoHide:", None, False
        )

    @objc.python_method
    def _show_error_main(self) -> None:
        self._stop_timers()
        if not self._ensure_panel():
            return
        self._image_view.setHidden_(True)
        self._label.setStringValue_("✗ Error")
        self._panel.orderFrontRegardless()
        self._dismiss_timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            2.0, self, "autoHide:", None, False
        )

    @objc.python_method
    def _hide_main(self) -> None:
        self._stop_timers()
        if self._panel:
            self._panel.orderOut_(None)

    @objc.python_method
    def _stop_timers(self) -> None:
        if self._spinner_timer:
            self._spinner_timer.invalidate()
            self._spinner_timer = None
        if self._dismiss_timer:
            self._dismiss_timer.invalidate()
            self._dismiss_timer = None

    # ------------------------------------------------------------------
    # Objective-C timer callbacks — no @objc.python_method so NSTimer
    # can call them via performSelector
    # ------------------------------------------------------------------

    def tickSpinner_(self, timer) -> None:
        self._spinner_idx = (self._spinner_idx + 1) % len(SPINNER_FRAMES)
        self._label.setStringValue_(
            f"{SPINNER_FRAMES[self._spinner_idx]} Transcribing & Refining…"
        )

    def autoHide_(self, timer) -> None:
        self._hide_main()


class RecordingOverlay:
    """Thin Python wrapper; keeps app.py API unchanged."""

    def __init__(self, gif_path: str) -> None:
        self._ctrl = _OverlayController.alloc().init()
        self._ctrl.setup(gif_path)

    def show_recording(self) -> None:
        self._ctrl.show_recording()

    def show_processing(self) -> None:
        self._ctrl.show_processing()

    def show_done(self) -> None:
        self._ctrl.show_done()

    def show_error(self) -> None:
        self._ctrl.show_error()

    def hide(self) -> None:
        self._ctrl.hide()
