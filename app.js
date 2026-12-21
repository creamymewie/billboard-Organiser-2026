(function () {
  const fields = ["city", "mallSearch", "platform", "follow", "like", "collect", "comment", "days"];
  const metricLabels = { follow: "关注", like: "点赞", collect: "收藏", comment: "评论" };

  const cityOptions = document.getElementById("cityOptions");

  function normalizeCity(item) {
    if (!item) return "";

    const overrides = {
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
      "贵阳": "贵阳"
    };
    if (overrides[item.city]) return overrides[item.city];

    let city = String(item.city || "").replace(/[（(].*[）)]/, "").trim();
    if (!city) return "";
    city = city.replace(/(自治州|特别行政区|地区|盟)$/g, "");
    city = city.replace(/(省|自治区|直辖市)$/g, "");
    city = city.replace(/[东南西北中]?(?:[属区县旗市])/g, "");
    city = city.replace(/(?:芦淞区|武侯区|浦口区|德城区|滨江区|城西区|龙华区)$/g, "");
    if (city.endsWith("区") || city.endsWith("县") || city.endsWith("旗")) {
      return String(item.province || "").replace(/(省|市|自治区|壮族|回族|维吾尔)$/g, "") || city;
    }
    return city || item.province || "";
  }

  const cities = [...new Set(SCREEN_DATA.map(normalizeCity).filter(Boolean))];
  cities.sort((a, b) => a.localeCompare(b, "zh-CN"));
  cities.forEach(city => {
    const option = document.createElement("option");
    option.value = city;
    cityOptions.appendChild(option);
  });

  function numberValue(value) {
    const number = Number.parseInt(String(value || "").replace(/[^0-9]/g, ""), 10);
    return Number.isFinite(number) ? number : 0;
  }

  function inputNumber(id) {
    return Number(document.getElementById(id).value || 0);
  }

  function matchesCity(item, city) {
    if (!city.trim()) return true;
    const needle = city.trim().replace(/市|区|省|自治区|自治州/g, "");
    const normalized = normalizeCity(item).replace(/市|区|省|自治区|自治州/g, "");
    const haystack = `${item.province || ""} ${normalized} ${item.mall || ""}`;
    return normalized === needle || haystack.includes(needle);
  }

  function matchesPlatform(item, platform) {
    if (!platform) return true;
    const text = `${item.unlock || ""} ${item.note || ""}`;
    if (platform === "双平台") {
      return text.includes("抖音") && text.includes("小红书");
    }
    return text.includes(platform) || (platform === "小红书" && !text.includes("抖音"));
  }

  function matchesMall(item, keyword) {
    if (!keyword.trim()) return true;
    const normalizedKeyword = keyword.trim()
      .replace(/\s+/g, "")
      .replace(/[市区县]/g, "")
      .toLowerCase();
    const mallName = String(item.mall || "")
      .replace(/\s+/g, "")
      .replace(/[市区县]/g, "")
      .toLowerCase();
    return mallName.includes(normalizedKeyword);
  }

  function getRequirements(item) {
    return {
      follow: numberValue(item.follow),
      like: numberValue(item.like),
      collect: numberValue(item.collect),
      comment: numberValue(item.comment)
    };
  }

  function analyzeItem(item) {
    const city = document.getElementById("city").value;
    const mallKeyword = document.getElementById("mallSearch").value;
    const platform = document.getElementById("platform").value;
    const requestedDays = Number(document.getElementById("days").value || 0);
    const requirements = getRequirements(item);
    const unmet = [];

    Object.keys(requirements).forEach(key => {
      const required = requirements[key];
      const available = inputNumber(key);
      if (required > 0 && available < required) {
        unmet.push(`${metricLabels[key]}差${required - available}`);
      }
    });

    if (!Object.values(requirements).some(value => value > 0)) {
      unmet.push("需核对解锁数据");
    }

    const cityMatch = matchesCity(item, city);
    const mallMatch = matchesMall(item, mallKeyword);
    const platformMatch = matchesPlatform(item, platform);
    const dayMatch = !requestedDays || numberValue(item.days) >= requestedDays;

    let score = 0;
    if (cityMatch) score += city ? 60 : 20;
    if (platformMatch) score += 15;
    if (dayMatch) score += 15;
    score += Math.max(0, 20 - unmet.length * 5);

    return {
      item,
      unmet,
      unlocked: unmet.length === 0 && platformMatch && dayMatch && cityMatch && mallMatch,
      visible: (!city || cityMatch) && mallMatch && platformMatch && dayMatch,
      score
    };
  }

  function escapeHtml(value) {
    return String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function render() {
    const city = document.getElementById("city").value.trim();
    const analyzed = SCREEN_DATA.map(analyzeItem).filter(result => result.visible);
    analyzed.sort((a, b) => {
      if (a.unlocked !== b.unlocked) return a.unlocked ? -1 : 1;
      return b.score - a.score;
    });

    document.getElementById("totalCount").textContent = analyzed.length;
    document.getElementById("unlockCount").textContent =
      analyzed.filter(result => result.unlocked).length;
    document.getElementById("citySummary").textContent = city || "全部城市";

    const results = document.getElementById("results");
    if (!analyzed.length) {
      results.innerHTML = '<div class="empty">没有找到符合筛选条件的大屏，请减少城市或平台限制。</div>';
      return;
    }

    results.innerHTML = analyzed.map(result => {
      const item = result.item;
      const requirements = getRequirements(item);
      const requirementTags = Object.keys(requirements)
        .filter(key => requirements[key] > 0)
        .map(key => {
          const available = inputNumber(key);
          const enough = available >= requirements[key];
          return `<span class="tag ${enough ? "good" : ""}">${metricLabels[key]} ${requirements[key]}+</span>`;
        });
      if (!requirementTags.length) requirementTags.push('<span class="tag">需查看解锁说明</span>');

      const location = [item.province, item.city].filter(Boolean).join(" · ");
      const screenCount = item.screenCount ? `开放大屏 ${item.screenCount}块` : "大屏数量待确认";

      return `
        <article class="card ${result.unlocked ? "unlocked" : ""}">
          <div class="card-top">
            <div>
              <div class="location">${escapeHtml(location)}</div>
              <h3>${escapeHtml(item.mall)}</h3>
            </div>
            ${result.unlocked ? '<span class="badge unlocked">数据可解锁</span>' : ""}
          </div>
          <div class="tags">
            ${requirementTags.join("")}
            <span class="tag">${escapeHtml(screenCount)}</span>
            ${item.days ? `<span class="tag">可上屏${escapeHtml(item.days)}天</span>` : ""}
          </div>
          <div class="details">
            ${item.screen ? `<p><strong>大屏信息：</strong>${escapeHtml(item.screen)}</p>` : ""}
          </div>
        </article>`;
    }).join("");
  }

  document.getElementById("analyzeBtn").addEventListener("click", render);
  document.getElementById("resetBtn").addEventListener("click", () => {
    fields.forEach(id => { document.getElementById(id).value = ""; });
    render();
  });
  fields.forEach(id => {
    document.getElementById(id).addEventListener("keydown", event => {
      if (event.key === "Enter") render();
    });
  });
  document.getElementById("mallSearch").addEventListener("input", render);
  document.getElementById("city").addEventListener("input", render);
  document.getElementById("platform").addEventListener("change", render);

  render();
})();
