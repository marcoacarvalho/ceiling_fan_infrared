# E27 Fan Light Infrared

Custom Home Assistant integration to control the fan of an E27 screw-in fan light using its 14-key infrared remote and an infrared emitter already configured in Home Assistant.

> This is a custom integration, not an official Home Assistant integration.

## Supported devices

This integration supports E27 screw-in fan lights and similar ceiling fans that ship with the widespread 14-key generic infrared remote. They are sold as unbranded products and under many different brand names, mostly through marketplaces such as AliExpress, Amazon and eBay, and they all share the same remote.

The remote has 14 keys. This integration currently uses the 4 keys that control the fan: a fan toggle and three fan speeds. The remote light keys and timer/natural wind/M keys are not supported yet. Remotes for RGB-light models use a different code set and are not supported.

## Prerequisites

- Home Assistant 2026.12.0 or newer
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

## Behavior and limitations

- Infrared is one-way: the fan cannot report its actual state. The integration assumes state based on commands it sends.
- The 14-key remote uses a single toggle key for on/off. Turning the fan on or off always sends the toggle command because the assumed state can become stale if the physical remote is used.
- Until the first command is sent, the on/off state is unknown. After that, assumed state and last known speed are remembered across restarts/reloads.
- Setting speed to 0% turns the fan off.
- Each infrared emitter can control only one E27 fan light in this integration.
- The light is not supported yet.

## Troubleshooting

- Make sure the infrared emitter entity exists and is available.
- Point the IR LED at the fan light and remove obstructions; bright sunlight can reduce IR range.
- If the emitter entity ID changed, use the integration **Reconfigure** option.

## Development

This repository is structured as a Home Assistant custom integration:

```text
custom_components/ceiling_fan_infrared/
```

Issues and pull requests are welcome.
