#!/usr/bin/env bash

set -euxo pipefail
IFS=$'\n\t'

sudo add-apt-repository "deb http://archive.ubuntu.com/ubuntu $(lsb_release -sc) main universe restricted multiverse"
sudo apt update
sudo apt upgrade -y
# shellcheck disable=SC2006,SC2046
sudo apt install -y \
    direnv      `: directory-specific environments` \
    iotop       `: top for disk I/O` \
    iftop       `: top for network I/O` \
    jq          `: parse and prettify json` \
    htop        `: better top` \
    ngrep       `: read network traffic` \
    nmap        `: network map` \
    neovim      `: better vim` \
    tmux        `: terminal multiplexer` \
    traceroute  `: find network hops to an IP` \
    tree        `: recursive ls` \
    vim         `: editor of choice` \
    whois       `: lookup domain ownership` \
    yq          `: parse and prettify yaml` \
    zip         `: when gzip fails`

# Unattended upgrades
sudo pro config set apt_news=false

# Set time zone
sudo timedatectl set-timezone America/Los_Angeles
echo "America/Los_Angeles" | sudo tee /etc/timezone
sudo dpkg-reconfigure --frontend noninteractive tzdata
sudo locale-gen en_US en_US.UTF-8
sudo dpkg-reconfigure --frontend noninteractive locales

# RVM (takes a long time)
# gpg --keyserver hkp://keys.gnupg.net --recv-keys 409B6B1796C275462A1703113804BB82D39DC0E3
# curl -sSL https://get.rvm.io | bash -s stable --ruby
# sudo apt install ruby-dev # Fixes mkmf errors
# sudo apt install libgmp3-dev # Fixes installing json gem

# Git
# Install a more recent version of git than is bundled with Ubuntu
sudo add-apt-repository ppa:git-core/ppa
sudo apt install git

# Node.js
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
nvm install --lts
curl -fsSL https://get.pnpm.io/install.sh | sh -

# Python/pip/virtualenv
curl https://pyenv.run | bash
# shellcheck disable=SC2006,SC2046
sudo apt install -y \
    libreadline-dev `: GNU readline for compiling` \
    liblzma-dev     `: XZ Utils for compiling` \
    libffi-dev      `: FFI for compiling`

# Install Go
# Using https://go.dev/doc/install because longsleep/golang-backports is out of date
# wget https://go.dev/dl/go1.25.0.linux-arm64.tar.gz
# sudo rm -rf /usr/local/go
# sudo tar -C /usr/local -xzf go1.25.0.linux-arm64.tar.gz

# Install Docker
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources > /dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(lsb_release -cs)
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt-get install docker-ce docker-ce-cli containerd.io docker-compose-plugin

# Install firefox
sudo add-apt-repository ppa:mozillateam/ppa
sudo apt install firefox
