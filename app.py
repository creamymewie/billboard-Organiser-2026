import json
import re
import html
from pathlib import Path

import streamlit as st
try:
    from pypinyin import lazy_pinyin
except ImportError:
    lazy_pinyin = None


ROOT = Path(__file__).resolve().parent


def load_data():
    data_path = ROOT / "screen_data.json"
    if data_path.exists():
        return json.loads(data_path.read_text(encoding="utf-8"))
    raise RuntimeError("未找到 screen_data.json，请先转换原始数据文件")


UNKNOWN_VALUE_MARKERS = {"", "--", "-", "暂无", "待确认", "未知", "n/a", "na"}
NO_REQUIREMENT_MARKERS = {"0", "无", "无需", "不需要", "不用", "免费", "无要求"}


def number_value(value):
    if value is None:
        return None

    text = str(value).strip().lower()
    if text in UNKNOWN_VALUE_MARKERS:
        return None
    if (
        text in NO_REQUIREMENT_MARKERS
        or text.startswith("无需")
        or text.startswith("不需要")
        or text.startswith("不用")
    ):
        return 0

    compact = text.replace(" ", "").replace(",", "")
    compact = compact.replace("万", "万").replace("千", "千")

    range_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:万|千)?\s*(?:-|~|～|至|到)\s*(\d+(?:\.\d+)?)\s*(万|千)?", compact)
    if range_match:
        lower = float(range_match.group(1))
        unit = range_match.group(3)
        if unit == "万":
            lower *= 10000
        elif unit == "千":
            lower *= 1000
        elif "万" in compact:
            lower *= 10000
        elif "千" in compact:
            lower *= 1000
        return int(lower)

    unit_match = re.search(r"(\d+(?:\.\d+)?)\s*(万|千)", compact)
    if unit_match:
        number = float(unit_match.group(1))
        number *= 10000 if unit_match.group(2) == "万" else 1000
        return int(number)

    numbers = re.findall(r"\d+(?:\.\d+)?", compact)
    if not numbers:
        return None

    positive_numbers = [float(number) for number in numbers]
    return int(positive_numbers[0])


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


def matches_province(item, province):
    if not province:
        return True
    return str(item.get("province") or "") == province


def matches_mall(item, keyword):
    if not keyword:
        return True
    keyword = re.sub(r"\s+", "", keyword).replace("市", "").replace("区", "").replace("县", "").lower()
    mall = re.sub(r"\s+", "", str(item.get("mall") or "")).replace("市", "").replace("区", "").replace("县", "").lower()
    return keyword in mall


def matches_platform(item, platform):
    if not platform:
        return True

    platform_field = str(item.get("platform") or "").strip()
    fallback_text = f"{item.get('unlock', '')} {item.get('note', '')}"
    normalized_field = re.sub(r"\s+", "", platform_field)

    has_xiaohongshu = "小红书" in normalized_field or "小红书" in fallback_text
    has_douyin = "抖音" in normalized_field or "抖音" in fallback_text

    is_dual = (
        "双平台" in normalized_field
        or (
            has_xiaohongshu
            and has_douyin
            and not any(word in normalized_field for word in ("或者", "或", "二选一"))
        )
    )

    if platform == "双平台":
        return is_dual
    if platform == "小红书":
        return has_xiaohongshu
    if platform == "抖音":
        return has_douyin
    return platform in normalized_field


def priority_key(item, available, mall_keyword, requested_days):
    required = requirements(item)
    unmet_count = 0
    metric_gap = 0
    for label, value in required.items():
        if value is not None and value > 0:
            gap = max(value - available[label], 0)
            unmet_count += gap > 0
            metric_gap += gap

    unknown_required = any(value is None for value in required.values())
    known_required = [value for value in required.values() if value is not None and value > 0]
    unlocked = bool(known_required) and not unknown_required and unmet_count == 0
    needs_unlock_details = unknown_required or not known_required
    mall_name = re.sub(r"\s+", "", str(item.get("mall") or "")).lower()
    keyword = re.sub(r"\s+", "", str(mall_keyword or "")).lower()
    exact_mall = 1 if keyword and mall_name == keyword else 0

    days = number_value(item.get("days"))
    day_gap = abs(days - requested_days) if requested_days and days else 10_000
    has_screen_info = 1 if str(item.get("screen") or "").strip() else 0

    return (
        1 if needs_unlock_details else 0,
        0 if unlocked else 1,
        unmet_count,
        metric_gap,
        -exact_mall,
        -has_screen_info,
        day_gap,
        str(item.get("mall") or ""),
    )


def requirements(item):
    labels = {"follow": "关注", "like": "点赞", "collect": "收藏", "comment": "评论"}
    return {labels[key]: number_value(item.get(key)) for key in labels}


ENGLISH_NAMES = {
    "北京": "Beijing", "上海": "Shanghai", "天津": "Tianjin", "重庆": "Chongqing",
    "河北": "Hebei", "山西": "Shanxi", "辽宁": "Liaoning", "吉林": "Jilin",
    "黑龙江": "Heilongjiang", "江苏": "Jiangsu", "浙江": "Zhejiang", "安徽": "Anhui",
    "福建": "Fujian", "江西": "Jiangxi", "山东": "Shandong", "河南": "Henan",
    "湖北": "Hubei", "湖南": "Hunan", "广东": "Guangdong", "广西": "Guangxi",
    "海南": "Hainan", "四川": "Sichuan", "贵州": "Guizhou", "云南": "Yunnan",
    "陕西": "Shaanxi", "甘肃": "Gansu", "青海": "Qinghai", "台湾": "Taiwan",
    "内蒙古": "Inner Mongolia", "西藏": "Tibet", "宁夏": "Ningxia",
    "新疆": "Xinjiang", "香港": "Hong Kong", "澳门": "Macau",
    "石家庄": "Shijiazhuang", "唐山": "Tangshan", "秦皇岛": "Qinhuangdao",
    "邯郸": "Handan", "邢台": "Xingtai", "保定": "Baoding", "张家口": "Zhangjiakou",
    "承德": "Chengde", "沧州": "Cangzhou", "廊坊": "Langfang", "衡水": "Hengshui",
    "太原": "Taiyuan", "大同": "Datong", "大连": "Dalian", "沈阳": "Shenyang",
    "吉林": "Jilin", "长春": "Changchun", "哈尔滨": "Harbin",
    "南京": "Nanjing", "无锡": "Wuxi", "徐州": "Xuzhou", "常州": "Changzhou",
    "苏州": "Suzhou", "南通": "Nantong", "连云港": "Lianyungang", "淮安": "Huai'an",
    "盐城": "Yancheng", "扬州": "Yangzhou", "镇江": "Zhenjiang", "泰州": "Taizhou",
    "宿迁": "Suqian", "杭州": "Hangzhou", "宁波": "Ningbo", "温州": "Wenzhou",
    "嘉兴": "Jiaxing", "湖州": "Huzhou", "绍兴": "Shaoxing", "金华": "Jinhua",
    "衢州": "Quzhou", "舟山": "Zhoushan", "台州": "Taizhou",
    "合肥": "Hefei", "芜湖": "Wuhu", "蚌埠": "Bengbu", "淮南": "Huainan",
    "马鞍山": "Ma'anshan", "安庆": "Anqing", "黄山": "Huangshan",
    "福州": "Fuzhou", "厦门": "Xiamen", "泉州": "Quanzhou", "莆田": "Putian",
    "南昌": "Nanchang", "九江": "Jiujiang", "赣州": "Ganzhou",
    "济南": "Jinan", "青岛": "Qingdao", "淄博": "Zibo", "枣庄": "Zaozhuang",
    "东营": "Dongying", "烟台": "Yantai", "潍坊": "Weifang", "济宁": "Jining",
    "泰安": "Tai'an", "威海": "Weihai", "日照": "Rizhao", "临沂": "Linyi",
    "德州": "Dezhou", "聊城": "Liaocheng", "滨州": "Binzhou", "菏泽": "Heze",
    "郑州": "Zhengzhou", "开封": "Kaifeng", "洛阳": "Luoyang", "平顶山": "Pingdingshan",
    "安阳": "Anyang", "鹤壁": "Hebi", "新乡": "Xinxiang", "焦作": "Jiaozuo",
    "濮阳": "Puyang", "许昌": "Xuchang", "漯河": "Luohe", "三门峡": "Sanmenxia",
    "南阳": "Nanyang", "商丘": "Shangqiu", "信阳": "Xinyang", "周口": "Zhoukou",
    "驻马店": "Zhumadian", "武汉": "Wuhan", "黄石": "Huangshi", "十堰": "Shiyan",
    "宜昌": "Yichang", "襄阳": "Xiangyang", "鄂州": "Ezhou", "荆门": "Jingmen",
    "孝感": "Xiaogan", "荆州": "Jingzhou", "黄冈": "Huanggang", "咸宁": "Xianning",
    "随州": "Suizhou", "长沙": "Changsha", "株洲": "Zhuzhou", "湘潭": "Xiangtan",
    "衡阳": "Hengyang", "邵阳": "Shaoyang", "岳阳": "Yueyang", "常德": "Changde",
    "张家界": "Zhangjiajie", "益阳": "Yiyang", "郴州": "Chenzhou", "永州": "Yongzhou",
    "怀化": "Huaihua", "娄底": "Loudi", "广州": "Guangzhou", "韶关": "Shaoguan",
    "深圳": "Shenzhen", "珠海": "Zhuhai", "汕头": "Shantou", "佛山": "Foshan",
    "江门": "Jiangmen", "湛江": "Zhanjiang", "茂名": "Maoming", "肇庆": "Zhaoqing",
    "惠州": "Huizhou", "梅州": "Meizhou", "汕尾": "Shanwei", "河源": "Heyuan",
    "阳江": "Yangjiang", "清远": "Qingyuan", "东莞": "Dongguan", "中山": "Zhongshan",
    "潮州": "Chaozhou", "揭阳": "Jieyang", "云浮": "Yunfu",
    "南宁": "Nanning", "柳州": "Liuzhou", "桂林": "Guilin", "梧州": "Wuzhou",
    "北海": "Beihai", "防城港": "Fangchenggang", "钦州": "Qinzhou", "贵港": "Guigang",
    "玉林": "Yulin", "百色": "Baise", "贺州": "Hezhou", "河池": "Hechi",
    "来宾": "Laibin", "崇左": "Chongzuo", "海口": "Haikou", "三亚": "Sanya",
    "成都": "Chengdu", "自贡": "Zigong", "攀枝花": "Panzhihua", "泸州": "Luzhou",
    "德阳": "Deyang", "绵阳": "Mianyang", "广元": "Guangyuan", "遂宁": "Suining",
    "内江": "Neijiang", "乐山": "Leshan", "南充": "Nanchong", "眉山": "Meishan",
    "宜宾": "Yibin", "广安": "Guang'an", "达州": "Dazhou", "雅安": "Ya'an",
    "巴中": "Bazhong", "资阳": "Ziyang",
    "贵阳": "Guiyang", "遵义": "Zunyi", "六盘水": "Liupanshui", "安顺": "Anshun",
    "昆明": "Kunming", "曲靖": "Qujing", "玉溪": "Yuxi", "保山": "Baoshan",
    "昭通": "Zhaotong", "丽江": "Lijiang", "西安": "Xi'an", "铜川": "Tongchuan",
    "宝鸡": "Baoji", "咸阳": "Xianyang", "渭南": "Weinan", "延安": "Yan'an",
    "汉中": "Hanzhong", "榆林": "Yulin", "安康": "Ankang", "商洛": "Shangluo",
    "兰州": "Lanzhou", "金昌": "Jinchang", "白银": "Baiyin", "天水": "Tianshui",
    "西宁": "Xining", "银川": "Yinchuan", "乌鲁木齐": "Urumqi", "拉萨": "Lhasa",
}


def english_location_name(value):
    text = str(value or "").strip()
    if not text:
        return ""

    for suffix in ("壮族自治区", "回族自治区", "维吾尔自治区", "特别行政区", "自治区", "省", "市"):
        if text.endswith(suffix):
            text = text[:-len(suffix)]
            break

    if text in ENGLISH_NAMES:
        return ENGLISH_NAMES[text]
    if lazy_pinyin:
        return " ".join(part.title() for part in lazy_pinyin(text))
    return text


MALL_WORD_NAMES = {
    "万达": "Wanda",
    "合生汇": "Joy City",
    "大悦城": "Doyu City",
    "吾悦": "Myriad",
    "宝龙": "Powerlong",
    "万象": "Mix",
    "万象城": "The Mixc",
    "印象": "The Impression",
    "天街": "The Shopping Park",
    "商场": "Shopping Mall",
    "购物中心": "Shopping Center",
    "广场": "Plaza",
    "购物广场": "Shopping Plaza",
    "商业广场": "Commercial Plaza",
    "百货": "Department Store",
    "购物城": "Shopping City",
    "中心": "Center",
    "天地": "World",
    "国际": "International",
    "免税": "Duty Free",
    "奥特莱斯": "Outlets",
}


def english_mall_name(value):
    chinese = str(value or "").strip()
    if not chinese:
        return ""

    english = chinese
    for chinese_word in sorted(MALL_WORD_NAMES, key=len, reverse=True):
        english = english.replace(chinese_word, MALL_WORD_NAMES[chinese_word])

    if lazy_pinyin and re.search(r"[\u4e00-\u9fff]", english):
        english_parts = []
        index = 0
        for match in re.finditer(r"[\u4e00-\u9fff]+", english):
            english_parts.append(english[index:match.start()])
            english_parts.append("".join(part.title() for part in lazy_pinyin(match.group(0))))
            index = match.end()
        english_parts.append(english[index:])
        english = "".join(english_parts)

    english = re.sub(r"\s+", " ", english).strip()
    english = re.sub(r"([A-Za-z])([\u4e00-\u9fff])", r"\1 \2", english)
    english = re.sub(r"([\u4e00-\u9fff])([A-Za-z])", r"\1 \2", english)
    english = re.sub(r"([a-z])([A-Z])", r"\1 \2", english)
    english = re.sub(r"([A-Z]{2,})([A-Z][a-z])", r"\1 \2", english)
    english = re.sub(r"\s+", " ", english).strip()
    return f"{english} ({chinese})"


def is_image_remark(value):
    remark = str(value or "").strip().lower()
    if not remark:
        return True
    if remark.startswith(("data:image/", "http://", "https://")):
        return any(remark.endswith("." + ext) for ext in ("png", "jpg", "jpeg", "gif", "bmp", "webp", "svg"))
    return bool(re.search(r"\.(?:png|jpe?g|gif|bmp|webp|svg)$", remark))


def display_platform_name(value, language):
    platform = str(value or "").strip()
    if not platform:
        return ""
    if language != "en":
        return platform

    platform_names = {
        "小红书": "Xiaohongshu",
        "抖音": "Douyin",
        "双平台": "Dual platforms",
        "小红书+抖音": "Xiaohongshu + Douyin",
        "微信视频号": "WeChat Channels",
        "视频号": "WeChat Channels",
        "公众号": "WeChat Official Account",
    }
    if platform in platform_names:
        return platform_names[platform]

    result = platform
    for chinese, english in (
        ("小红书", "Xiaohongshu"),
        ("抖音", "Douyin"),
        ("双平台", "Dual platforms"),
        ("微信视频号", "WeChat Channels"),
        ("视频号", "WeChat Channels"),
        ("公众号", "WeChat Official Account"),
    ):
        result = result.replace(chinese, english)
    return result


TRANSLATIONS = {
    "zh": {
        "title": "大屏解锁分析器",
        "subtitle": "输入城市与已有数据，快速筛选适合上屏的商场大屏。",
        "province": "省份",
        "all_provinces": "不限省份",
        "city": "城市",
        "all_cities": "不限城市",
        "mall": "商场名称",
        "mall_placeholder": "直接搜索商场，例如：万达、合生汇",
        "platform": "平台",
        "all_platforms": "不限平台",
        "follow": "关注数据",
        "like": "点赞数据",
        "collect": "收藏数据",
        "comment": "评论数据",
        "days": "需要上屏天数",
        "analyze": "分析适合的大屏",
        "candidate": "候选大屏",
        "unlock": "数据可解锁",
        "current_city": "当前筛选城市",
        "all": "全部城市",
        "recommend": "推荐结果",
        "empty": "没有找到符合筛选条件的大屏，请减少城市或平台限制。",
        "need_check": "需查看解锁说明",
        "need_unlock": "需核对解锁数据",
        "screen_count": "大屏数量待确认",
        "open_screens": "开放大屏",
        "blocks": "块",
        "days_label": "可上屏",
        "days_unit": "天",
        "screen_info": "大屏信息：",
        "remarks": "备注：",
        "difference": "差",
        "xiaohongshu": "小红书",
        "douyin": "抖音",
        "dual": "双平台",
    },
    "en": {
        "title": "Billboard Organizer",
        "subtitle": "Enter a city and available metrics to find suitable mall billboards.",
        "province": "Province",
        "all_provinces": "All provinces",
        "city": "City",
        "all_cities": "All cities",
        "mall": "Mall name",
        "mall_placeholder": "Search a mall, for example Wanda or Joy City",
        "platform": "Platform",
        "all_platforms": "All platforms",
        "follow": "Followers",
        "like": "Likes",
        "collect": "Saves",
        "comment": "Comments",
        "days": "Required display days",
        "analyze": "Find suitable billboards",
        "candidate": "Candidates",
        "unlock": "Unlockable",
        "current_city": "Selected city",
        "all": "All cities",
        "recommend": "Recommended results",
        "empty": "No billboards match the filters. Please reduce the city or platform restrictions.",
        "need_check": "Unlock details required",
        "need_unlock": "Unlock data needs review",
        "screen_count": "Screen count to be confirmed",
        "open_screens": "Screens",
        "blocks": "",
        "days_label": "Display for",
        "days_unit": " days",
        "screen_info": "Screen details:",
        "remarks": "Remarks:",
        "difference": "short by",
        "xiaohongshu": "Xiaohongshu",
        "douyin": "Douyin",
        "dual": "Dual platforms",
    },
}

st.set_page_config(page_title="大屏解锁分析器 / Billboard Organizer", layout="wide")
st.markdown(
    """
    <style>
    :root {
      --ink:#1f2937;
      --muted:#6b7280;
      --line:#dde3ea;
      --blue:#2563eb;
      --blue-dark:#1d4ed8;
      --blue-soft:#eff6ff;
      --gray-soft:#f3f4f6;
    }
    [data-testid="stAppViewContainer"] {
      background:
        radial-gradient(circle at 85% 5%, rgba(37,99,235,.05), transparent 24rem),
        linear-gradient(180deg,#f8fbff 0,#edf5ff 100%);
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
    .language-control {
      display:flex;
      justify-content:flex-end;
      padding:0;
    }
    .language-control [data-testid="stHorizontalBlock"] {
      width:136px;
      max-width:136px;
      gap:4px;
      flex-wrap:nowrap;
    }
    .language-control [data-testid="stButton"] {
      width:auto;
    }
    .language-control .stButton > button {
      height:32px;
      min-height:32px;
      width:64px;
      min-width:64px;
      padding:0 8px;
      border:1px solid var(--line);
      border-radius:999px;
      background:rgba(255,255,255,.82);
      color:var(--muted);
      font-size:12px;
      font-weight:700;
    }
    .language-control .stButton > button[kind="primary"] {
      border-color:rgba(37,99,235,.25);
      background:var(--blue-soft);
      color:var(--blue-dark);
    }
    .language-control .stButton > button:hover {
      border-color:rgba(37,99,235,.40);
      background:#e8f0fe;
      color:var(--blue-dark);
      transform:none;
    }
    .language-control [data-testid="stRadio"] > div {
      flex-direction:row;
      gap:10px;
    }
    .filter-shell {
      padding:20px;
      border:1px solid var(--line);
      border-radius:18px;
      background:rgba(255,255,255,.92);
      box-shadow:0 14px 34px rgba(31,41,55,.08);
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
      background:var(--blue);
      color:#fff;
      font-weight:800;
    }
    .stButton > button:hover {
      background:var(--blue-dark);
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
      box-shadow:0 8px 22px rgba(31,41,55,.05);
    }
    .screen-card.unlocked { border-left:4px solid var(--blue); }
    .location { color:var(--blue); font-size:12px; font-weight:800; margin-bottom:6px; }
    .screen-card h3 { margin:0; font-size:18px; line-height:1.35; color:var(--ink); }
    .badge {
      float:right;
      border-radius:999px;
      background:var(--blue-soft);
      color:var(--blue);
      padding:7px 10px;
      font-size:12px;
      font-weight:800;
    }
    .tags { display:flex; flex-wrap:wrap; gap:7px; margin:14px 0; }
    .tag {
      border-radius:7px;
      background:var(--gray-soft);
      color:#4b5563;
      padding:6px 8px;
      font-size:12px;
    }
    .tag.good { background:var(--blue-soft); color:var(--blue-dark); }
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

if "language" not in st.session_state:
    st.session_state.language = "zh"

hero_left, hero_right = st.columns([5, 1.25])
if hero_left:
    language = st.session_state.language
    text = TRANSLATIONS[language]
    hero_left.markdown(
        f'<div class="hero"><div><h1>{text["title"]}</h1><p>{text["subtitle"]}</p></div></div>',
        unsafe_allow_html=True,
    )

with hero_right:
    st.markdown('<div class="language-control">', unsafe_allow_html=True)
    language_buttons = st.columns(2)

    def set_language(language_code):
        st.session_state.language = language_code
        st.rerun()

    if language_buttons[0].button(
        "中",
        key="language_zh",
        use_container_width=True,
        type="primary" if st.session_state.language == "zh" else "secondary",
        on_click=set_language,
        args=("zh",),
    ):
        pass
    if language_buttons[1].button(
        "EN",
        key="language_en",
        use_container_width=True,
        type="primary" if st.session_state.language == "en" else "secondary",
        on_click=set_language,
        args=("en",),
    ):
        pass
    st.markdown("</div>", unsafe_allow_html=True)
language = st.session_state.language
text = TRANSLATIONS[language]

data = load_data()
provinces = sorted({str(item.get("province") or "") for item in data if item.get("province")}, key=lambda value: value)
if language == "en":
    provinces = sorted(provinces, key=english_location_name)

st.markdown('<div class="filter-shell">', unsafe_allow_html=True)
with st.form("billboard_filters", clear_on_submit=False):
    row1 = st.columns([1.6, 1.6, 1.6, 1, 1, 1, 1])
    province = row1[0].selectbox(
        text["province"],
        [""] + provinces,
        key="province_filter",
        format_func=lambda value: (
            text["all_provinces"]
            if not value
            else f"{english_location_name(value)} ({value})" if language == "en"
            else value
        ),
    )

    province_data = [item for item in data if matches_province(item, province)]
    cities = sorted({normalize_city(item) for item in province_data if normalize_city(item)}, key=lambda value: value)
    if language == "en":
        cities = sorted(cities, key=english_location_name)

    city = row1[1].selectbox(
        text["city"],
        [""] + cities,
        key="city_filter",
        format_func=lambda value: (
            text["all_cities"]
            if not value
            else f"{english_location_name(value)} ({value})" if language == "en"
            else value
        ),
    )
    mall_keyword = row1[2].text_input(text["mall"], placeholder=text["mall_placeholder"])

    platform_options = ["", "小红书", "抖音", "双平台"]
    platform_labels = {
        "": text["all_platforms"],
        "小红书": text["xiaohongshu"],
        "抖音": text["douyin"],
        "双平台": text["dual"],
    }
    platform = row1[3].selectbox(
        text["platform"],
        platform_options,
        format_func=lambda value: platform_labels[value],
    )
    follow = row1[4].number_input(text["follow"], min_value=0, step=50)
    like = row1[5].number_input(text["like"], min_value=0, step=50)
    collect = row1[6].number_input(text["collect"], min_value=0, step=50)

    row2 = st.columns([1, 1, 1, 1, 1, 2])
    comment = row2[0].number_input(text["comment"], min_value=0, step=50)
    requested_days = row2[1].number_input(text["days"], min_value=0, max_value=30, step=1)
    analyze = row2[-1].form_submit_button(text["analyze"])
st.markdown("</div>", unsafe_allow_html=True)

available = {"关注": follow, "点赞": like, "收藏": collect, "评论": comment}
results = []

if "analysis_submitted" not in st.session_state:
    st.session_state.analysis_submitted = False
if analyze:
    st.session_state.analysis_submitted = True
    st.session_state.applied_filters = {
        "province": province,
        "city": city,
        "mall_keyword": mall_keyword,
        "platform": platform,
        "follow": follow,
        "like": like,
        "collect": collect,
        "comment": comment,
        "requested_days": requested_days,
    }

applied = st.session_state.get("applied_filters")
if st.session_state.analysis_submitted and applied:
    province = applied["province"]
    city = applied["city"]
    mall_keyword = applied["mall_keyword"]
    platform = applied["platform"]
    follow = applied["follow"]
    like = applied["like"]
    collect = applied["collect"]
    comment = applied["comment"]
    requested_days = applied["requested_days"]
else:
    province = ""
    city = ""
    mall_keyword = ""
    platform = ""
    follow = like = collect = comment = requested_days = 0

for item in data:
    if not matches_province(item, province):
        continue
    if not matches_city(item, city):
        continue
    if not matches_mall(item, mall_keyword):
        continue
    if not matches_platform(item, platform):
        continue

    required = requirements(item)
    unmet = [
        f"{text['difference']} {label} {value - available[label]}" if language == "en"
        else f"{label}差{value - available[label]}"
        for label, value in required.items()
        if value is not None and value > 0 and available[label] < value
    ]
    if not any(value is not None and value > 0 for value in required.values()):
        unmet.append(text["need_unlock"])

    days = number_value(item.get("days"))
    if requested_days and days < requested_days:
        continue

    results.append((not unmet, item, unmet))

results.sort(
    key=lambda result: priority_key(
        result[1],
        available,
        mall_keyword,
        requested_days,
    )
)
unlock_count = sum(unlocked for unlocked, _, _ in results)

st.markdown(
    f"""
    <div class="summary-card">
      <div class="summary-item"><span>{text["candidate"]}</span><strong>{len(results)}</strong></div>
      <div class="summary-item"><span>{text["unlock"]}</span><strong>{unlock_count}</strong></div>
      <div class="summary-item"><span>{text["current_city"]}</span><strong>{html.escape(english_location_name(city) if language == "en" and city else city or text["all"])}</strong></div>
    </div>
    <div class="hero" style="margin-bottom:14px"><h2 style="margin:0;font-size:20px">{text["recommend"]}</h2></div>
    """,
    unsafe_allow_html=True,
)
if not results:
    st.info(text["empty"])
else:
    cards = []
    for unlocked, item, unmet in results:
        location_parts = (
            (
                english_location_name(item.get("province")),
                english_location_name(item.get("city")),
            )
            if language == "en"
            else (
                str(item.get("province") or ""),
                str(item.get("city") or ""),
            )
        )
        location = html.escape(" · ".join(dict.fromkeys(filter(None, location_parts))))
        mall_name = str(item.get("mall", "")).strip()
        title = html.escape(english_mall_name(mall_name) if language == "en" and mall_name else mall_name)
        badge = f'<span class="badge">{text["unlock"]}</span>' if unlocked else ""

        required = requirements(item)
        tags = []
        platform_name = display_platform_name(item.get("platform"), language)
        if platform_name:
            platform_label = "Platform" if language == "en" else "平台"
            tags.append(f'<span class="tag">{html.escape(platform_label)}：{html.escape(platform_name)}</span>')
        metric_labels = (
            {"关注": "Followers", "点赞": "Likes", "收藏": "Saves", "评论": "Comments"}
            if language == "en"
            else {"关注": "关注", "点赞": "点赞", "收藏": "收藏", "评论": "评论"}
        )
        for label, value in required.items():
            if value is not None and value > 0:
                enough = available[label] >= value
                display_label = metric_labels[label]
                tags.append(f'<span class="tag {"good" if enough else ""}">{display_label} {value}+ </span>')
        if not tags:
            tags.append(f'<span class="tag">{text["need_check"]}</span>')
        days = number_value(item.get("days"))
        if days:
            tags.append(f'<span class="tag">{text["days_label"]} {days}{text["days_unit"]}</span>')

        screen = html.escape(str(item.get("screen") or ""), quote=True)
        detail = f'<div class="details"><strong>{text["screen_info"]}</strong>{screen}</div>' if screen else ""
        remark = str(item.get("note") or "").strip()
        remark_detail = ""
        if remark and not is_image_remark(remark):
            remark_detail = (
                f'<div class="details"><strong>{text["remarks"]}</strong>'
                f'{html.escape(remark, quote=True)}</div>'
            )
        cards.append(
            f"""
            <article class="screen-card {"unlocked" if unlocked else ""}">
              {badge}
              <div class="location">{location}</div>
              <h3>{title}</h3>
              <div class="tags">{''.join(tags)}</div>
              {detail}
              {remark_detail}
            </article>
            """
        )

    for offset in range(0, len(cards), 2):
        pair = "".join(cards[offset : offset + 2])
        st.html(f'<div class="result-grid">{pair}</div>')
