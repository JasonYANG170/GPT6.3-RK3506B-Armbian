#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
source "${SRC}/extensions/rkbin-tools.sh"

function fetch_sources_tools__rkbin_tools() {
	fetch_from_repo "https://github.com/armbian/rkbin" "rkbin-tools" "commit:4c487a6693403c13d852281edd6a4b883185bebc"
}
