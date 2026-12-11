# local (217): the flashlight strength slider changed nothing while the torch was on.
# The qpnp-flash driver rewrites the torch current registers on every switch write, but the
# PMIC only takes a new torch current when the strobe is enabled; with the strobe already on
# the light stays at the old level. 171 v2 worked around it from user space with a full
# switch off/on (20 ms dark gap: visible strobing), 171 v3 dropped that and the level stopped
# changing. Now the driver itself disables the strobe before it writes the new current when
# the torch is already on, and enables it again a few register writes later.
# Run from /src.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

TAG = "217"
F = "kernel/motorola/athene/drivers/leds/leds-qpnp-flash.c"
edit(TAG, F,
     "\tif (flash_node->type == TORCH) {\n"
     "\t\trc = qpnp_led_masked_write(led->spmi_dev,\n"
     "\t\t\tFLASH_LED_UNLOCK_SECURE(led->base),\n",
     "\tif (flash_node->type == TORCH) {\n"
     "\t\t/*\n"
     "\t\t * local (217): the PMIC latches a new torch current only when the\n"
     "\t\t * strobe is enabled. If the torch is already on, drop the strobe\n"
     "\t\t * here; it is enabled again below, after the current registers.\n"
     "\t\t */\n"
     "\t\tif (flash_node->flash_on && flash_node->id == FLASH_LED_SWITCH) {\n"
     "\t\t\trc = qpnp_led_masked_write(led->spmi_dev,\n"
     "\t\t\t\tFLASH_LED_STROBE_CTRL(led->base),\n"
     "\t\t\t\tFLASH_STROBE_MASK | FLASH_LED_STROBE_TYPE_HW,\n"
     "\t\t\t\tFLASH_LED_DISABLE);\n"
     "\t\t\tif (rc) {\n"
     "\t\t\t\tdev_err(&led->spmi_dev->dev,\n"
     "\t\t\t\t\t\"Strobe re-arm failed\\n\");\n"
     "\t\t\t\tgoto exit_flash_led_work;\n"
     "\t\t\t}\n"
     "\t\t}\n"
     "\n"
     "\t\trc = qpnp_led_masked_write(led->spmi_dev,\n"
     "\t\t\tFLASH_LED_UNLOCK_SECURE(led->base),\n",
     mark="local (217)")
