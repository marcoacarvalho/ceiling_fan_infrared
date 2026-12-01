"""Command codes for the generic 14-key E27 fan light remote control."""

from enum import IntEnum, unique

from infrared_protocols.commands import Command
from infrared_protocols.commands.nec import NECCommand


@unique
class E27FanLightCode(IntEnum):
    """IR command codes for the generic 14-key E27 fan light remote control.

    The remote ships with unbranded E27 screw-in fan lights and has 14 keys; this
    table covers the four keys that control the fan. The light, timer, natural
    wind and M keys are not mapped yet.
    """

    FAN_TOGGLE = 0x09
    FAN_LOW = 0x03
    FAN_MEDIUM = 0x07
    FAN_HIGH = 0x0B

    def to_command(self, repeat_count: int = 0) -> Command:
        """Build a NEC command."""
        return NECCommand(
            address=0xFE01,
            command=self.value,
            repeat_count=repeat_count,
        )
