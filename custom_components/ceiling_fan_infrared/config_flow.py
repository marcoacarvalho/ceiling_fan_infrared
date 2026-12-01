"""Config flow for the E27 Fan Light Infrared integration."""

from typing import Any, override

try:
    import probatio as cv
except ImportError:
    import voluptuous as cv

from homeassistant.components import infrared
from homeassistant.components.infrared import DOMAIN as INFRARED_DOMAIN
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig

from .const import CONF_INFRARED_ENTITY_ID, DOMAIN


def _emitter_schema(emitter_entity_ids: list[str]) -> cv.Schema:
    """Return the infrared emitter selection schema."""
    return cv.Schema(
        {
            cv.Required(CONF_INFRARED_ENTITY_ID): EntitySelector(
                EntitySelectorConfig(
                    domain=INFRARED_DOMAIN, include_entities=emitter_entity_ids
                )
            )
        }
    )


class CeilingFanIrConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for E27 Fan Light Infrared."""

    VERSION = 1

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        emitter_entity_ids = infrared.async_get_emitters(self.hass)
        if not emitter_entity_ids:
            return self.async_abort(reason="no_infrared_emitters")

        if user_input is not None:
            emitter_entity_id = user_input[CONF_INFRARED_ENTITY_ID]
            await self.async_set_unique_id(emitter_entity_id)
            self._abort_if_unique_id_configured()

            ent_reg = er.async_get(self.hass)
            entry = ent_reg.async_get(emitter_entity_id)
            emitter_name = (
                entry.name or entry.original_name or emitter_entity_id
                if entry
                else emitter_entity_id
            )
            return self.async_create_entry(
                title=f"E27 fan light via {emitter_name}",
                data=user_input,
            )

        return self.async_show_form(
            step_id="user",
            data_schema=_emitter_schema(emitter_entity_ids),
        )

    @override
    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguration of the infrared emitter."""
        entry = self._get_reconfigure_entry()
        emitter_entity_ids = infrared.async_get_emitters(self.hass)
        if not emitter_entity_ids:
            return self.async_abort(reason="no_infrared_emitters")

        if user_input is not None:
            emitter_entity_id = user_input[CONF_INFRARED_ENTITY_ID]
            self._async_abort_entries_match(
                {CONF_INFRARED_ENTITY_ID: emitter_entity_id}
            )
            return self.async_update_reload_and_abort(
                entry,
                unique_id=emitter_entity_id,
                data_updates=user_input,
            )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                _emitter_schema(emitter_entity_ids), entry.data
            ),
        )
