# local (121): Android 17 libui requires gralloc 4 unless legacy_gralloc; athene is gralloc 2. Run from /src.
from fixlib24 import edit
edit("121", "device/motorola/athene/BoardConfig.mk",
     "# local (116): display config",
     "# local (121): gralloc 2 device\n$(call soong_config_set_bool,libui,legacy_gralloc,true)\n\n# local (116): display config",
     mark="# local (121)")
