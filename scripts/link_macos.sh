#!/usr/bin/env bash

# Set up files for MacOS

set -euo pipefail
IFS=$'\n\t'

mkdir -p ~/Library/Preferences/pnpm/
ln -s ~/.dotfiles/files/config/pnpm/config.yaml ~/Library/Preferences/pnpm/config.yaml

mkdir -p ~/Library/KeyBindings/
ln -s ~/.dotfiles/files/DefaultKeyBinding.dict ~/Library/KeyBindings/DefaultKeyBinding.dict
