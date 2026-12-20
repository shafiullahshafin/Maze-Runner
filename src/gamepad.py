"""Gamepad support. Controller input is translated into the keyboard events the
scenes already understand, so every screen works with a controller for free.

Uses SDL's GameController API, which gives a standard layout (Xbox-style
names) for most controllers on every platform:
  D-pad / left stick  -> arrow keys
  A                   -> Enter (select)
  B / Back            -> Backspace (back, delete a character)
  Start               -> P (pause)
"""

import logging

import pygame

try:
    from pygame._sdl2 import controller as sdl_controller
except Exception:  # pragma: no cover - very old pygame builds
    sdl_controller = None

AXIS_THRESHOLD = 0.55 * 32767

BUTTON_KEYS = {}
if sdl_controller is not None:
    BUTTON_KEYS = {
        pygame.CONTROLLER_BUTTON_DPAD_UP: pygame.K_UP,
        pygame.CONTROLLER_BUTTON_DPAD_DOWN: pygame.K_DOWN,
        pygame.CONTROLLER_BUTTON_DPAD_LEFT: pygame.K_LEFT,
        pygame.CONTROLLER_BUTTON_DPAD_RIGHT: pygame.K_RIGHT,
        pygame.CONTROLLER_BUTTON_A: pygame.K_RETURN,
        pygame.CONTROLLER_BUTTON_B: pygame.K_BACKSPACE,
        pygame.CONTROLLER_BUTTON_BACK: pygame.K_BACKSPACE,
        pygame.CONTROLLER_BUTTON_START: pygame.K_p,
    }


def key_event(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0)


class Gamepads:
    def __init__(self):
        self.pads = {}
        self.axis_state = {}
        self.available = False
        if sdl_controller is None:
            return
        try:
            sdl_controller.init()
            self.available = True
            for i in range(sdl_controller.get_count()):
                self._open(i)
        except Exception:
            logging.warning("Gamepad support unavailable", exc_info=True)

    @property
    def connected(self):
        return bool(self.pads)

    def _open(self, index):
        try:
            if sdl_controller.is_controller(index):
                pad = sdl_controller.Controller(index)
                self.pads[pad.as_joystick().get_instance_id()] = pad
                logging.info("Gamepad connected: %s", pad.name)
        except Exception:
            logging.warning("Could not open gamepad %s", index, exc_info=True)

    def translate(self, e):
        """Returns a list of keyboard events for a controller event, or None
        if the event has nothing to do with controllers."""
        if not self.available:
            return None
        if e.type == pygame.CONTROLLERDEVICEADDED:
            self._open(e.device_index)
            return []
        if e.type == pygame.CONTROLLERDEVICEREMOVED:
            self.pads.pop(e.instance_id, None)
            return []
        if e.type == pygame.CONTROLLERBUTTONDOWN:
            key = BUTTON_KEYS.get(e.button)
            return [key_event(key)] if key else []
        if e.type == pygame.CONTROLLERAXISMOTION:
            if e.axis == pygame.CONTROLLER_AXIS_LEFTX:
                keys = (pygame.K_LEFT, pygame.K_RIGHT)
            elif e.axis == pygame.CONTROLLER_AXIS_LEFTY:
                keys = (pygame.K_UP, pygame.K_DOWN)
            else:
                return []
            direction = -1 if e.value < -AXIS_THRESHOLD else 1 if e.value > AXIS_THRESHOLD else 0
            state_key = (getattr(e, "instance_id", 0), e.axis)
            previous = self.axis_state.get(state_key, 0)
            self.axis_state[state_key] = direction
            if direction and direction != previous:   # fire once per push
                return [key_event(keys[0] if direction < 0 else keys[1])]
            return []
        if e.type in (pygame.CONTROLLERBUTTONUP, pygame.CONTROLLERDEVICEREMAPPED):
            return []
        return None
