"""範例：上層是全流程，下層只放大一個重點階段。用法：python3 two_layer.py [輸出目錄]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from flow_figure import BLUE, BLUE_BG, HOT, HOT_BG, Figure

f = Figure(1200, 720)

# 上層：全流程，只有一個重點方框
f.text(24, 38, "文件發布流程", 26, bold=True, anchor="start")
f.group(20, 60, 740, 200, "撰寫")
f.group(820, 60, 360, 200, "上線")
review = (480, 125, 250, 90)
f.node("draft", 50, 125, 250, 90, "1 草稿", "大綱、內文", fill=BLUE_BG, stroke=BLUE)
f.node("review", *review, "2 審閱", "雙方對齊內容", hot=True)
f.node("publish", 875, 125, 250, 90, "3 發布", "公開頁面")
f.arrow("M300 170 H472", HOT, 3.5)
f.arrow("M733 170 H869")

# 下層：放大重點階段，實際內容是一個來回
f.zoom(review, (20, 320, 1160, 370), "2 審閱：作者與審閱者在這裡對齊")
f.node("ver", 60, 400, 300, 90, "版本 rN", "只由作者修改", fill=HOT_BG, stroke=HOT, sw=3)
f.node("read", 840, 400, 300, 90, "審閱者", "逐條對照")
f.node("table", 840, 560, 300, 90, "意見表", "同意、缺漏、疑問")
f.node("decide", 60, 560, 300, 90, "作者裁定", "更新來源")
f.arrow("M360 445 H832", HOT, 4)
f.text(596, 433, "送審", 18, HOT, True)
f.arrow("M990 490 V554")
f.arrow("M840 605 H367", BLUE, 4)
f.text(604, 593, "回饋：附條目與版次", 18, BLUE, True)
f.arrow("M210 560 V498", HOT, 4)
f.text(227, 532, "發新版 rN+1", 18, HOT, True, "start")

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    result = f.save(out / "two_layer")
    print(result)
    sys.exit(1 if result["bad"] else 0)
