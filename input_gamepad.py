"""Unified Steam Controller + Generic SDL Gamepad / Joystick input & rumble manager."""

import os
import time
import pygame

try:
    import pygame._sdl2.controller as _sdl2_ctrl
except Exception:
    _sdl2_ctrl = None

from sc_haptics import get_haptics


def set_sdl_gamepad_env():
    """Configure SDL hints before pygame.init() for Steam & generic HIDAPI gamepads."""
    os.environ.setdefault("SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD", "1")
    os.environ.setdefault("SDL_HINT_JOYSTICK_HIDAPI_STEAM", "1")
    os.environ.setdefault("SDL_HINT_JOYSTICK_HIDAPI", "1")
    os.environ.setdefault("SDL_HINT_XINPUT_ENABLED", "1")


def _apply_deadzone(val, dz=0.18):
    if abs(val) <= dz:
        return 0.0
    sign = 1.0 if val > 0.0 else -1.0
    return sign * ((abs(val) - dz) / (1.0 - dz))


def _norm_trigger(val):
    """Normalize SDL trigger value (-1..1 raw joy axis or 0..1 controller axis) into [0..1]."""
    if val < 0.0:
        return max(0.0, min(1.0, (val + 1.0) * 0.5))
    return max(0.0, min(1.0, float(val)))


class GamepadManager:
    """Handles SDL_GameController, fallback generic pygame.joystick, and Steam Controller haptics."""

    def __init__(self):
        self.controllers = {}       # instance_id -> Controller
        self.controller_jids = set()
        self.joysticks = {}         # instance_id -> Joystick
        self.joy_names = {}         # instance_id -> name

        # Analog axes state
        self.lx = 0.0
        self.ly = 0.0
        self.rx = 0.0
        self.ry = 0.0
        self.lt = 0.0
        self.rt = 0.0
        self.hat_x = 0
        self.hat_y = 0
        self.hold_manual = False
        self.hold_item_mod = False

        self._rt_primed = False
        self._lt_primed = False
        self._rx_flick_lock = 0.0
        self._ry_flick_lock = 0.0
        self._last_joy_count = 0

        self.sc_haptics = get_haptics()
        self.init_subsystems()

    def init_subsystems(self):
        try:
            if not pygame.joystick.get_init():
                pygame.joystick.init()
        except Exception:
            pass
        if _sdl2_ctrl is not None:
            try:
                if not _sdl2_ctrl.get_init():
                    _sdl2_ctrl.init()
            except Exception:
                pass
        self.refresh_devices()

    def refresh_devices(self):
        """Scan all attached gamepads cleanly, avoiding duplicate events on mapped controllers."""
        new_joys = {}
        new_names = {}
        new_ctrls = {}
        ctrl_jids = set()

        try:
            n = pygame.joystick.get_count()
        except Exception:
            n = 0

        for idx in range(n):
            if _sdl2_ctrl is not None:
                try:
                    if _sdl2_ctrl.is_controller(idx):
                        c = _sdl2_ctrl.Controller(idx)
                        c.init()
                        iid = c.as_joystick().get_instance_id()
                        new_ctrls[iid] = c
                        ctrl_jids.add(iid)
                        new_names[iid] = c.name or c.as_joystick().get_name()
                        continue
                except Exception:
                    pass
            try:
                j = pygame.joystick.Joystick(idx)
                j.init()
                iid = j.get_instance_id()
                new_joys[iid] = j
                new_names[iid] = j.get_name()
            except Exception:
                pass

        self.controllers = new_ctrls
        self.controller_jids = ctrl_jids
        self.joysticks = new_joys
        self.joy_names = new_names
        self._last_joy_count = n

    @property
    def steer_axis(self):
        if self.hat_x != 0:
            return float(self.hat_x)
        return self.lx

    @property
    def push_axis(self):
        if self.hat_y != 0:
            return float(self.hat_y)
        return self.ly

    def has_any_device(self):
        return bool(self.controllers or self.joysticks or self.sc_haptics.connected())

    def device_summary(self):
        parts = []
        if self.sc_haptics.connected():
            parts.append("Steam Ctrl (HID)")
        n_sdl = len(self.controllers) + len(self.joysticks)
        if n_sdl == 1:
            nm = next(iter(self.joy_names.values()), "Gamepad")
            short = nm.replace("Controller", "Pad").strip()[:20]
            parts.append(short or "SDL Gamepad")
        elif n_sdl > 1:
            parts.append(f"{n_sdl}x SDL Pads")
        return " + ".join(parts) if parts else "No Pad (USB/BT Ready)"

    def rumble(self, kind="pop", intensity=1.0):
        """Trigger Steam Controller hidraw pulse AND standard SDL controller rumble."""
        if kind == "pop":
            self.sc_haptics.pulse_pop()
            low, high, ms = 0.25, 0.55, 65
        elif kind == "land":
            self.sc_haptics.pulse_land()
            low, high, ms = 0.45, 0.25, 75
        elif kind == "grind":
            self.sc_haptics.pulse_grind()
            low, high, ms = 0.14, 0.22, 35
        else:
            self.sc_haptics.pulse_collision(intensity)
            low = min(1.0, 0.72 * intensity)
            high = min(1.0, 0.85 * intensity)
            ms = int(140 * max(0.5, intensity))

        for ctrl in self.controllers.values():
            try:
                ctrl.rumble(low, high, ms)
            except Exception:
                pass
        for joy in self.joysticks.values():
            try:
                joy.rumble(low, high, ms)
            except Exception:
                pass

    def step_timers(self, dt):
        if self._rx_flick_lock > 0.0:
            self._rx_flick_lock = max(0.0, self._rx_flick_lock - dt)
        if self._ry_flick_lock > 0.0:
            self._ry_flick_lock = max(0.0, self._ry_flick_lock - dt)

    def _check_right_stick_flick(self, actions):
        if abs(self.ry) > 0.74 and self._ry_flick_lock <= 0.0:
            self._ry_flick_lock = 0.24
            actions.append("ollie")
        if self.rx > 0.74 and self._rx_flick_lock <= 0.0:
            self._rx_flick_lock = 0.24
            actions.append("kickflip")
        elif self.rx < -0.74 and self._rx_flick_lock <= 0.0:
            self._rx_flick_lock = 0.24
            actions.append("heelflip")

    def process_event(self, ev):
        """Translate SDL Controller / raw Joystick event into normalized actions list."""
        actions = []
        etype = ev.type

        c_dev_add = getattr(pygame, "CONTROLLERDEVICEADDED", -1)
        c_dev_rem = getattr(pygame, "CONTROLLERDEVICEREMOVED", -1)
        j_dev_add = getattr(pygame, "JOYDEVICEADDED", -1)
        j_dev_rem = getattr(pygame, "JOYDEVICEREMOVED", -1)

        if etype in (c_dev_add, c_dev_rem, j_dev_add, j_dev_rem):
            self.refresh_devices()
            actions.append("device_changed")
            return actions

        # 1. Standardized SDL GameController events (mapped dual-stick & trackpad controllers)
        c_axis = getattr(pygame, "CONTROLLERAXISMOTION", -1)
        c_bdown = getattr(pygame, "CONTROLLERBUTTONDOWN", -1)
        c_bup = getattr(pygame, "CONTROLLERBUTTONUP", -1)

        if etype == c_axis:
            ax = ev.axis
            val = max(-1.0, min(1.0, float(ev.value) / 32767.0))
            if ax == getattr(pygame, "CONTROLLER_AXIS_LEFTX", 0):
                self.lx = _apply_deadzone(val, 0.18)
            elif ax == getattr(pygame, "CONTROLLER_AXIS_LEFTY", 1):
                self.ly = -_apply_deadzone(val, 0.18)
            elif ax == getattr(pygame, "CONTROLLER_AXIS_RIGHTX", 2):
                self.rx = _apply_deadzone(val, 0.20)
                self._check_right_stick_flick(actions)
            elif ax == getattr(pygame, "CONTROLLER_AXIS_RIGHTY", 3):
                self.ry = -_apply_deadzone(val, 0.20)
                self._check_right_stick_flick(actions)
            elif ax == getattr(pygame, "CONTROLLER_AXIS_TRIGGERLEFT", 4):
                self.lt = _norm_trigger(val)
                self.hold_manual = self.lt > 0.45
                if self.lt > 0.55 and not self._lt_primed:
                    self._lt_primed = True
                elif self.lt < 0.25 and self._lt_primed:
                    self._lt_primed = False
            elif ax == getattr(pygame, "CONTROLLER_AXIS_TRIGGERRIGHT", 5):
                self.rt = _norm_trigger(val)
                if self.rt > 0.55 and not self._rt_primed:
                    self._rt_primed = True
                    actions.append("ollie")
                elif self.rt < 0.25:
                    self._rt_primed = False
            return actions

        if etype == c_bdown:
            btn = ev.button
            if btn == getattr(pygame, "CONTROLLER_BUTTON_A", 0):
                actions.append("ollie")
                actions.append("confirm")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_B", 1):
                actions.append("shuvit")
                actions.append("back")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_X", 2):
                actions.append("kickflip")
                actions.append("item")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_Y", 3):
                actions.append("heelflip")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_LEFTSHOULDER", 9):
                actions.append("heelflip")
                actions.append("prev_tab")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_RIGHTSHOULDER", 10):
                actions.append("kickflip")
                actions.append("item")
                actions.append("next_tab")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_BACK", 4):
                actions.append("camera")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_GUIDE", 5):
                actions.append("stereo_toggle")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_START", 6):
                actions.append("pause")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_LEFTSTICK", 7):
                self.hold_manual = True
                actions.append("reset")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_RIGHTSTICK", 8):
                actions.append("stereo_toggle")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_DPAD_UP", 11):
                self.hat_y = 1
                actions.append("nav_up")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_DPAD_DOWN", 12):
                self.hat_y = -1
                actions.append("nav_down")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_DPAD_LEFT", 13):
                self.hat_x = -1
                actions.append("nav_left")
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_DPAD_RIGHT", 14):
                self.hat_x = 1
                actions.append("nav_right")
            return actions

        if etype == c_bup:
            btn = ev.button
            if btn in (getattr(pygame, "CONTROLLER_BUTTON_DPAD_UP", 11), getattr(pygame, "CONTROLLER_BUTTON_DPAD_DOWN", 12)):
                self.hat_y = 0
            elif btn in (getattr(pygame, "CONTROLLER_BUTTON_DPAD_LEFT", 13), getattr(pygame, "CONTROLLER_BUTTON_DPAD_RIGHT", 14)):
                self.hat_x = 0
            elif btn == getattr(pygame, "CONTROLLER_BUTTON_LEFTSTICK", 7):
                self.hold_manual = False
            return actions

        # 2. Fallback Generic SDL Joystick events (ignore if this device is already handled as Controller!)
        iid = getattr(ev, "instance_id", None)
        if iid is not None and iid in self.controller_jids:
            return actions

        if etype == pygame.JOYAXISMOTION:
            ax = ev.axis
            val = max(-1.0, min(1.0, float(ev.value)))
            if ax == 0:
                self.lx = _apply_deadzone(val, 0.20)
            elif ax == 1:
                self.ly = -_apply_deadzone(val, 0.20)
            elif ax == 2:
                # Some generic pads map right-stick X on axis 2 or LT on axis 2
                joy = self.joysticks.get(iid)
                n_axes = joy.get_numaxes() if joy is not None else 4
                if n_axes >= 6:
                    self.lt = _norm_trigger(val)
                    self.hold_manual = self.lt > 0.45
                else:
                    self.rx = _apply_deadzone(val, 0.22)
                    self._check_right_stick_flick(actions)
            elif ax == 3:
                joy = self.joysticks.get(iid)
                n_axes = joy.get_numaxes() if joy is not None else 4
                if n_axes >= 6:
                    self.rx = _apply_deadzone(val, 0.22)
                    self._check_right_stick_flick(actions)
                else:
                    self.ry = -_apply_deadzone(val, 0.22)
                    self._check_right_stick_flick(actions)
            elif ax == 4:
                self.ry = -_apply_deadzone(val, 0.22)
                self._check_right_stick_flick(actions)
            elif ax == 5:
                self.rt = _norm_trigger(val)
                if self.rt > 0.55 and not self._rt_primed:
                    self._rt_primed = True
                    actions.append("ollie")
                elif self.rt < 0.25:
                    self._rt_primed = False
            return actions

        if etype == pygame.JOYHATMOTION:
            hx, hy = ev.value
            if hx < 0 and self.hat_x >= 0:
                actions.append("nav_left")
            elif hx > 0 and self.hat_x <= 0:
                actions.append("nav_right")
            if hy > 0 and self.hat_y <= 0:
                actions.append("nav_up")
            elif hy < 0 and self.hat_y >= 0:
                actions.append("nav_down")
            self.hat_x = int(hx)
            self.hat_y = int(hy)
            return actions

        if etype == pygame.JOYBUTTONDOWN:
            btn = ev.button
            if btn == 0:
                actions.append("ollie")
                actions.append("confirm")
            elif btn == 1:
                actions.append("shuvit")
                actions.append("back")
            elif btn == 2:
                actions.append("kickflip")
                actions.append("item")
            elif btn == 3:
                actions.append("heelflip")
            elif btn == 4:
                actions.append("heelflip")
                actions.append("prev_tab")
            elif btn == 5:
                actions.append("kickflip")
                actions.append("item")
                actions.append("next_tab")
            elif btn == 6:
                actions.append("camera")
            elif btn == 7:
                actions.append("pause")
            elif btn == 8:
                actions.append("stereo_toggle")
            elif btn in (9, 10):
                actions.append("reset")
            return actions

        return actions
