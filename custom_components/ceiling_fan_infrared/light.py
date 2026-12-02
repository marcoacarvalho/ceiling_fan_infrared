"""Light platform for the E27 Fan Light Infrared integration."""

import asyncio
from typing import Any, ClassVar, Self, override

from homeassistant.components.infrared import InfraredEmitterConsumerEntity
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ColorMode,
    LightEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import ExtraStoredData, RestoreEntity

from .codes import E27FanLightCode
from .const import CONF_INFRARED_ENTITY_ID
from .entity import CeilingFanIrBaseEntity

PARALLEL_UPDATES = 1

# The remote has no absolute brightness or color temperature commands, only a
# key that steps one level up or down. The integration assumes a fixed number
# of levels and keeps track of the level it last stepped to. The 14-key remote
# takes 17 brightness steps between the lowest and highest level and 23 color
# temperature steps between the warmest and coolest level.
BRIGHTNESS_LEVELS = 18
COLOR_TEMP_LEVELS = 24
MIN_COLOR_TEMP_KELVIN = 2700
MAX_COLOR_TEMP_KELVIN = 6500

# A short gap gives the receiver time to process each key before the next one.
STEP_DELAY = 0.2

# Extra presses when driving to an end. The remote clamps at the ends, so the
# extra presses are harmless, and they cover an occasional dropped IR frame.
HOMING_OVERSHOOT = 4


def _brightness_to_level(brightness: int) -> int:
    """Map a Home Assistant brightness to an assumed remote level."""
    level = 1 + round((brightness - 1) * (BRIGHTNESS_LEVELS - 1) / 254)
    return max(1, min(BRIGHTNESS_LEVELS, level))


def _level_to_brightness(level: int) -> int:
    """Map an assumed remote level to a Home Assistant brightness."""
    return 1 + round((level - 1) * 254 / (BRIGHTNESS_LEVELS - 1))


def _kelvin_to_level(kelvin: int) -> int:
    """Map a color temperature to an assumed remote level, warm to cool."""
    ratio = (kelvin - MIN_COLOR_TEMP_KELVIN) / (
        MAX_COLOR_TEMP_KELVIN - MIN_COLOR_TEMP_KELVIN
    )
    level = round(ratio * (COLOR_TEMP_LEVELS - 1))
    return max(0, min(COLOR_TEMP_LEVELS - 1, level))


def _level_to_kelvin(level: int) -> int:
    """Map an assumed remote level to a color temperature."""
    ratio = level / (COLOR_TEMP_LEVELS - 1)
    return round(
        MIN_COLOR_TEMP_KELVIN + ratio * (MAX_COLOR_TEMP_KELVIN - MIN_COLOR_TEMP_KELVIN)
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the light platform from a config entry."""
    async_add_entities(
        [CeilingFanIrLightEntity(entry, entry.data[CONF_INFRARED_ENTITY_ID])]
    )


class CeilingFanIrLightRestoreData(ExtraStoredData):
    """Assumed state of the light, stored independently of availability."""

    def __init__(
        self,
        is_on: bool | None,
        brightness: int | None,
        color_temp_kelvin: int | None,
    ) -> None:
        """Initialize the stored state."""
        self.is_on = is_on
        self.brightness = brightness
        self.color_temp_kelvin = color_temp_kelvin

    @override
    def as_dict(self) -> dict[str, Any]:
        """Return a dict representation of the stored state."""
        return {
            "is_on": self.is_on,
            "brightness": self.brightness,
            "color_temp_kelvin": self.color_temp_kelvin,
        }

    @classmethod
    def from_dict(cls, restored: dict[str, Any]) -> Self | None:
        """Initialize the stored state from a dict."""
        try:
            is_on = restored["is_on"]
            brightness = restored["brightness"]
            color_temp_kelvin = restored["color_temp_kelvin"]
        except KeyError:
            return None
        if is_on is not None and not isinstance(is_on, bool):
            return None
        if brightness is not None and not isinstance(brightness, int):
            return None
        if color_temp_kelvin is not None and not isinstance(color_temp_kelvin, int):
            return None
        return cls(is_on, brightness, color_temp_kelvin)


class CeilingFanIrLightEntity(
    CeilingFanIrBaseEntity, InfraredEmitterConsumerEntity, LightEntity, RestoreEntity
):
    """Represents the light of an E27 screw-in fan light controlled by infrared.

    The 14-key remote has a single key to toggle the light on and off, plus
    relative keys for brightness and color temperature. Because infrared is
    one-way, the on/off state and the brightness and color temperature are
    assumed from the commands sent.
    """

    _attr_assumed_state = True
    _attr_color_mode = ColorMode.COLOR_TEMP
    _attr_max_color_temp_kelvin = MAX_COLOR_TEMP_KELVIN
    _attr_min_color_temp_kelvin = MIN_COLOR_TEMP_KELVIN
    _attr_supported_color_modes: ClassVar[set[ColorMode]] = {ColorMode.COLOR_TEMP}
    _attr_translation_key = "light"

    def __init__(self, entry: ConfigEntry, infrared_entity_id: str) -> None:
        """Initialize the entity."""
        super().__init__(entry)
        self._infrared_emitter_entity_id = infrared_entity_id
        self._attr_unique_id = f"{entry.entry_id}_light"

    @override
    async def async_added_to_hass(self) -> None:
        """Restore the assumed state from the extra restore data."""
        await super().async_added_to_hass()
        if (extra_data := await self.async_get_last_extra_data()) is not None and (
            restored := CeilingFanIrLightRestoreData.from_dict(extra_data.as_dict())
        ) is not None:
            self._attr_is_on = restored.is_on
            self._attr_brightness = restored.brightness
            self._attr_color_temp_kelvin = restored.color_temp_kelvin

    @property
    @override
    def extra_restore_state_data(self) -> CeilingFanIrLightRestoreData:
        """Return the assumed state to restore, whatever the availability is."""
        return CeilingFanIrLightRestoreData(
            self._attr_is_on,
            self._attr_brightness,
            self._attr_color_temp_kelvin,
        )

    @property
    @override
    def is_on(self) -> bool | None:
        """Return the assumed on/off state."""
        return self._attr_is_on

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on, optionally with a brightness or color temperature."""
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        color_temp_kelvin = kwargs.get(ATTR_COLOR_TEMP_KELVIN)

        if brightness == 0:
            await self.async_turn_off()
            return

        if brightness is None and color_temp_kelvin is None:
            await self._send_command(E27FanLightCode.LIGHT_TOGGLE.to_command())
            self._attr_is_on = True
            self.async_write_ha_state()
            return

        # The remote has no absolute brightness or color temperature command,
        # so the light is toggled on first if it is assumed to be off.
        if self._attr_is_on is not True:
            await self._send_command(E27FanLightCode.LIGHT_TOGGLE.to_command())
            self._attr_is_on = True

        if color_temp_kelvin is not None:
            await self._async_set_color_temp(color_temp_kelvin)
        if brightness is not None:
            await self._async_set_brightness(brightness)

        self.async_write_ha_state()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off."""
        await self._send_command(E27FanLightCode.LIGHT_TOGGLE.to_command())
        self._attr_is_on = False
        self.async_write_ha_state()

    async def _async_send_steps(self, code: E27FanLightCode, steps: int) -> None:
        """Send the same key several times, leaving time between presses."""
        for index in range(steps):
            if index:
                await asyncio.sleep(STEP_DELAY)
            await self._send_command(code.to_command())

    async def _async_set_brightness(self, brightness: int) -> None:
        """Step the brightness to the requested value."""
        target_level = _brightness_to_level(brightness)

        if self._attr_brightness is None:
            # The physical level is unknown. The remote steps one level at a
            # time and clamps at the ends, so drive the light to the nearest end
            # first and then step to the target. This makes the result correct
            # even when the light already has a brightness set by the remote.
            if target_level - 1 <= BRIGHTNESS_LEVELS - target_level:
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_BRIGHTNESS_DOWN,
                    BRIGHTNESS_LEVELS - 1 + HOMING_OVERSHOOT,
                )
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_BRIGHTNESS_UP, target_level - 1
                )
            else:
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_BRIGHTNESS_UP,
                    BRIGHTNESS_LEVELS - 1 + HOMING_OVERSHOOT,
                )
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_BRIGHTNESS_DOWN,
                    BRIGHTNESS_LEVELS - target_level,
                )
        else:
            current_level = _brightness_to_level(self._attr_brightness)
            if target_level > current_level:
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_BRIGHTNESS_UP,
                    target_level - current_level,
                )
            elif target_level < current_level:
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_BRIGHTNESS_DOWN,
                    current_level - target_level,
                )

        self._attr_brightness = _level_to_brightness(target_level)

    async def _async_set_color_temp(self, color_temp_kelvin: int) -> None:
        """Step the color temperature to the requested value."""
        clamped = max(
            MIN_COLOR_TEMP_KELVIN,
            min(MAX_COLOR_TEMP_KELVIN, color_temp_kelvin),
        )
        target_level = _kelvin_to_level(clamped)

        if self._attr_color_temp_kelvin is None:
            # The physical level is unknown. Drive the light to the nearest end
            # first, then step to the target, so the result is correct even when
            # the light already has a color temperature set by the remote.
            if target_level <= (COLOR_TEMP_LEVELS - 1) - target_level:
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_COLOR_WARMER,
                    COLOR_TEMP_LEVELS - 1 + HOMING_OVERSHOOT,
                )
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_COLOR_COOLER, target_level
                )
            else:
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_COLOR_COOLER,
                    COLOR_TEMP_LEVELS - 1 + HOMING_OVERSHOOT,
                )
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_COLOR_WARMER,
                    (COLOR_TEMP_LEVELS - 1) - target_level,
                )
        else:
            current_level = _kelvin_to_level(self._attr_color_temp_kelvin)
            if target_level > current_level:
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_COLOR_COOLER,
                    target_level - current_level,
                )
            elif target_level < current_level:
                await self._async_send_steps(
                    E27FanLightCode.LIGHT_COLOR_WARMER,
                    current_level - target_level,
                )

        self._attr_color_temp_kelvin = _level_to_kelvin(target_level)
