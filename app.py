import json
import re
import html
from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parent


@st.cache_data
def load_data():
    data_path = ROOT / "screen_data.json"
    if data_path.exists():
        return json.loads(data_path.read_text(encoding="utf-8"))
    raise RuntimeError("未找到 screen_data.json，请先转换原始数据文件")


def number_value(value):
    number = re.sub(r"[^0-9]", "", str(value or ""))
    return int(number) if number else 0


def normalize_city(item):
    overrides = {
        "株洲芦淞区": "株洲",
        "西宁城西区": "西宁",
        "成都武侯区": "成都",
        "杭州滨江区": "杭州",
        "德州德城区": "德州",
        "南京浦口区": "南京",
        "深圳（南山+福田）": "深圳",
        "邵阳": "邵阳",
        "海口龙华区": "海口",
        "津南区": "天津",
        "中山东区": "中山",
        "温州": "温州",
        "包头": "包头",
        "廊坊": "廊坊",
        "贵阳": "贵阳",
    }
    city = str(item.get("city") or "")
    if city in overrides:
        return overrides[city]

    city = re.sub(r"[（(].*[）)]", "", city).strip()
    city = re.sub(r"(自治州|特别行政区|地区|盟)$", "", city)
    city = re.sub(r"(省|自治区|直辖市)$", "", city)
    city = re.sub(r"[东南西北中]?(?:[属区县旗市])", "", city)
    city = re.sub(r"(?:芦淞区|武侯区|浦口区|德城区|滨江区|城西区|龙华区)$", "", city)
    if city.endswith(("区", "县", "旗")):
        province = str(item.get("province") or "")
        return re.sub(r"(省|市|自治区|壮族|回族|维吾尔)$", "", province) or city
    return city or str(item.get("province") or "")


def matches_city(item, city):
    if not city:
        return True
    needle = re.sub(r"市|区|省|自治区|自治州", "", city.strip())
    normalized = re.sub(r"市|区|省|自治区|自治州", "", normalize_city(item))
    haystack = f"{item.get('province', '')} {normalized} {item.get('mall', '')}"
    return normalized == needle or needle in haystack


def matches_mall(item, keyword):
    if not keyword:
        return True
    keyword = re.sub(r"\s+", "", keyword).replace("市", "").replace("区", "").replace("县", "").lower()
    mall = re.sub(r"\s+", "", str(item.get("mall") or "")).replace("市", "").replace("区", "").replace("县", "").lower()
    return keyword in mall


def matches_platform(item, platform):
    if not platform:
        return True
    text = f"{item.get('unlock', '')} {item.get('note', '')}"
    if platform == "双平台":
        return "抖音" in text and "小红书" in text
    if platform == "小红书":
        return "小红书" in text or "抖音" not in text
    return platform in text


def requirements(item):
    labels = {"follow": "关注", "like": "点赞", "collect": "收藏", "comment": "评论"}
    return {labels[key]: number_value(item.get(key)) for key in labels}


st.set_page_config(page_title="大屏解锁分析器", layout="wide")
st.markdown(
    """
    <style>
    :root {
      --ink:#17151f;
      --muted:#777283;
      --line:#e8e5ef;
      --purple:#7357d9;
      --purple-dark:#5d43bc;
      --green:#2c9d78;
      --green-soft:#eaf7f1;
    }
    [data-testid="stAppViewContainer"] {
      background:
        radial-gradient(circle at 85% 5%, rgba(115,87,217,.10), transparent 24rem),
        linear-gradient(180deg,#faf9fd 0,#f4f2f8 100%);
    }
    [data-testid="stHeader"] { background:transparent; }
    [data-testid="stToolbar"] { right:0; }
    .block-container {
      max-width:1180px !important;
      padding:42px 20px 64px !important;
    }
    .hero {
      display:flex;
      align-items:center;
      justify-content:space-between;
      margin-bottom:24px;
    }
    .hero h1 {
      margin:0;
      font-size:46px;
      line-height:1.1;
      letter-spacing:-.04em;
      color:var(--ink);
    }
    .hero p { margin:10px 0 0; color:var(--muted); }
    .filter-shell {
      padding:20px;
      border:1px solid rgba(232,229,239,.85);
      border-radius:18px;
      background:rgba(255,255,255,.92);
      box-shadow:0 14px 34px rgba(58,48,91,.08);
      margin-bottom:18px;
    }
    [data-testid="stWidgetLabel"] {
      color:#625d6d;
      font-size:12px;
      font-weight:800;
    }
    div[data-baseweb="select"] > div,
    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input {
      border-radius:10px !important;
    }
    .stButton > button {
      height:50px;
      width:100%;
      border:0;
      border-radius:11px;
      background:var(--purple);
      color:#fff;
      font-weight:800;
    }
    .stButton > button:hover {
      background:var(--purple-dark);
      border:0;
      color:#fff;
    }
    .summary-card {
      display:grid;
      grid-template-columns:repeat(3,1fr);
      gap:12px;
      margin:18px 0 34px;
    }
    .summary-item {
      display:flex;
      align-items:baseline;
      justify-content:space-between;
      min-height:76px;
      padding:16px 18px;
      border:1px solid var(--line);
      border-radius:14px;
      background:rgba(255,255,255,.72);
    }
    .summary-item span { color:var(--muted); font-size:13px; }
    .summary-item strong { font-size:24px; }
    .result-grid {
      display:grid;
      grid-template-columns:repeat(2,minmax(0,1fr));
      gap:14px;
    }
    .screen-card {
      position:relative;
      overflow:hidden;
      border:1px solid var(--line);
      border-radius:16px;
      background:#fff;
      padding:20px;
      box-shadow:0 8px 22px rgba(58,48,91,.05);
    }
    .screen-card.unlocked { border-left:4px solid var(--green); }
    .location { color:var(--purple); font-size:12px; font-weight:800; margin-bottom:6px; }
    .screen-card h3 { margin:0; font-size:18px; line-height:1.35; color:var(--ink); }
    .badge {
      float:right;
      border-radius:999px;
      background:var(--green-soft);
      color:var(--green);
      padding:7px 10px;
      font-size:12px;
      font-weight:800;
    }
    .tags { display:flex; flex-wrap:wrap; gap:7px; margin:14px 0; }
    .tag {
      border-radius:7px;
      background:#f5f3f8;
      color:#686274;
      padding:6px 8px;
      font-size:12px;
    }
    .tag.good { background:var(--green-soft); color:var(--green); }
    .details {
      padding-top:14px;
      border-top:1px solid var(--line);
      color:#5f5a69;
      font-size:13px;
      line-height:1.65;
      white-space:pre-line;
    }
    @media (max-width:980px) {
      .result-grid { grid-template-columns:1fr; }
    }
    @media (max-width:650px) {
      .block-container { width:100% !important; padding:24px 12px 64px !important; }
      .hero h1 { font-size:30px; }
      .summary-card { grid-template-columns:1fr; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <div><h1>大屏解锁分析器</h1><p>输入城市与已有数据，快速筛选适合上屏的商场大屏。</p></div>
    </div>
    """,
    unsafe_allow_html=True,
)

data = load_data()
cities = sorted({normalize_city(item) for item in data if normalize_city(item)}, key=lambda value: value)

st.markdown('<div class="filter-shell">', unsafe_allow_html=True)
row1 = st.columns([2, 2, 1, 1, 1, 1])
city = row1[0].selectbox("城市", [""] + cities, format_func=lambda value: value or "不限城市")
mall_keyword = row1[1].text_input("商场名称", placeholder="直接搜索商场，例如：万达、合生汇")
platform = row1[2].selectbox("平台", ["", "小红书", "抖音", "双平台"], format_func=lambda value: value or "不限平台")
follow = row1[3].number_input("关注数据", min_value=0, step=50)
like = row1[4].number_input("点赞数据", min_value=0, step=50)
collect = row1[5].number_input("收藏数据", min_value=0, step=50)

row2 = st.columns([1, 1, 1, 1, 1, 2])
comment = row2[0].number_input("评论数据", min_value=0, step=50)
requested_days = row2[1].number_input("需要上屏天数", min_value=0, max_value=30, step=1)
analyze = row2[-1].button("分析适合的大屏")
st.markdown("</div>", unsafe_allow_html=True)

available = {"关注": follow, "点赞": like, "收藏": collect, "评论": comment}
results = []

for item in data:
    if not matches_city(item, city):
        continue
    if not matches_mall(item, mall_keyword):
        continue
    if not matches_platform(item, platform):
        continue

    required = requirements(item)
    unmet = [
        f"{label}差{value - available[label]}"
        for label, value in required.items()
        if value > 0 and available[label] < value
    ]
    if not any(required.values()):
        unmet.append("需核对解锁数据")

    days = number_value(item.get("days"))
    if requested_days and days < requested_days:
        continue

    results.append((not unmet, item, unmet))

results.sort(key=lambda result: (not result[0], result[1].get("mall", "")))
unlock_count = sum(unlocked for unlocked, _, _ in results)

st.markdown(
    f"""
    <div class="summary-card">
      <div class="summary-item"><span>候选大屏</span><strong>{len(results)}</strong></div>
      <div class="summary-item"><span>数据可解锁</span><strong>{unlock_count}</strong></div>
      <div class="summary-item"><span>当前筛选城市</span><strong>{html.escape(city or "全部城市")}</strong></div>
    </div>
    <div class="hero" style="margin-bottom:14px"><h2 style="margin:0;font-size:20px">推荐结果</h2></div>
    """,
    unsafe_allow_html=True,
)
if not results:
    st.info("没有找到符合筛选条件的大屏，请减少城市或平台限制。")
else:
    cards = []
    for unlocked, item, unmet in results:
        location = html.escape(" · ".join(filter(None, (item.get("province"), item.get("city")))))
        title = html.escape(str(item.get("mall", "")))
        badge = '<span class="badge">数据可解锁</span>' if unlocked else ""

        required = requirements(item)
        tags = []
        for label, value in required.items():
            if value > 0:
                enough = available[label] >= value
                tags.append(f'<span class="tag {"good" if enough else ""}">{label} {value}+ </span>')
        if not tags:
            tags.append('<span class="tag">需查看解锁说明</span>')

        screen_count = item.get("screenCount")
        tags.append(
            f'<span class="tag">{html.escape("开放大屏 " + str(screen_count) + "块" if screen_count else "大屏数量待确认")}</span>'
        )
        days = number_value(item.get("days"))
        if days:
            tags.append(f'<span class="tag">可上屏{days}天</span>')

        screen = html.escape(str(item.get("screen") or ""), quote=True)
        detail = f'<div class="details"><strong>大屏信息：</strong>{screen}</div>' if screen else ""
        cards.append(
            f"""
            <article class="screen-card {"unlocked" if unlocked else ""}">
              {badge}
              <div class="location">{location}</div>
              <h3>{title}</h3>
              <div class="tags">{''.join(tags)}</div>
              {detail}
            </article>
            """
        )

    for offset in range(0, len(cards), 2):
        pair = "".join(cards[offset : offset + 2])
        st.html(f'<div class="result-grid">{pair}</div>')
