#!/usr/bin/env bash
# Telecharge les klines 1m mensuelles publiques de Binance (data.binance.vision), sequentiellement.
set -uo pipefail
DEST=/home/user/Iabotf/data/binance/spot
for S in BTCUSDT ETHUSDT; do
  mkdir -p "$DEST/$S"
  for y in 2019 2020 2021 2022 2023 2024 2025 2026; do
    for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
      f="$S-1m-$y-$m.zip"
      [ -s "$DEST/$S/$f" ] && continue
      code=$(curl -s -o "$DEST/$S/$f" -w "%{http_code}" --max-time 120 "https://data.binance.vision/data/spot/monthly/klines/$S/1m/$f")
      if [ "$code" != "200" ]; then rm -f "$DEST/$S/$f"; echo "$S $y-$m -> $code"; fi
    done
  done
done
echo "binance done"; du -sh "$DEST"
