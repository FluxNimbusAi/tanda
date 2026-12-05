(() => {
  const DEFAULT_PIZZA_SEATS = [
    { id: "maya", handle: "@maya", role: "Organizer", funded: true },
    { id: "carlos", handle: "@carlos", role: "Seat 2", funded: true },
    { id: "sam", handle: "@sam", role: "Seat 3", funded: true },
    { id: "alice", handle: "@alice", role: "Your seat", funded: false }
  ];

  const EXTRA_HANDLES = ["@nina", "@dev", "@leo", "@zoe"];

  const state = {
    tier: "pizza",
    dignityTimeout: false,
    refunded: false,
    pizza: {
      title: "Pizza Night",
      totalUsd: 64,
      seatCount: 4,
      customParsed: false,
      seats: DEFAULT_PIZZA_SEATS.map((s) => ({ ...s })),
      settled: false,
      proofOpen: false,
      copied: false
    },
    tanda: {
      confirmed: false,
      round: 3,
      totalRounds: 8
    },
    family: {
      confirmedCount: 1,
      requiredCount: 2,
      released: false
    },
    firm: {
      title: "Vendor Milestone",
      totalUsd: 250000,
      invoice: "Invoice #4812",
      opsConfirmed: 2,
      opsRequired: 2,
      complianceConfirmed: 1,
      complianceRequired: 1,
      settled: false,
      auditFormat: "pdf"
    },
    pendingPermitAction: null
  };

  function fmtUsd(num) {
    return (
      "$" +
      Number(num).toLocaleString("en-US", {
        minimumFractionDigits: num % 1 === 0 ? 2 : 2,
        maximumFractionDigits: 2
      })
    );
  }

  function buildAuditPackets() {
    const amountStr = `${fmtUsd(state.firm.totalUsd)}\u00A0USDC`;
    return {
      pdf: [
        "TANDABILL CONTROLLER AUDIT PACKET (PDF)",
        "----------------------------------------",
        `Milestone:     ${state.firm.title} — ${state.firm.invoice}`,
        `Pool Amount:   ${amountStr}`,
        "Network:       World Chain Mainnet (480)",
        "Sign-Offs:     Ops (2/2), Compliance (1/1)",
        `Policy Check:  Matches ${state.firm.invoice} · Verified Vendor · Within Q4 Limit`,
        "Recipient:     Northstar Supply Co. (claims settled pool)",
        "Glass Pipe:    $12.50 flat fee -> Community $TANDA Pool",
        "Timeout Rule:  Funders pull back 100% in 1 tap if stalled past 72h"
      ].join("\n"),
      csv: [
        "invoice,milestone_usd,asset,chain_id,ops_signoff,compliance_signoff,fee_usd,fee_destination,status",
        `INV-4812,${state.firm.totalUsd.toFixed(2)},USDC,480,2/2,1/1,12.50,Community $TANDA Pool,READY_TO_SETTLE`
      ].join("\n"),
      json: JSON.stringify(
        {
          invoice: state.firm.invoice,
          vendor: "Northstar Supply Co.",
          amount: `${fmtUsd(state.firm.totalUsd)} USDC`,
          chain_id: 480,
          signoffs: { ops: "2/2", compliance: "1/1" },
          guardian_vision: `Matches ${state.firm.invoice} · Verified Vendor · Within Q4 Limit`,
          settlement_claimer: "Verified Vendor (claims settled pool)",
          glass_pipe_fee: "$12.50 -> Community $TANDA Pool",
          timeout_self_rescue: "100% pull-back in 1 tap after 72h"
        },
        null,
        2
      )
    };
  }

  const livingCard = document.getElementById("livingCard");
  const intentInput = document.getElementById("intentInput");
  const intentParseBtn = document.getElementById("intentParseBtn");
  const dignityToggle = document.getElementById("dignityToggle");
  const scenarioPills = Array.from(document.querySelectorAll(".scenario-pill"));

  const permitBackdrop = document.getElementById("permitSheetBackdrop");
  const permitRuleText = document.getElementById("permitRuleText");
  const permitAmountVal = document.getElementById("permitAmountVal");
  const permitClaimerVal = document.getElementById("permitClaimerVal");
  const confirmPermitBtn = document.getElementById("confirmPermitBtn");
  const closePermitBtn = document.getElementById("closePermitBtn");
  const cancelPermitBtn = document.getElementById("cancelPermitBtn");

  const auditBackdrop = document.getElementById("auditModalBackdrop");
  const auditPreview = document.getElementById("auditPreview");
  const closeAuditBtn = document.getElementById("closeAuditBtn");
  const doneAuditBtn = document.getElementById("doneAuditBtn");
  const auditTabs = Array.from(document.querySelectorAll(".audit-tab"));

  function parseNaturalIntent(raw) {
    const clean = (raw || "").trim();
    if (!clean) return false;
    const lower = clean.toLowerCase();

    // Extract dollar/numeric amounts like "$128", "128", "$75,000", "$250k"
    const kMatch = lower.match(/\$?\s*(\d+(?:\.\d+)?)\s*k\b/);
    const numMatch = clean.match(/\$\s*([\d,]+(?:\.\d+)?)/) || clean.match(/\b(\d{2,6}(?:,\d{3})*(?:\.\d+)?)\b/);
    const seatMatch = lower.match(/\b([2-8])\s*(?:ways?|people|friends?|seats?)\b/);

    let parsedAmount = null;
    if (kMatch) {
      parsedAmount = parseFloat(kMatch[1]) * 1000;
    } else if (numMatch) {
      const candidate = parseFloat(numMatch[1].replace(/,/g, ""));
      if (!Number.isNaN(candidate) && candidate > 0) {
        parsedAmount = candidate;
      }
    }

    if (/(firm|vendor|invoice|compliance|controller|milestone)/.test(lower) || (parsedAmount && parsedAmount >= 5000)) {
      state.firm.totalUsd = parsedAmount && parsedAmount >= 5000 ? parsedAmount : 250000;
      const invMatch = clean.match(/#\s*(\d+)/);
      state.firm.invoice = invMatch ? `Invoice #${invMatch[1]}` : "Invoice #4812";
      state.firm.settled = false;
      setTier("firm");
      return true;
    }

    if (/(family|daniel|backup|bank|guardian|mom|dad)/.test(lower)) {
      setTier("family");
      return true;
    }

    if (/(tanda|circle|weekly|rosa|vouch|round)/.test(lower)) {
      setTier("tanda");
      return true;
    }

    // Default / consumer split parsing (e.g. "Sushi 128 4 ways", "Airbnb $840 6 friends")
    const isSplitCue = /(pizza|sushi|dinner|airbnb|lunch|tab|split|trip|drinks|coffee|ways|friends|seats)/.test(lower);
    if (isSplitCue || parsedAmount || seatMatch) {
      const total = parsedAmount && parsedAmount < 5000 ? parsedAmount : 64;
      const seatsN = seatMatch ? parseInt(seatMatch[1], 10) : 4;
      const titleWord = clean
        .replace(/\$[\d,]+(?:\.\d+)?k?/gi, "")
        .replace(/\b\d+\s*(?:ways?|people|friends?|seats?)\b/gi, "")
        .replace(/\b\d+(?:,\d{3})*(?:\.\d+)?\b/g, "")
        .trim();
      const niceTitle = titleWord
        ? titleWord.replace(/\b\w/g, (c) => c.toUpperCase()).slice(0, 26)
        : "Shared Split";

      const pool = [...DEFAULT_PIZZA_SEATS, ...EXTRA_HANDLES.map((h, i) => ({ id: `extra${i}`, handle: h, role: `Seat ${i + 5}`, funded: true }))];
      state.pizza.title = niceTitle;
      state.pizza.totalUsd = total;
      state.pizza.seatCount = seatsN;
      state.pizza.customParsed = true;
      state.pizza.settled = false;
      state.pizza.proofOpen = false;
      state.pizza.copied = false;
      state.pizza.seats = pool.slice(0, seatsN).map((s, idx) => ({
        ...s,
        funded: idx < seatsN - 1
      }));
      setTier("pizza");
      return true;
    }
    return false;
  }

  function setTier(tier) {
    state.tier = tier;
    state.refunded = false;
    scenarioPills.forEach((pill) => {
      const active = pill.dataset.tier === tier;
      pill.classList.toggle("is-active", active);
      pill.setAttribute("aria-selected", active ? "true" : "false");
    });
    render();
  }

  function resetPizzaToDefault() {
    state.pizza.title = "Pizza Night";
    state.pizza.totalUsd = 64;
    state.pizza.seatCount = 4;
    state.pizza.customParsed = false;
    state.pizza.seats = DEFAULT_PIZZA_SEATS.map((s) => ({ ...s }));
    state.pizza.settled = false;
    state.pizza.proofOpen = false;
    state.pizza.copied = false;
  }

  function flashConfirm(callback) {
    livingCard.classList.add("is-flash");
    window.setTimeout(() => {
      callback();
      livingCard.classList.remove("is-flash");
      render();
    }, 200);
  }

  function openPermitSheet(config) {
    state.pendingPermitAction = config.onConfirm;
    permitRuleText.textContent = config.ruleText;
    permitAmountVal.textContent = config.amountText;
    permitClaimerVal.textContent = config.claimerText;
    confirmPermitBtn.textContent = config.ctaLabel;
    permitBackdrop.hidden = false;
    confirmPermitBtn.focus();
  }

  function closePermitSheet() {
    permitBackdrop.hidden = true;
    state.pendingPermitAction = null;
  }

  function openAuditModal() {
    auditBackdrop.hidden = false;
    renderAuditPreview();
    doneAuditBtn.focus();
  }

  function closeAuditModal() {
    auditBackdrop.hidden = true;
  }

  function renderAuditPreview() {
    const packets = buildAuditPackets();
    auditTabs.forEach((tab) => {
      const active = tab.dataset.format === state.firm.auditFormat;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
    });
    auditPreview.textContent = packets[state.firm.auditFormat];
  }

  function drawSettledOgCanvas(canvas) {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const W = 1200;
    const H = 630;
    const perSeat = fmtUsd(state.pizza.totalUsd / state.pizza.seatCount);

    // 1. Deep obsidian ground + subtle pink/blue glow
    ctx.fillStyle = "#050507";
    ctx.fillRect(0, 0, W, H);

    const pinkGlow = ctx.createRadialGradient(210, 90, 20, 210, 90, 460);
    pinkGlow.addColorStop(0, "rgba(255, 62, 127, 0.16)");
    pinkGlow.addColorStop(1, "rgba(5, 5, 7, 0)");
    ctx.fillStyle = pinkGlow;
    ctx.fillRect(0, 0, W, H);

    const blueGlow = ctx.createRadialGradient(990, 520, 20, 990, 520, 520);
    blueGlow.addColorStop(0, "rgba(62, 200, 255, 0.14)");
    blueGlow.addColorStop(1, "rgba(5, 5, 7, 0)");
    ctx.fillStyle = blueGlow;
    ctx.fillRect(0, 0, W, H);

    // 2. True Double-Outline Neon Shield (top-left)
    const rimGrad = ctx.createLinearGradient(64, 62, 114, 124);
    rimGrad.addColorStop(0, "#ff3e7f");
    rimGrad.addColorStop(1, "#3ec8ff");

    ctx.save();
    ctx.beginPath();
    ctx.moveTo(89, 62);
    ctx.lineTo(114, 72);
    ctx.lineTo(114, 92);
    ctx.bezierCurveTo(114, 108, 103, 120, 89, 125);
    ctx.bezierCurveTo(75, 120, 64, 108, 64, 92);
    ctx.lineTo(64, 72);
    ctx.closePath();
    ctx.fillStyle = "rgba(62, 200, 255, 0.10)";
    ctx.fill();
    ctx.lineWidth = 4;
    ctx.strokeStyle = rimGrad;
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(89, 71);
    ctx.lineTo(106, 78);
    ctx.lineTo(106, 92);
    ctx.bezierCurveTo(106, 103, 98, 112, 89, 116);
    ctx.bezierCurveTo(80, 112, 72, 103, 72, 92);
    ctx.lineTo(72, 78);
    ctx.closePath();
    ctx.lineWidth = 2;
    ctx.strokeStyle = "rgba(255, 255, 255, 0.24)";
    ctx.stroke();
    ctx.restore();

    // 3. Unified TandaBill wordmark
    ctx.fillStyle = "#f3f5fa";
    ctx.font = "700 34px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif";
    ctx.textBaseline = "middle";
    ctx.fillText("TandaBill", 136, 94);

    // 4. Centered SETTLED pill (top-right)
    const pillX = 954;
    const pillY = 66;
    const pillW = 182;
    const pillH = 54;
    ctx.beginPath();
    ctx.roundRect(pillX, pillY, pillW, pillH, 27);
    ctx.fillStyle = "rgba(50, 213, 131, 0.12)";
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = "rgba(50, 213, 131, 0.55)";
    ctx.stroke();

    ctx.fillStyle = "#6ce9a6";
    ctx.font = "700 22px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("SETTLED", pillX + pillW / 2, pillY + pillH / 2 + 1);

    // 5. Fiat-first unbroken headline + human subline
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = "#ffffff";
    ctx.font = "700 62px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif";
    ctx.fillText(`${state.pizza.title}, split ${state.pizza.seatCount} ways.`, 64, 260);
    ctx.fillText(`${perSeat}\u00A0each \u2014 settled in USDC.`, 64, 342);

    ctx.fillStyle = "#a6aec3";
    ctx.font = "500 32px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif";
    ctx.fillText("Nobody chased anybody. It just settled.", 64, 418);

    // 6. Crisp lifted-luminance footer
    ctx.fillStyle = "#b7c3dc";
    ctx.font = "600 26px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif";
    ctx.fillText("tandabill.world", 64, 558);
  }

  function renderDignityState() {
    const shareByTier = {
      pizza: `${fmtUsd(state.pizza.totalUsd / state.pizza.seatCount)}\u00A0USDC`,
      tanda: "$200.00\u00A0USDC",
      family: "$1,500.00\u00A0USDC",
      firm: `${fmtUsd(state.firm.totalUsd)}\u00A0USDC`
    };
    const share = shareByTier[state.tier];
    livingCard.className = "living-card is-dignity";
    livingCard.innerHTML = `
      <div class="card-top">
        <span class="eyebrow">72-HOUR SELF-RESCUE</span>
        <span class="status-pill is-dignity">${state.refunded ? "PULLED BACK" : "READY TO PULL"}</span>
      </div>
      <div class="hero-amount-block">
        <h1 class="card-title">${state.refunded ? "Full share returned." : "72h hold window ended."}</h1>
        <p class="card-subtitle">
          ${
            state.refunded
              ? `Your <span class="money-nowrap">${share}</span> landed back in your wallet — zero support tickets, zero fees.`
              : `Hold window ended — your full share (<span class="money-nowrap">${share}</span>) is untouched and ready to pull back in 1 tap.`
          }
        </p>
      </div>
      <div class="info-panel">
        <div class="info-row">
          <span class="info-k">Protected balance</span>
          <span class="info-v money-nowrap">${share}</span>
        </div>
        <div class="info-row">
          <span class="info-k">Exit condition</span>
          <span class="info-v">72h timeout reached</span>
        </div>
        <div class="info-row">
          <span class="info-k">Recovery path</span>
          <span class="info-v">Direct 1-tap self-refund</span>
        </div>
      </div>
      <div class="action-stack">
        ${
          state.refunded
            ? `<button id="exitDignityBtn" class="cta-secondary" type="button">Return to live view</button>`
            : `<button id="pullRefundBtn" class="cta-primary is-dignity" type="button">Pull back 100% (${share})</button>`
        }
      </div>
    `;

    const pullBtn = document.getElementById("pullRefundBtn");
    if (pullBtn) {
      pullBtn.addEventListener("click", () => {
        flashConfirm(() => {
          state.refunded = true;
        });
      });
    }
    const exitBtn = document.getElementById("exitDignityBtn");
    if (exitBtn) {
      exitBtn.addEventListener("click", () => {
        state.dignityTimeout = false;
        state.refunded = false;
        dignityToggle.setAttribute("aria-pressed", "false");
        render();
      });
    }
  }

  function renderPizza() {
    const fundedCount = state.pizza.seats.filter((s) => s.funded).length;
    const perSeat = fmtUsd(state.pizza.totalUsd / state.pizza.seatCount);
    const totalFmt = fmtUsd(state.pizza.totalUsd);

    if (state.pizza.settled) {
      livingCard.className = "living-card is-flash";
      livingCard.innerHTML = `
        <div class="card-top">
          <span class="eyebrow">SETTLED RECEIPT · 1200×630 CARD</span>
          <span class="status-pill is-settled">SETTLED · 200ms</span>
        </div>
        <div class="og-canvas-wrap">
          <canvas id="ogPreviewCanvas" class="og-canvas" width="1200" height="630" aria-label="Shareable 1200 by 630 TandaBill Settled Receipt Card"></canvas>
        </div>
        <p class="glass-pipe">
          <span class="glass-pipe-dot" aria-hidden="true"></span>
          <span><span class="money-nowrap">$0.12</span> protocol fee routed to the Community $TANDA Pool</span>
        </p>
        <div class="dual-actions">
          <button id="downloadOgBtn" class="cta-secondary" type="button">Download 1200×630 PNG</button>
          <button id="copyProofBtn" class="cta-secondary ${state.pizza.copied ? "is-copied" : ""}" type="button">
            ${state.pizza.copied ? "Copied ✓" : "Copy Proof Link"}
          </button>
        </div>
        <div class="action-stack">
          <button id="toggleProofBtn" class="cta-secondary" type="button" aria-expanded="${state.pizza.proofOpen ? "true" : "false"}">
            ${state.pizza.proofOpen ? "Hide World Chain (480) Proof" : "Verify on World Chain (480)"}
          </button>
        </div>
        <div id="proofDrawer" class="proof-drawer" ${state.pizza.proofOpen ? "" : "hidden"}>
          <div class="info-row">
            <span class="info-k">Network</span>
            <span class="info-v">World Chain Mainnet (480)</span>
          </div>
          <div class="info-row">
            <span class="info-k">Pool claimed by</span>
            <span class="info-v">@maya (organizer) · ${totalFmt}</span>
          </div>
          <div class="info-row">
            <span class="info-k">Seats confirmed</span>
            <span class="info-v">${state.pizza.seatCount} of ${state.pizza.seatCount} (${perSeat}\u00A0USDC each)</span>
          </div>
          <div class="info-row">
            <span class="info-k">Approval rule</span>
            <span class="info-v">Permit2 exact-amount · 5m TTL</span>
          </div>
          <div class="info-row">
            <span class="info-k">Self-rescue</span>
            <span class="info-v">72h timeout pull-back guarantee</span>
          </div>
        </div>
        <div class="action-stack">
          <button id="resetPizzaBtn" class="cta-secondary" type="button">Back to active split</button>
        </div>
      `;

      const canvas = document.getElementById("ogPreviewCanvas");
      drawSettledOgCanvas(canvas);

      document.getElementById("downloadOgBtn").addEventListener("click", () => {
        const link = document.createElement("a");
        link.download = "tandabill-settled-1200x630.png";
        link.href = canvas.toDataURL("image/png");
        link.click();
      });

      document.getElementById("copyProofBtn").addEventListener("click", () => {
        const proofUrl = "https://app.tandabill.world/proofs";
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(proofUrl).catch(() => {});
        }
        state.pizza.copied = true;
        render();
      });

      document.getElementById("toggleProofBtn").addEventListener("click", () => {
        state.pizza.proofOpen = !state.pizza.proofOpen;
        render();
      });

      document.getElementById("resetPizzaBtn").addEventListener("click", () => {
        state.pizza.settled = false;
        state.pizza.proofOpen = false;
        state.pizza.copied = false;
        if (state.pizza.seats.length > 0) {
          state.pizza.seats[state.pizza.seats.length - 1].funded = false;
        }
        render();
      });
      return;
    }

    livingCard.className = "living-card";
    const seatButtons = state.pizza.seats
      .map(
        (seat) => `
        <button class="seat-chip ${seat.funded ? "is-funded" : ""}" type="button" data-seat="${seat.id}">
          <span class="seat-name">${seat.handle}</span>
          <span class="seat-state">${seat.funded ? "Confirmed ✓" : "Tap to claim"}</span>
        </button>`
      )
      .join("");

    const bucketText = state.pizza.customParsed
      ? `AI Split: ${state.pizza.seatCount} equal shares of ${totalFmt} (${perSeat} each)`
      : `For the Table: shared apps split 4 ways ($16.00 total)`;

    livingCard.innerHTML = `
      <div class="card-top">
        <span class="eyebrow eyebrow-pink">TIER 1 · SNAP &amp; SETTLE</span>
        <span class="status-pill">${fundedCount} of ${state.pizza.seatCount} confirmed</span>
      </div>
      <div class="hero-amount-block">
        <h1 class="card-title">${state.pizza.title} — <span class="money-nowrap">${totalFmt}</span></h1>
        <p class="card-subtitle"><span class="money-nowrap">${perSeat}\u00A0USDC</span> per seat · @maya claims the <span class="money-nowrap">${totalFmt}</span> pool once all ${state.pizza.seatCount} confirm.</p>
      </div>
      <div class="receipt-snap">
        <div class="receipt-snap-row">
          <span class="crop-badge">Crop-Verify Total · <span class="money-nowrap">${totalFmt}</span></span>
          <span class="info-k">${state.pizza.seatCount} seats</span>
        </div>
        <div class="receipt-snap-row">
          <span class="table-bucket-pill">${bucketText}</span>
        </div>
      </div>
      <div class="seat-grid" aria-label="Crowd-claim seats">
        ${seatButtons}
      </div>
      <p class="honor-line">${
        state.pizza.customParsed
          ? "Tap any seat above to simulate confirmation, or lock your exact share below."
          : "Alice covered the table's shared apps — tap your seat above or lock your share below."
      }</p>
      <div class="action-stack">
        <button id="lockPizzaBtn" class="cta-primary" type="button">
          ${fundedCount === state.pizza.seatCount ? `Settle & Release ${totalFmt} Pool` : `Lock ${perSeat}\u00A0USDC`}
        </button>
      </div>
      <p class="money-rule-note">Funders self-refund 100% in 1 tap only if the bill hits the 72h timeout.</p>
    `;

    livingCard.querySelectorAll("[data-seat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const seat = state.pizza.seats.find((s) => s.id === btn.dataset.seat);
        if (seat) {
          seat.funded = !seat.funded;
          render();
        }
      });
    });

    document.getElementById("lockPizzaBtn").addEventListener("click", () => {
      openPermitSheet({
        ruleText: `Locks exactly ${perSeat}\u00A0USDC for this bill only; expires in 5 minutes.`,
        amountText: `${perSeat}\u00A0USDC`,
        claimerText: `@maya claims the ${totalFmt} pool`,
        ctaLabel: "Confirm & Settle (200ms)",
        onConfirm: () => {
          state.pizza.seats.forEach((s) => {
            s.funded = true;
          });
          state.pizza.settled = true;
        }
      });
    });
  }

  function renderTanda() {
    livingCard.className = state.tanda.confirmed ? "living-card is-flash" : "living-card";
    livingCard.innerHTML = `
      <div class="card-top">
        <span class="eyebrow">TIER 2 · CULTURAL TANDA</span>
        <span class="status-pill ${state.tanda.confirmed ? "is-settled" : ""}">
          ${state.tanda.confirmed ? "ROUND 3 SETTLED" : "ROUND 3 OF 8"}
        </span>
      </div>
      <div class="hero-amount-block">
        <h1 class="card-title">8-Person Weekly Circle · <span class="money-nowrap">$200/wk</span></h1>
        <p class="card-subtitle">This week's <span class="money-nowrap">$1,600.00</span> pool goes to <strong>@rosa</strong> once all 8 seats confirm.</p>
      </div>
      <div class="badge-row">
        <span class="trust-tag">World ID 4.0 · 14 mo verified tenure</span>
        <span class="trust-tag is-green">Social Vouch: @elena vouched for @mateo</span>
      </div>
      <div class="info-panel">
        <div class="info-row">
          <span class="info-k">Your weekly share</span>
          <span class="info-v money-nowrap">$200.00\u00A0USDC</span>
        </div>
        <div class="info-row">
          <span class="info-k">Collateral required</span>
          <span class="info-v">$0 (Social Vouch active)</span>
        </div>
        <div class="info-row">
          <span class="info-k">Round recipient</span>
          <span class="info-v">@rosa claims settled pool</span>
        </div>
      </div>
      <div class="action-stack">
        ${
          state.tanda.confirmed
            ? `<button id="resetTandaBtn" class="cta-secondary" type="button">Reset round preview</button>`
            : `<button id="confirmTandaBtn" class="cta-primary" type="button">Confirm Round 3 ($200.00\u00A0USDC)</button>`
        }
      </div>
      <p class="money-rule-note">Quiet community accountability — no social pressure, no public rankings. If a round stalls past 72h, every member pulls back 100% in 1 tap.</p>
    `;

    const confirmBtn = document.getElementById("confirmTandaBtn");
    if (confirmBtn) {
      confirmBtn.addEventListener("click", () => {
        openPermitSheet({
          ruleText: "Locks exactly $200.00\u00A0USDC for Round 3 only; expires in 5 minutes.",
          amountText: "$200.00\u00A0USDC",
          claimerText: "@rosa claims the $1,600.00 pool",
          ctaLabel: "Confirm Round 3",
          onConfirm: () => {
            state.tanda.confirmed = true;
          }
        });
      });
    }
    const resetBtn = document.getElementById("resetTandaBtn");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        state.tanda.confirmed = false;
        render();
      });
    }
  }

  function renderFamily() {
    livingCard.className = state.family.released ? "living-card is-flash" : "living-card";
    livingCard.innerHTML = `
      <div class="card-top">
        <span class="eyebrow">TIER 3 · FAMILY SAFETY NET</span>
        <span class="status-pill ${state.family.released ? "is-settled" : ""}">
          ${state.family.released ? "2 OF 2 CONFIRMED" : `${state.family.confirmedCount} OF ${state.family.requiredCount} BACKUPS`}
        </span>
      </div>
      <div class="hero-amount-block">
        <h1 class="card-title">Trusted Backups · <span class="money-nowrap">$1,500\u00A0USDC</span></h1>
        <p class="card-subtitle">Protected by 2-of-3 family Trusted Backups so nobody loses savings to one mistake.</p>
      </div>
      <div class="guardian-prompt">
        <span class="eyebrow eyebrow-pink">GUARDIAN VISION</span>
        <p>Daniel wants to move <span class="money-nowrap">$1,500\u00A0USDC</span> to his bank wallet. Tap Confirm only if you spoke to him.</p>
      </div>
      <div class="info-panel">
        <div class="info-row">
          <span class="info-k">Trusted Backups</span>
          <span class="info-v">Daniel, Mom (confirmed), You</span>
        </div>
        <div class="info-row">
          <span class="info-k">30-day Check-In Timer</span>
          <span class="info-v">Next quiet check-in: 24 days</span>
        </div>
      </div>
      <div class="action-stack">
        ${
          state.family.released
            ? `<button id="resetFamilyBtn" class="cta-secondary" type="button">Reset family request</button>`
            : `<button id="confirmFamilyBtn" class="cta-primary" type="button">Confirm — I spoke to Daniel</button>`
        }
      </div>
      <p class="money-rule-note">If Daniel cancels or backup checks stall past 72h, funds stay untouched and pull back in 1 tap.</p>
    `;

    const confirmBtn = document.getElementById("confirmFamilyBtn");
    if (confirmBtn) {
      confirmBtn.addEventListener("click", () => {
        flashConfirm(() => {
          state.family.confirmedCount = 2;
          state.family.released = true;
        });
      });
    }
    const resetBtn = document.getElementById("resetFamilyBtn");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        state.family.confirmedCount = 1;
        state.family.released = false;
        render();
      });
    }
  }

  function renderFirm() {
    const firmFmt = fmtUsd(state.firm.totalUsd);
    livingCard.className = state.firm.settled ? "living-card is-flash" : "living-card";
    livingCard.innerHTML = `
      <div class="card-top">
        <span class="eyebrow">TIER 4 · GLOBAL MILESTONE</span>
        <span class="status-pill ${state.firm.settled ? "is-settled" : ""}">
          ${state.firm.settled ? "SETTLED · 480 PROOF" : "READY TO RELEASE"}
        </span>
      </div>
      <div class="hero-amount-block">
        <h1 class="card-title">${state.firm.title} — <span class="money-nowrap">${firmFmt}\u00A0USDC</span></h1>
        <p class="card-subtitle">Northstar Supply Co. claims the <span class="money-nowrap">${firmFmt}</span> milestone pool upon role sign-off.</p>
      </div>
      <div class="badge-row">
        <span class="trust-tag is-green">Ops ${state.firm.opsConfirmed}/${state.firm.opsRequired}</span>
        <span class="trust-tag is-green">Compliance ${state.firm.complianceConfirmed}/${state.firm.complianceRequired}</span>
      </div>
      <div class="guardian-prompt">
        <span class="eyebrow">GUARDIAN VISION POLICY CHECK</span>
        <p>Matches ${state.firm.invoice} · Verified Vendor · Within Q4 Limit</p>
      </div>
      <p class="glass-pipe">
        <span class="glass-pipe-dot" aria-hidden="true"></span>
        <span><span class="money-nowrap">$12.50</span> flat protocol fee routed straight to the Community $TANDA Pool</span>
      </p>
      <div class="action-stack">
        ${
          state.firm.settled
            ? `<button id="resetFirmBtn" class="cta-secondary" type="button">Reset milestone preview</button>`
            : `<button id="releaseFirmBtn" class="cta-primary" type="button">Release ${firmFmt}\u00A0USDC</button>`
        }
        <button id="openAuditBtn" class="cta-secondary" type="button">1-Click Audit Packet (PDF · CSV · JSON)</button>
      </div>
      <p class="money-rule-note">Same calm escrow logic as a dinner split — if a milestone stalls past 72h, treasury pulls back 100% in 1 tap.</p>
    `;

    const releaseBtn = document.getElementById("releaseFirmBtn");
    if (releaseBtn) {
      releaseBtn.addEventListener("click", () => {
        openPermitSheet({
          ruleText: `Authorizes exact ${firmFmt}\u00A0USDC milestone release for ${state.firm.invoice}; expires in 5 minutes.`,
          amountText: `${firmFmt}\u00A0USDC`,
          claimerText: "Northstar Supply Co. (verified vendor)",
          ctaLabel: "Release Milestone (200ms)",
          onConfirm: () => {
            state.firm.settled = true;
          }
        });
      });
    }
    const resetBtn = document.getElementById("resetFirmBtn");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        state.firm.settled = false;
        render();
      });
    }
    document.getElementById("openAuditBtn").addEventListener("click", openAuditModal);
  }

  function render() {
    if (state.dignityTimeout) {
      renderDignityState();
      return;
    }
    if (state.tier === "pizza") renderPizza();
    else if (state.tier === "tanda") renderTanda();
    else if (state.tier === "family") renderFamily();
    else renderFirm();
  }

  scenarioPills.forEach((pill) => {
    pill.addEventListener("click", () => {
      if (pill.dataset.tier === "pizza") {
        resetPizzaToDefault();
      }
      setTier(pill.dataset.tier);
    });
  });

  intentInput.addEventListener("input", () => {
    parseNaturalIntent(intentInput.value);
  });

  intentParseBtn.addEventListener("click", () => {
    parseNaturalIntent(intentInput.value);
  });

  dignityToggle.addEventListener("click", () => {
    state.dignityTimeout = !state.dignityTimeout;
    state.refunded = false;
    dignityToggle.setAttribute("aria-pressed", state.dignityTimeout ? "true" : "false");
    render();
  });

  confirmPermitBtn.addEventListener("click", () => {
    const fn = state.pendingPermitAction;
    closePermitSheet();
    if (fn) flashConfirm(fn);
  });

  closePermitBtn.addEventListener("click", closePermitSheet);
  cancelPermitBtn.addEventListener("click", closePermitSheet);
  permitBackdrop.addEventListener("click", (e) => {
    if (e.target === permitBackdrop) closePermitSheet();
  });

  auditTabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      state.firm.auditFormat = tab.dataset.format;
      renderAuditPreview();
    });
  });

  closeAuditBtn.addEventListener("click", closeAuditModal);
  doneAuditBtn.addEventListener("click", closeAuditModal);
  auditBackdrop.addEventListener("click", (e) => {
    if (e.target === auditBackdrop) closeAuditModal();
  });

  render();
})();
