"""Formatting of the Финансирование sheet (batchUpdate requests as JSON). Run after financing_payload."""
import json
import sys

from macromodel import financing_layout as FL

SID = 931000001


def rng(r0, r1, c0=0, c1=15):
    return {"sheetId": SID, "startRowIndex": r0 - 1, "endRowIndex": r1, "startColumnIndex": c0, "endColumnIndex": c1}


def fmt(r, f, fields):
    return {"repeatCell": {"range": r, "cell": {"userEnteredFormat": f}, "fields": fields}}


rgb = lambda h: {"red": int(h[0:2], 16) / 255, "green": int(h[2:4], 16) / 255, "blue": int(h[4:6], 16) / 255}
req = []
# no frozen columns: Sheets cannot merge across the frozen border (titles are merged A:O)
req.append({"updateSheetProperties": {"properties": {"sheetId": SID, "gridProperties": {"frozenColumnCount": 0},
                                                     "tabColorStyle": {"rgbColor": rgb("1F6FB2")}},
                                      "fields": "gridProperties.frozenColumnCount,tabColorStyle"}})
for c0, c1, px in ((0, 1, 420), (1, 2, 130), (2, 14, 72), (14, 15, 560)):
    req.append({"updateDimensionProperties": {"range": {"sheetId": SID, "dimension": "COLUMNS", "startIndex": c0, "endIndex": c1},
                                              "properties": {"pixelSize": px}, "fields": "pixelSize"}})
req.append(fmt(rng(1, FL.LAST), {"wrapStrategy": "CLIP", "verticalAlignment": "MIDDLE"}, "userEnteredFormat.wrapStrategy,userEnteredFormat.verticalAlignment"))
req.append(fmt(rng(1, 1), {"textFormat": {"bold": True, "fontSize": 12}}, "userEnteredFormat.textFormat"))
for r in (2, 3):
    req.append({"mergeCells": {"range": rng(r, r), "mergeType": "MERGE_ALL"}})
    req.append(fmt(rng(r, r), {"wrapStrategy": "WRAP", "textFormat": {"italic": True}}, "userEnteredFormat.wrapStrategy,userEnteredFormat.textFormat"))
req.append(fmt(rng(FL.HEAD, FL.HEAD), {"textFormat": {"bold": True}, "backgroundColorStyle": {"rgbColor": rgb("E8EAED")},
                                       "horizontalAlignment": "CENTER"}, "userEnteredFormat.textFormat,userEnteredFormat.backgroundColorStyle,userEnteredFormat.horizontalAlignment"))
req.append(fmt(rng(FL.HEAD + 1, FL.LAST, 2, 14), {"numberFormat": {"type": "NUMBER", "pattern": "#,##0"}}, "userEnteredFormat.numberFormat"))
req.append(fmt(rng(FL.HEAD + 1, FL.LAST, 12, 14), {"backgroundColorStyle": {"rgbColor": rgb("F3F6FA")}}, "userEnteredFormat.backgroundColorStyle"))
for b in FL.BLOCKS:
    for t in (b["TITLE"], b["DEF_TITLE"]):
        req.append({"mergeCells": {"range": rng(t, t), "mergeType": "MERGE_ALL"}})
        req.append(fmt(rng(t, t), {"textFormat": {"bold": True}, "backgroundColorStyle": {"rgbColor": rgb("DCE8F5")}},
                       "userEnteredFormat.textFormat,userEnteredFormat.backgroundColorStyle"))
    for t in (b["BUDGET_SUM"], b["DEF_SUM"], b["GAP"]):
        req.append(fmt(rng(t, t, 0, 14), {"textFormat": {"bold": True}}, "userEnteredFormat.textFormat"))
        req.append({"updateBorders": {"range": rng(t, t, 0, 14), "top": {"style": "SOLID", "width": 1, "colorStyle": {"rgbColor": rgb("9AA0A6")}}}})
# status colours in column B
col = {"подписано": "CDEBD3", "вероятно": "FFF2C2", "обещано": "FCE0C8", "нет договорённости": "F6CACA"}
for st, h in col.items():
    req.append({"addConditionalFormatRule": {"rule": {"ranges": [rng(FL.HEAD + 1, FL.LAST, 1, 2)], "booleanRule": {
        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": st}]},
        "format": {"backgroundColorStyle": {"rgbColor": rgb(h)}}}}, "index": 0}})
# typed amounts (source rows D:L) in blue, like inputs elsewhere
for b in FL.BLOCKS:
    for r0, r1 in ((b[FL.BUDGET[0]], b[FL.BUDGET[-1]]), (b[FL.DEFENCE[0]], b[FL.DEFENCE[-1]])):
        req.append(fmt(rng(r0, r1, 3, 12), {"textFormat": {"foregroundColorStyle": {"rgbColor": rgb("1A57B5")}}}, "userEnteredFormat.textFormat"))
    req.append(fmt(rng(b["NEED"], b["NEED"], 12, 14), {"textFormat": {"foregroundColorStyle": {"rgbColor": rgb("1A57B5")}}}, "userEnteredFormat.textFormat"))

if __name__ == "__main__":
    json.dump(req, sys.stdout, ensure_ascii=False)
