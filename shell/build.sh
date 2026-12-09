#!/usr/bin/env bash
# Build the wall-e native macOS shell (Step 29)
set -euo pipefail
swiftc WallE.swift -framework Cocoa -framework ApplicationServices -o WallE
echo "Built: ./WallE"
