#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
token_pace_check.py — トークン見張り 層A（ゼロトークン検知スクリプト）雛形

役割:
  - 公式メーターの読み取り結果（JSON）を受け取り、週枠のペースを計算する
  - 状態を status.json / status.md に書き出し、履歴を history.jsonl に積む
  - 平常時は黙って終了する（exit 0 / wake しない）
  - 注意・警告レベルのときだけ、エージェントを起こすための合図を出す

設計の要点（節約のため）:
  - このスクリプト自体は AI を一切呼ばない。判断が要る場面だけエージェントへ渡す
  - 時刻計算はタイムゾーン辞書に頼らず、固定オフセット（既定 UTC+9）の算術で行う
    （環境によって tz データ解決がずれ、リセット時刻が 9 時間ずれる実測バグがあったため）

使い方:
  1. meter.json を用意する。形式:
       {"usage_pct": 42.0, "reset_at": "2027-01-06T23:21:00+09:00",
        "week_start": "2026-12-31T23:21:00+09:00",
        "extra_pool_pct": 55.0}
     meter.json の作り方は環境ごとに違う（Muse では subscription-status の
     出力をエージェント側のセットアップ時にこの形へ変換する小さな取得スクリプトを
     用意する）。この雛形は「計算と判定」の担当。
  2. python3 token_pace_check.py --meter meter.json --state-dir ./token-watch
  3. 判定が caution / warning のときだけ stdout に WAKE 行を出し exit code 2 を返す。
     フック側はそれを見てエージェントを起こす。平常時は exit 0 で無音。

閾値（実運用で使っている値）:
  - caution: 到達予測 >= 90% が続く、またはペース比 >= 1.2 が 2 回連続
  - warning: 到達予測 > 100%、または週の半分時点で使用率 >= 60%
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))  # 固定オフセット。必要なら config で変更


def now_jst():
    return datetime.now(JST)


def parse_iso(s):
    return datetime.fromisoformat(s)


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meter", required=True, help="meter.json のパス")
    ap.add_argument("--state-dir", required=True, help="状態ファイルの置き場")
    args = ap.parse_args()

    os.makedirs(args.state_dir, exist_ok=True)
    meter = load_json(args.meter)
    if not meter:
        print("meter.json が読めません", file=sys.stderr)
        return 1

    usage = float(meter["usage_pct"])
    start = parse_iso(meter["week_start"])
    reset = parse_iso(meter["reset_at"])
    now = now_jst()

    total = (reset - start).total_seconds()
    elapsed = (now - start).total_seconds()
    elapsed_ratio = max(0.0, min(1.0, elapsed / total)) if total > 0 else 0.0
    pace_ratio = (usage / 100.0) / elapsed_ratio if elapsed_ratio > 0 else 0.0
    projection = usage / elapsed_ratio if elapsed_ratio > 0 else usage

    status_path = os.path.join(args.state_dir, "status.json")
    prev = load_json(status_path, {}) or {}
    prev_level = prev.get("level", "none")
    prev_pace_high = int(prev.get("pace_high_streak", 0))
    pace_high_streak = prev_pace_high + 1 if pace_ratio >= 1.2 else 0

    level = "none"
    if projection > 100.0 or (elapsed_ratio >= 0.5 and usage >= 60.0):
        level = "warning"
    elif projection >= 90.0 or pace_high_streak >= 2:
        level = "caution"

    status = {
        "checked_at": now.strftime("%Y-%m-%d %H:%M JST"),
        "usage_pct": usage,
        "elapsed_pct": round(elapsed_ratio * 100, 2),
        "pace_ratio": round(pace_ratio, 2),
        "projection_pct": round(projection, 1),
        "reset_at": meter["reset_at"],
        "extra_pool_pct": meter.get("extra_pool_pct"),
        "level": level,
        "pace_high_streak": pace_high_streak,
    }
    with open(status_path, "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2)
    with open(os.path.join(args.state_dir, "status.md"), "w", encoding="utf-8") as f:
        f.write("# トークン見張り（層A）状態\n\n")
        f.write(f"- 確認時刻: {status['checked_at']}\n")
        f.write(f"- 週枠使用率: {usage:g}%（経過 {status['elapsed_pct']}%、"
                f"ペース比 {status['pace_ratio']}、週末到達予測 {status['projection_pct']}%）\n")
        f.write(f"- 現在のレベル: {level}\n")
    with open(os.path.join(args.state_dir, "history.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(status, ensure_ascii=False) + "\n")

    # レベルが上がったときだけ起こす（同じ警告を毎回繰り返さない）
    order = {"none": 0, "caution": 1, "warning": 2}
    if order[level] > order.get(prev_level, 0):
        print(f"WAKE level={level} usage={usage}% projection={status['projection_pct']}%")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
