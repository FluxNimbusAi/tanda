(function () {
  var data = window.V3_FLAGSHIP_DATA;
  if (!data) return;

  var lang = "en";
  var activeTier = "t1";

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        if (k === "className") node.className = attrs[k];
        else node.setAttribute(k, attrs[k]);
      });
    }
    if (typeof text === "string") node.textContent = text;
    return node;
  }

  function render() {
    var copy = data.i18n[lang] || data.i18n.en;
    document.getElementById("pageSubtitle").textContent = copy.subtitle;
    document.getElementById("bandsTitle").textContent = copy.bandsTitle;
    document.getElementById("proofsTitle").textContent = copy.proofsTitle;

    var langBox = document.getElementById("langSwitch");
    langBox.replaceChildren();
    Object.keys(data.i18n).forEach(function (k) {
      var btn = el("button", { type: "button", "aria-pressed": k === lang ? "true" : "false" }, data.i18n[k].code);
      btn.addEventListener("click", function () { lang = k; render(); });
      langBox.appendChild(btn);
    });

    var tabs = document.getElementById("tierTabs");
    tabs.replaceChildren();
    copy.tiers.forEach(function (t) {
      var btn = el("button", { type: "button", role: "tab", "aria-selected": t.id === activeTier ? "true" : "false" }, t.name);
      btn.addEventListener("click", function () { activeTier = t.id; render(); });
      tabs.appendChild(btn);
    });

    var tier = copy.tiers.find(function (t) { return t.id === activeTier; }) || copy.tiers[0];
    var panel = document.getElementById("tierPanel");
    panel.replaceChildren(
      el("div", { className: "law-callout" }, copy.claimLaw),
      el("div", { className: "row" }, undefined)
    );
    panel.lastChild.append(el("strong", null, tier.share), el("span", null, tier.rule));

    var bandsBox = document.getElementById("bandsTable");
    bandsBox.replaceChildren();
    data.bands.forEach(function (b) {
      var row = el("div", { className: "row" });
      row.append(
        el("strong", null, b.band + " · " + b.label),
        el("span", null, "Human: " + b.human + " | BiStander: " + b.bistander + " | HBA: " + b.hba)
      );
      bandsBox.appendChild(row);
    });

    var proofsBox = document.getElementById("proofsBody");
    proofsBox.replaceChildren();
    Object.keys(data.contracts).forEach(function (name) {
      var row = el("div", { className: "row" });
      row.append(el("span", null, name), el("code", null, data.contracts[name]));
      proofsBox.appendChild(row);
    });
    var meta = el("div", { className: "row" });
    meta.append(el("span", null, "Support & App ID"), el("code", null, data.supportEmail + " · " + data.miniappId));
    proofsBox.appendChild(meta);
  }

  render();
})();
