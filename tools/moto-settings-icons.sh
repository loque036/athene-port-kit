#!/bin/bash
# Moto Settings icons: the Motorola logo, flat white for the settings menu, blue for the app.
# Outline from Simple Icons (simpleicons.org, CC0); the logo is a trademark of Motorola.
set -e; cd "${1:-.}"; T=$(mktemp -d)
L="M12 0C5.373 0 0 5.373 0 12s5.373 12 12 12 12-5.373 12-12C24.002 5.375 18.632.002 12.007 0H12zm7.327 18.065s-.581-2.627-1.528-4.197c-.514-.857-1.308-1.553-2.368-1.532-.745 0-1.399.423-2.2 1.553-.469.77-.882 1.573-1.235 2.403 0 0-.29-.675-.63-1.343a8.038 8.038 0 0 0-.605-1.049c-.804-1.13-1.455-1.539-2.2-1.553-1.049-.021-1.854.675-2.364 1.528-.948 1.574-1.528 4.197-1.528 4.197h-.864l4.606-15.12 3.56 11.804.024.021.024-.021 3.56-11.804 4.61 15.113h-.862z"
logo() { convert -size 1024x1024 xc:black -fill white -draw "fill-rule evenodd translate $1,$1 scale $2,$2 path '$L'" $T/mask.png
  convert -size 1024x1024 xc:"$3" $T/mask.png -alpha off -compose CopyOpacity -composite $4; }
logo 152 30 white $T/menu.png
for d in mdpi:32 hdpi:48 xhdpi:64 xxhdpi:96; do mkdir -p menu/drawable-${d%:*}; convert $T/menu.png -filter Lanczos -resize ${d#*:}x${d#*:} -strip PNG32:menu/drawable-${d%:*}/ic_settings_moto.png; done
logo 56 38 '#0099CC' $T/blue.png
convert -size 1024x1024 xc:none -fill white -draw 'circle 512,512 512,64' $T/blue.png -composite $T/app.png
for d in mdpi:48 hdpi:72 xhdpi:96 xxhdpi:144; do mkdir -p app/drawable-${d%:*}; convert $T/app.png -filter Lanczos -resize ${d#*:}x${d#*:} -strip PNG32:app/drawable-${d%:*}/ic_launcher.png; done
rm -r $T
