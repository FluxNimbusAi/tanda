(function () {
  var data = window.V3_FLAGSHIP_DATA;
  if (!data) return;

  var state = {
    lang: "en",
    activeTier: "t1",
    band: "B3",
    cls: "human",
    billAmount: 250,
    mandateCap: 750,
    txCount: 1,
    revoked: false,
    activeAttack: null
  };

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        if (k === "className") node.className = attrs[k];
        else node.setAttribute(k, String(attrs[k]));
      });
    }
    if (typeof text === "string") node.textContent = text;
    return node;
  }

  function fmtUsdc(val) {
    return Number(val).toLocaleString("en-US") + " USDC";
  }

  function syncSliderCss(input) {
    input.style.setProperty("--attr-min", input.min || "0");
    input.style.setProperty("--attr-max", input.max || "100");
    input.style.setProperty("--control-value", input.value);
  }

  function computeSimulation() {
    var b = data.bands.find(function (x) { return x.band === state.band; }) || data.bands[0];
    var cap = 0;
    if (state.cls === "human") {
      cap = b.human;
    } else if (state.cls === "bistander") {
      cap = Math.min(b.bistander, data.bistanderCeiling);
    } else if (state.cls === "standalone") {
      cap = Math.min(b.human, data.standaloneCeiling);
    } else if (state.cls === "hba") {
      if (state.revoked) {
        cap = 0;
      } else {
        var windowShare = Math.floor(data.rollingWindow24h / Math.max(1, state.txCount));
        cap = Math.min(b.hba, state.mandateCap, windowShare);
      }
    }
    var allowedEscrow = Math.min(state.billAmount, cap);
    var forfeitTotal = b.forfeit.river + b.forfeit.stake + b.forfeit.devaluation;
    var pstiHolds = allowedEscrow < forfeitTotal;
    return {
      bandObj: b,
      cap: cap,
      allowedEscrow: allowedEscrow,
      forfeitTotal: forfeitTotal,
      pstiHolds: pstiHolds,
      clamped: state.billAmount > cap
    };
  }

  function renderVerdict(copy) {
    var box = document.getElementById("simVerdictBox");
    var res = computeSimulation();
    var isRevoked = state.cls === "hba" && state.revoked;
    box.className = "verdict-box" + (isRevoked ? " is-revoked" : "");

    var badgeText = isRevoked
      ? copy.revokedBadge
      : (res.clamped ? copy.cappedBadge + " · " : "") + (res.pstiHolds ? copy.passBadge : "");

    var pill = el("span", { className: "verdict-pill" }, badgeText);
    var formula = el("p", { className: "subtitle" }, copy.pstiFormula);

    var metrics = el("div", { className: "metrics-row" });
    var m1 = el("div", { className: "metric" });
    m1.append(el("small", null, copy.effectiveCapLabel), el("strong", null, fmtUsdc(res.cap)));
    var m2 = el("div", { className: "metric" });
    m2.append(el("small", null, copy.allowedEscrowLabel), el("strong", null, fmtUsdc(res.allowedEscrow)));
    var m3 = el("div", { className: "metric" });
    m3.append(
      el("small", null, copy.breachVsForfeitLabel),
      el("strong", null, fmtUsdc(res.allowedEscrow) + " < " + fmtUsdc(res.forfeitTotal))
    );
    metrics.append(m1, m2, m3);

    var nodes = [pill, formula, metrics];
    if (state.activeAttack) {
      var atk = data.attacks.find(function (a) { return a.id === state.activeAttack; });
      if (atk) {
        var callout = el("div", { className: "law-callout" });
        callout.append(
          el("strong", null, (atk.title[state.lang] || atk.title.en) + ": "),
          el("span", null, (atk.vector[state.lang] || atk.vector.en) + " — " + (atk.defense[state.lang] || atk.defense.en))
        );
        nodes.push(callout);
      }
    }
    box.replaceChildren.apply(box, nodes);
  }

  function renderAll() {
    var copy = data.i18n[state.lang] || data.i18n.en;
    document.documentElement.lang = state.lang;

    document.getElementById("pageTitle").textContent = copy.title;
    document.getElementById("pageSubtitle").textContent = copy.subtitle;
    document.getElementById("tiersHeading").textContent = copy.tiersTitle;
    document.getElementById("simTitle").textContent = copy.simTitle;
    document.getElementById("simLead").textContent = copy.simLead;
    document.getElementById("lblBand").textContent = copy.lblBand;
    document.getElementById("lblClass").textContent = copy.lblClass;
    document.getElementById("lblAmount").textContent = copy.lblAmount;
    document.getElementById("lblMandate").textContent = copy.lblMandate;
    document.getElementById("lblTxCount").textContent = copy.lblTxCount;
    document.getElementById("lblRevoke").textContent = copy.lblRevoke;
    document.getElementById("attackPresetsLabel").textContent = copy.attackPresetsLabel;
    document.getElementById("bandsTitle").textContent = copy.bandsTitle;
    document.getElementById("proofsTitle").textContent = copy.proofsTitle;

    var langBtns = document.getElementById("langSwitch").querySelectorAll("button");
    Array.prototype.forEach.call(langBtns, function (btn) {
      var k = btn.getAttribute("data-lang");
      btn.setAttribute("aria-pressed", k === state.lang ? "true" : "false");
    });

    var tabsBox = document.getElementById("tierTabs");
    tabsBox.replaceChildren();
    copy.tiers.forEach(function (t) {
      var selected = t.id === state.activeTier;
      var btn = el("button", {
        type: "button",
        id: "tab-" + t.id,
        role: "tab",
        "aria-selected": selected ? "true" : "false",
        tabindex: selected ? "0" : "-1",
        "data-tier": t.id
      }, t.name);
      btn.addEventListener("click", function () {
        state.activeTier = t.id;
        renderAll();
      });
      tabsBox.appendChild(btn);
    });

    var activeTierObj = copy.tiers.find(function (t) { return t.id === state.activeTier; }) || copy.tiers[0];
    var panel = document.getElementById("tierPanel");
    panel.setAttribute("aria-labelledby", "tab-" + activeTierObj.id);
    document.getElementById("tierClaimLaw").textContent = copy.claimLaw;
    document.getElementById("tierShareVal").textContent = activeTierObj.share;
    document.getElementById("tierRuleVal").textContent = activeTierObj.rule;

    var classSelect = document.getElementById("classSelect");
    Array.prototype.forEach.call(classSelect.options, function (opt) {
      if (copy.classes[opt.value]) opt.textContent = copy.classes[opt.value];
    });
    classSelect.value = state.cls;

    var bandSelect = document.getElementById("bandSelect");
    Array.prototype.forEach.call(bandSelect.options, function (opt) {
      var bObj = data.bands.find(function (x) { return x.band === opt.value; });
      if (bObj) opt.textContent = bObj.band + " · " + (bObj.label[state.lang] || bObj.label.en);
    });
    bandSelect.value = state.band;

    var amtInput = document.getElementById("billAmountInput");
    amtInput.value = String(state.billAmount);
    amtInput.setAttribute("aria-valuetext", fmtUsdc(state.billAmount));
    document.getElementById("billAmountDisplay").textContent = fmtUsdc(state.billAmount);
    syncSliderCss(amtInput);

    var mInput = document.getElementById("hbaMandateInput");
    mInput.value = String(state.mandateCap);
    mInput.setAttribute("aria-valuetext", fmtUsdc(state.mandateCap));
    document.getElementById("hbaMandateDisplay").textContent = fmtUsdc(state.mandateCap);
    syncSliderCss(mInput);

    var nInput = document.getElementById("hbaTxCountInput");
    nInput.value = String(state.txCount);
    nInput.setAttribute("aria-valuetext", String(state.txCount));
    document.getElementById("hbaTxCountDisplay").textContent = String(state.txCount);
    syncSliderCss(nInput);

    document.getElementById("rth5RevokeInput").checked = state.revoked;

    var presetBox = document.getElementById("attackPresets");
    presetBox.replaceChildren();
    data.attacks.forEach(function (atk) {
      var btn = el("button", {
        type: "button",
        "aria-pressed": state.activeAttack === atk.id ? "true" : "false"
      }, atk.title[state.lang] || atk.title.en);
      btn.addEventListener("click", function () {
        state.band = atk.band;
        state.cls = atk.cls;
        state.billAmount = atk.billAmount;
        state.mandateCap = atk.mandateCap;
        state.txCount = atk.txCount;
        state.revoked = atk.revoked;
        state.activeAttack = atk.id;
        renderAll();
      });
      presetBox.appendChild(btn);
    });

    renderVerdict(copy);

    var bandsBox = document.getElementById("bandsTable");
    bandsBox.replaceChildren();
    data.bands.forEach(function (b) {
      var row = el("div", { className: "row" });
      var lbl = b.label[state.lang] || b.label.en;
      row.append(
        el("strong", null, b.band + " · " + lbl),
        el("span", null, "Human: " + b.human + " | BiStander: " + b.bistander + " | HBA: " + b.hba + " | Bot: " + b.standaloneBot)
      );
      bandsBox.appendChild(row);
    });

    var proofsBox = document.getElementById("proofsBody");
    proofsBox.replaceChildren();
    data.contracts.forEach(function (c) {
      var row = el("div", { className: "row" });
      var link = el("a", { href: "https://worldscan.org/address/" + c.address, rel: "noopener" });
      link.appendChild(el("code", null, c.address));
      row.append(el("span", null, c.name), link);
      proofsBox.appendChild(row);
    });
    data.settledReceipts.forEach(function (rec) {
      var row = el("div", { className: "row" });
      var link = el("a", { href: "https://worldscan.org/tx/" + rec.tx, rel: "noopener" });
      link.appendChild(el("code", null, rec.address.slice(0, 10) + "..." + rec.address.slice(-6) + " · #" + rec.block));
      row.append(el("strong", null, rec.label), link);
      proofsBox.appendChild(row);
    });
  }

  function wireEvents() {
    var langBtns = document.getElementById("langSwitch").querySelectorAll("button");
    Array.prototype.forEach.call(langBtns, function (btn) {
      btn.addEventListener("click", function () {
        state.lang = btn.getAttribute("data-lang");
        renderAll();
      });
    });

    var tabsBox = document.getElementById("tierTabs");
    tabsBox.addEventListener("keydown", function (e) {
      var keys = ["ArrowLeft", "ArrowRight", "Home", "End"];
      if (keys.indexOf(e.key) < 0) return;
      var copy = data.i18n[state.lang] || data.i18n.en;
      var idx = copy.tiers.findIndex(function (t) { return t.id === state.activeTier; });
      if (e.key === "ArrowRight") idx = (idx + 1) % copy.tiers.length;
      else if (e.key === "ArrowLeft") idx = (idx - 1 + copy.tiers.length) % copy.tiers.length;
      else if (e.key === "Home") idx = 0;
      else if (e.key === "End") idx = copy.tiers.length - 1;
      state.activeTier = copy.tiers[idx].id;
      renderAll();
      var targetBtn = document.getElementById("tab-" + state.activeTier);
      if (targetBtn) targetBtn.focus();
    });

    document.getElementById("bandSelect").addEventListener("change", function (e) {
      state.band = e.target.value;
      state.activeAttack = null;
      renderAll();
    });
    document.getElementById("classSelect").addEventListener("change", function (e) {
      state.cls = e.target.value;
      state.activeAttack = null;
      renderAll();
    });
    document.getElementById("billAmountInput").addEventListener("input", function (e) {
      state.billAmount = Number(e.target.value);
      state.activeAttack = null;
      renderAll();
    });
    document.getElementById("hbaMandateInput").addEventListener("input", function (e) {
      state.mandateCap = Number(e.target.value);
      state.activeAttack = null;
      renderAll();
    });
    document.getElementById("hbaTxCountInput").addEventListener("input", function (e) {
      state.txCount = Number(e.target.value);
      state.activeAttack = null;
      renderAll();
    });
    document.getElementById("rth5RevokeInput").addEventListener("change", function (e) {
      state.revoked = Boolean(e.target.checked);
      state.activeAttack = null;
      renderAll();
    });
  }

  wireEvents();
  renderAll();
})();
