# E27 Fan Light Infrared

Custom Home Assistant integration to control the fan and light of an E27 screw-in fan light using its 14-key infrared remote and an infrared emitter already configured in Home Assistant.

> This is a custom integration, not an official Home Assistant integration.

## Supported devices

This integration supports E27 screw-in fan lights and similar ceiling fans that ship with the widespread 14-key generic infrared remote. They are sold as unbranded products and under many different brand names, mostly through marketplaces such as AliExpress, Amazon and eBay, and they all share the same remote.

![E27 screw-in fan light with its 14-key infrared remote](docs/images/ceiling-fan-remote.jpg)

The remote has 14 keys. This integration uses the 9 keys that control the fan and the light:

- Fan toggle and three fan speeds
- Light toggle
- Brightness up and down
- Color warmer and cooler

The timer (1 h, 2 h, 4 h) and M keys are not supported yet. Remotes for RGB-light models use a different code set and are not supported.

## Prerequisites

- Home Assistant 2026.11.0 or newer
- An [Infrared](https://www.home-assistant.io/integrations/infrared/) emitter entity already set up (for example, an ESPHome device with an IR LED pointed at the fan light)

## Installation

### HACS / Marketplace

1. Add this repository as a custom repository in HACS/Marketplace (category: Integration), or install it from the catalog if available.
2. Download the integration.
3. Restart Home Assistant if prompted.

### Manual

1. Copy `custom_components/ceiling_fan_infrared` into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.

## Setup

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ceiling_fan_infrared)

1. Go to **Settings** > **Devices & services**.
2. Select **Add integration**.
3. Search for **E27 Fan Light Infrared**.
4. Select the infrared emitter that points at your E27 fan light.

The integration creates two entities on one device: a fan and a light.

## Entities and behavior

Both entities use assumed state, because infrared is one-way and the fan light cannot report its actual state back to Home Assistant.

### Fan

- Turn on, turn off, and set one of the three speeds (33 %, 66 %, and 100 %).
- The remote has a single toggle key for on/off. Turning the fan on or off always sends the toggle command, because the assumed state can become stale if the physical remote is used.
- The last known speed is kept when the fan is turned off.
- Setting the speed to 0 % turns the fan off.
- Until the first command is sent, the on/off state and speed are unknown.

### Light

- Turn on, turn off, set the brightness, and set the color temperature.
- The remote has a single toggle key for on/off. Turning the light on or off always sends the toggle command.
- Brightness and color temperature are relative on the remote: each press of brightness up/down or color warmer/cooler steps one level. The integration tracks the assumed level and sends the required number of steps.
- The first time you change brightness or color temperature, the integration does not know the physical level. It drives the light to the nearest end of the range and then steps to the target, so the result is correct even if the light was set with the original remote. This sends several IR commands and can take a couple of seconds; later changes step directly.
- The remote has 18 brightness levels (17 presses between the lowest and highest level) and 13 color temperature levels (12 presses between the warmest and coolest level, 2700 K to 6500 K).
- The last known brightness and color temperature are kept when the light is turned off.
- Until the first command is sent, the on/off state, brightness and color temperature are unknown.

### Shared limitations

- If the fan light is also controlled with the original remote, Home Assistant is not aware of those changes and its assumed state can drift.
- Each infrared emitter can control only one E27 fan light in this integration.

## Troubleshooting

- HACS checks custom repositories for new releases every 48 hours. To see a new release immediately, open the integration in HACS and choose **Refresh information**.
- Make sure the infrared emitter entity exists and is available.
- Point the IR LED at the fan light and remove obstructions; bright sunlight can reduce IR range.
- If the emitter entity ID changed, use the integration **Reconfigure** option.
- If the brightness or color temperature slider does not reach the value you expect, the remote likely uses a different number of steps than the defaults. Open an issue with what you observe.

## Development

This repository is structured as a Home Assistant custom integration:

```text
custom_components/ceiling_fan_infrared/
```

Issues and pull requests are welcome.
