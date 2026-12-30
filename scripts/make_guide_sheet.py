#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
トークン見張りアプリ作り方指南書シート生成スクリプト

指南書の中身をデータとして持ち、文字シート画像(PNG)を自動生成する。
AI生成は使わない（決まった処理はプログラムに任せる、の実践）。
使い方: python3 make_guide_sheet.py [出力PNGパス]
"""
import sys
from PIL import Image, ImageDraw, ImageFont

FONT_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

W = 1080
MARGIN = 72
CONTENT_W = W - MARGIN * 2
ORANGE = (240, 120, 0)
DARK = (40, 40, 40)
GRAY = (90, 90, 90)
BOX_BG = (255, 244, 230)
BOX_BORDER = (240, 120, 0)
LIGHT_LINE = (220, 220, 220)
WHITE = (255, 255, 255)

TITLE = "【トークン見張りアプリの作り方】"
SUBTITLE = "Museへの頼み方 指南書"
INTRO = (
    "ポイントは1つだけ。決まった確認はスクリプトに任せて、"
    "AIには考える仕事だけをさせること。"
    "うちで実際に作って回している「トークン見張り」の頼み方を、"
    "そのままコピペできる形で置いておきます。"
)

SECTIONS = [
    {
        "head": "1｜見張りはスクリプトに作らせる",
        "prompt": "「公式の使用量メーターを、スクリプトで定期的に読む見張りを作って。確認だけのときはAI（あなた）を起こさないで」",
        "notes": [
            "・確認はプログラムの仕事。AIが起きるのは異常のときだけ",
            "・前回の結果を保存して、差分だけを調べる形にする",
        ],
    },
    {
        "head": "2｜予測と通知のラインを決める",
        "prompt": "「前回の値を保存しておいて、増え方から週の終わりの到達予測を計算して。平常時は無音、予測90%で注意、100%を超えそうなら警告して」",
        "notes": [
            "・変化なし＝通知なし、が続くのが正常な状態",
            "・初回は今の状態を記録するだけにして、通知しない",
        ],
    },
    {
        "head": "3｜画面はファイルを読むだけにする",
        "prompt": "「結果はファイルに書き出して。画面はそのファイルを読み込むだけの作りにして、開くたびにAIを呼ばないで」",
        "notes": [
            "・画面・保存・集計まで揃えたフルスタックにすると、見に行くコストがゼロになる",
            "・一度取ったデータは保存して使い回し、毎回取り直さない",
        ],
    },
    {
        "head": "4｜内訳の分析は週1回だけ",
        "prompt": "「週に1回だけ、使い道の内訳を集計して、グラフもファイルに書き出して」",
        "notes": [
            "・分析は判断の仕事だからAIの出番。でも毎日はやらない",
            "・重い集計の前に残量を確認して、少なければ先に知らせる形に",
        ],
    },
]

SUMMARY_HEAD = "頼むときのコツ"
SUMMARY = [
    "「何を・どの頻度で・どこまで自動で」を先に言ってから頼む。",
    "AIを使う機能を入れるときは、理由と動く頻度を聞いてから入れる。",
    "決まった処理はプログラムへ、考える仕事だけAIへ。",
]
FOOTER = "エルムのAIラボ @elm_ai_lab ／ 実際に運用中のトークン見張りの作り方です"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if draw.textlength(cur + ch, font=fnt) <= max_w:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def render(out_path):
    # まず仮キャンバスで高さを測る
    tmp = Image.new("RGB", (W, 100), WHITE)
    d = ImageDraw.Draw(tmp)

    f_title = font(44, bold=True)
    f_sub = font(30, bold=True)
    f_body = font(27)
    f_head = font(32, bold=True)
    f_prompt = font(27)
    f_note = font(25)
    f_sum_head = font(30, bold=True)
    f_sum = font(26)
    f_footer = font(22)

    # レイアウト計算
    items = []  # (kind, payload, height)
    y = MARGIN
    items.append(("title", TITLE, 58)); y += 58
    items.append(("sub", SUBTITLE, 44)); y += 44
    items.append(("rule", None, 26)); y += 26
    intro_lines = wrap(d, INTRO, f_body, CONTENT_W)
    items.append(("intro", intro_lines, len(intro_lines) * 40 + 18)); y += len(intro_lines) * 40 + 18

    for sec in SECTIONS:
        items.append(("gap", None, 26)); y += 26
        items.append(("head", sec["head"], 46)); y += 46
        plines = wrap(d, sec["prompt"], f_prompt, CONTENT_W - 48)
        box_h = len(plines) * 40 + 32
        items.append(("prompt", plines, box_h)); y += box_h + 10
        for n in sec["notes"]:
            nlines = wrap(d, n, f_note, CONTENT_W - 8)
            items.append(("note", nlines, len(nlines) * 36 + 4)); y += len(nlines) * 36 + 4

    items.append(("gap", None, 30)); y += 30
    items.append(("sum_head", SUMMARY_HEAD, 42)); y += 42
    for s in SUMMARY:
        slines = wrap(d, "・" + s, f_sum, CONTENT_W - 8)
        items.append(("sum", slines, len(slines) * 38 + 4)); y += len(slines) * 38 + 4
    items.append(("gap", None, 26)); y += 26
    items.append(("rule", None, 20)); y += 20
    items.append(("footer", FOOTER, 34)); y += 34 + MARGIN

    H = y
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    y = MARGIN
    for kind, payload, h in items:
        if kind == "title":
            d.text((MARGIN, y), payload, font=f_title, fill=DARK)
        elif kind == "sub":
            d.text((MARGIN, y), payload, font=f_sub, fill=ORANGE)
        elif kind == "rule":
            d.line([(MARGIN, y + 6), (W - MARGIN, y + 6)], fill=ORANGE, width=4)
        elif kind == "intro":
            for ln in payload:
                d.text((MARGIN, y), ln, font=f_body, fill=DARK)
                y += 40
            y += 18
            continue
        elif kind == "head":
            d.rectangle([MARGIN, y + 4, MARGIN + 10, y + 38], fill=ORANGE)
            d.text((MARGIN + 24, y), payload, font=f_head, fill=DARK)
        elif kind == "prompt":
            d.rounded_rectangle([MARGIN, y, W - MARGIN, y + h], radius=14,
                                fill=BOX_BG, outline=BOX_BORDER, width=2)
            ty = y + 16
            for ln in payload:
                d.text((MARGIN + 24, ty), ln, font=f_prompt, fill=DARK)
                ty += 40
        elif kind == "note":
            for ln in payload:
                d.text((MARGIN + 8, y), ln, font=f_note, fill=GRAY)
                y += 36
            y += 4
            continue
        elif kind == "sum_head":
            d.rectangle([MARGIN, y + 2, MARGIN + 10, y + 34], fill=ORANGE)
            d.text((MARGIN + 24, y), payload, font=f_sum_head, fill=DARK)
        elif kind == "sum":
            for ln in payload:
                d.text((MARGIN + 8, y), ln, font=f_sum, fill=DARK)
                y += 38
            y += 4
            continue
        elif kind == "footer":
            d.text((MARGIN, y), payload, font=f_footer, fill=GRAY)
        y += h
    img.save(out_path, "PNG")
    return out_path, img.size


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "token-watch-guide-sheet-v1.png"
    path, size = render(out)
    print(f"saved: {path} size={size[0]}x{size[1]}")
