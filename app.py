import json
import re
from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parent


@st.cache_data
def load_data():
    source = (ROOT / "data.js").read_text(encoding="utf-8")
    match = re.match(r"\s*const\s+SCREEN_DATA\s*=\s*(\[.*\])\s*;?\s*$", source, re.DOTALL)
    if not match:
        raise RuntimeError("无法读取 data.js 中的 SCREEN_DATA")
    return json.loads(match.group(1))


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
st.title("大屏解锁分析器")
st.caption("输入城市与已有数据，快速筛选适合上屏的商场大屏。")

data = load_data()
cities = sorted({normalize_city(item) for item in data if normalize_city(item)}, key=lambda value: value)

with st.container(border=True):
    city = st.selectbox("城市", [""] + cities, format_func=lambda value: value or "不限城市")
    mall_keyword = st.text_input("商场名称", placeholder="直接搜索商场，例如：万达、合生汇")
    platform = st.selectbox("平台", ["", "小红书", "抖音", "双平台"], format_func=lambda value: value or "不限平台")

    column1, column2, column3, column4 = st.columns(4)
    follow = column1.number_input("关注数据", min_value=0, step=50)
    like = column2.number_input("点赞数据", min_value=0, step=50)
    collect = column3.number_input("收藏数据", min_value=0, step=50)
    comment = column4.number_input("评论数据", min_value=0, step=50)
    requested_days = st.number_input("需要上屏天数", min_value=0, max_value=30, step=1)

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

metric1, metric2, metric3 = st.columns(3)
metric1.metric("候选大屏", len(results))
metric2.metric("数据可解锁", unlock_count)
metric3.metric("当前筛选城市", city or "全部城市")

st.subheader("推荐结果")
if not results:
    st.info("没有找到符合筛选条件的大屏，请减少城市或平台限制。")
else:
    for unlocked, item, unmet in results:
        location = " · ".join(filter(None, (item.get("province"), item.get("city"))))
        with st.container(border=True):
            title = item.get("mall", "")
            if unlocked:
                st.success(f"**{title}** · 数据可解锁")
            else:
                st.markdown(f"**{title}**")
            st.caption(location)

            required = requirements(item)
            tags = [f"{label} {value}+ " for label, value in required.items() if value > 0]
            if not tags:
                tags = ["需查看解锁说明"]
            screen_count = item.get("screenCount")
            tags.append(f"开放大屏 {screen_count}块" if screen_count else "大屏数量待确认")
            if number_value(item.get("days")):
                tags.append(f"可上屏{number_value(item.get('days'))}天")
            st.write("  ·  ".join(tags))
            if item.get("screen"):
                st.write(f"**大屏信息：** {item['screen']}")
            if unmet:
                st.caption("，".join(unmet))
