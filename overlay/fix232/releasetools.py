# Copyright (C) 2016 The CyanogenMod Project
# Copyright (C) 2017 The LineageOS Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# local (232): the zip shows what it installs and what it is doing. TWRP's install console uses
# a monospaced font (DroidSansMono) with room for about 55 characters on the G4's 1080 px screen,
# so every line here stays under 48. ui_print() strings are edify strings: no double quotes and
# no backslashes in them (Print() does not escape), so the art uses neither and property values
# are cleaned.

WIDTH = 46

# The LineageOS mark (a circle on a line, a small circle at each end) and its name
LOGO = [
    "                    _.---._",
    "                  .'       '.",
    "       O---------(           )---------O",
    "                  '.       .'",
    "                    '-----'",
    "",
    "               L I N E A G E O S",
]


def _prop(info, name):
  """A build property from any partition's build.prop, or '?'."""
  for part in ("product", "system", "system_ext", "vendor", "odm"):
    props = info.info_dict.get(part + ".build.prop")
    if props is None:
      continue
    try:
      value = props.GetProp(name)
    except Exception:  # pylint: disable=broad-except
      value = None
    if value:
      return value.replace('"', "'").replace("\\", "/")
  return "?"


def _print(info, text=""):
  info.script.Print(text)


def _rule(info, char="="):
  _print(info, " " + char * WIDTH)


def FullOTA_InstallBegin(info):
  _print(info)
  _rule(info)
  for line in LOGO:
    _print(info, line)
  _print(info)
  _print(info, "   LineageOS %s for the Moto G4 / G4 Plus" % _prop(info, "ro.lineage.build.version"))
  _rule(info, "-")
  _print(info, "   Version   %s" % _prop(info, "ro.lineage.version"))
  _print(info, "   Android   %s" % _prop(info, "ro.build.version.release"))
  _print(info, "   Security  %s" % _prop(info, "ro.build.version.security_patch"))
  _print(info, "   Built     %s" % _prop(info, "ro.build.date"))
  _print(info, "   Kernel    3.10 (msm8952)")
  _print(info, "   Source    github.com/loque036/athene-port-kit")
  _rule(info)
  _print(info)
  _print(info, " This zip writes three partitions:")
  _print(info, "   1. system  Android, apps, Motorola blobs")
  _print(info, "   2. oem     LineageOS product apps")
  _print(info, "   3. boot    kernel and ramdisk")
  _print(info, " It takes a few minutes. Do not unplug or")
  _print(info, " reboot until it says Done.")
  _print(info)
  _print(info, " >> Writing system...")


def FullOTA_PostValidate(info):
  _print(info, " >> Writing boot (kernel)...")


def IncrementalOTA_InstallEnd(info):
  ReplaceDeviceConfig(info)


def FullOTA_InstallEnd(info):
  ReplaceDeviceConfig(info)
  _print(info)
  _rule(info)
  _print(info, "   Done: LineageOS is installed.")
  _print(info)
  _print(info, "   Google apps: install the GApps zip now,")
  _print(info, "   before the first boot.")
  _print(info, "   First boot takes a few minutes.")
  _rule(info)
  _print(info)


def ReplaceDeviceConfig(info):
  info.script.AppendExtra('ui_print("Checking DTV support");')
  info.script.AppendExtra('run_program("/sbin/sh", "/system/vendor/bin/check_features.sh");')
