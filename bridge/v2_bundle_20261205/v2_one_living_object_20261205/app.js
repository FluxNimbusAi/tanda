(() => {
  const state = {
    tier: "pizza",
    dignityTimeout: false,
    refunded: false,
    pizza: {
      seats: [
        { id: "maya", handle: "@maya", role: "Organizer", funded: true },
        { id: "carlos", handle: "@carlos", role: "Seat 2", funded: true },
        { id: "sam", handle: "@sam", role: "Seat 3", funded: true },
        { id: "alice", handle: "@alice", role: "Your seat", funded: false }
      ],
      settled: false,
      flashMs: 200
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
      opsConfirmed: 2,
      opsRequired: 2,
      complianceConfirmed: 1,
      complianceRequired: 1,
      settled: false,
      auditFormat: "pdf"
    },
    pendingPermitAction: null
  };

  const AUDIT_PACKETS = {
    pdf: [
      "TANDABILL CONTROLLER AUDIT PACKET (PDF)",
      "----------------------------------------",
      "Milestone:     Vendor Settlement — Invoice #4812",
      "Pool Amount:   $250,000.00 USDC",
      "Network:       World Chain Mainnet (480)",
      "Sign-Offs:     Ops (2/2), Compliance (1/1)",
      "Policy Check:  Matches Invoice #4812 · Verified Vendor · Within Q4 Limit",
      "Recipient:     Northstar Supply Co. (claims settled pool)",
      "Glass Pipe:    $12.50 flat fee -> Community $TANDA Pool",
      "Timeout Rule:  Funders pull back 100% in 1 tap if stalled past 72h"
    ].join("\n"),
    csv: [
      "invoice,milestone_usd,asset,chain_id,ops_signoff,compliance_signoff,fee_usd,fee_destination,status",
      "INV-4812,250000.00,USDC,480,2/2,1/1,12.50,Community $TANDA Pool,READY_TO_SETTLE"
    ].join("\n"),
    json: JSON.stringify(
      {
        invoice: "INV-4812",
        vendor: "Northstar Supply Co.",
        amount: "$250,000.00 USDC",
        chain_id: 480,
        signoffs: { ops: "2/2", compliance: "1/1" },
        guardian_vision: "Matches Invoice #4812 · Verified Vendor · Within Q4 Limit",
        settlement_claimer: "Verified Vendor (claims settled pool)",
        glass_pipe_fee: "$12.50 -> Community $TANDA Pool",
        timeout_self_rescue: "100% pull-back in 1 tap after 72h"
      },
      null,
      2
    )
  };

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

  function detectTierFromIntent(raw) {
    const text = (raw || "").toLowerCase();
    if (/(250k|250,000|firm|vendor|invoice|4812|compliance|controller)/.test(text)) return "firm";
    if (/(family|daniel|backup|bank|1,500|1500|guardian|mom|dad)/.test(text)) return "family";
    if (/(tanda|circle|weekly|200|rosa|vouch|round)/.test(text)) return "tanda";
    if (/(pizza|dinner|64|16|maya|table|apps|split)/.test(text)) return "pizza";
    return null;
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
    auditTabs.forEach((tab) => {
      const active = tab.dataset.format === state.firm.auditFormat;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
    });
    auditPreview.textContent = AUDIT_PACKETS[state.firm.auditFormat];
  }

  function renderDignityState() {
    const shareByTier = {
      pizza: "$16.00\u00A0USDC",
      tanda: "$200.00\u00A0USDC",
      family: "$1,500.00\u00A0USDC",
      firm: "$250,000.00\u00A0USDC"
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
            : `<button id="pullRefundBtn" class="cta-primary is-dignity" type="button">Pull back 100% (<span class="money-nowrap">${share}</span>)</button>`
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
    if (state.pizza.settled) {
      livingCard.className = "living-card is-flash";
      livingCard.innerHTML = `
        <div class="card-top">
          <span class="eyebrow">SETTLED RECEIPT</span>
          <span class="status-pill is-settled">SETTLED · 200ms</span>
        </div>
        <div class="settled-surface">
          <h1 class="settled-headline">Dinner, split 4 ways.<br><span class="money-nowrap">$16.00 each</span> — settled in USDC.</h1>
          <p class="settled-sub">Nobody chased anybody. It just settled.</p>
          <p class="glass-pipe">
            <span class="glass-pipe-dot" aria-hidden="true"></span>
            <span><span class="money-nowrap">$0.12</span> protocol fee routed to the Community $TANDA Pool</span>
          </p>
        </div>
        <div class="info-panel">
          <div class="info-row">
            <span class="info-k">Pool claimed by</span>
            <span class="info-v">@maya (organizer)</span>
          </div>
          <div class="info-row">
            <span class="info-k">Seats confirmed</span>
            <span class="info-v">4 of 4</span>
          </div>
        </div>
        <div class="action-stack">
          <button id="resetPizzaBtn" class="cta-secondary" type="button">Back to active split</button>
        </div>
      `;
      document.getElementById("resetPizzaBtn").addEventListener("click", () => {
        state.pizza.settled = false;
        state.pizza.seats[3].funded = false;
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

    livingCard.innerHTML = `
      <div class="card-top">
        <span class="eyebrow eyebrow-pink">TIER 1 · SNAP &amp; SETTLE</span>
        <span class="status-pill">${fundedCount} of 4 confirmed</span>
      </div>
      <div class="hero-amount-block">
        <h1 class="card-title">Pizza Night — <span class="money-nowrap">$64.00</span></h1>
        <p class="card-subtitle"><span class="money-nowrap">$16.00\u00A0USDC</span> per seat · @maya claims the <span class="money-nowrap">$64.00</span> pool once all 4 confirm.</p>
      </div>
      <div class="receipt-snap">
        <div class="receipt-snap-row">
          <span class="crop-badge">Crop-Verify Total · <span class="money-nowrap">$64.00</span></span>
          <span class="info-k">4 seats</span>
        </div>
        <div class="receipt-snap-row">
          <span class="table-bucket-pill">For the Table: shared apps split 4 ways (<span class="money-nowrap">$16.00</span> total)</span>
        </div>
      </div>
      <div class="seat-grid" aria-label="Crowd-claim seats">
        ${seatButtons}
      </div>
      <p class="honor-line">Alice covered the table's shared apps — tap your seat above or lock your share below.</p>
      <div class="action-stack">
        <button id="lockPizzaBtn" class="cta-primary" type="button">
          ${fundedCount === 4 ? "Settle &amp; Release $64.00 Pool" : "Lock $16.00\u00A0USDC"}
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
        ruleText: "Locks exactly $16.00\u00A0USDC for this bill only; expires in 5 minutes.",
        amountText: "$16.00\u00A0USDC",
        claimerText: "@maya claims the $64.00 pool",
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
            : `<button id="confirmTandaBtn" class="cta-primary" type="button">Confirm Round 3 (<span class="money-nowrap">$200.00\u00A0USDC</span>)</button>`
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
    livingCard.className = state.firm.settled ? "living-card is-flash" : "living-card";
    livingCard.innerHTML = `
      <div class="card-top">
        <span class="eyebrow">TIER 4 · GLOBAL MILESTONE</span>
        <span class="status-pill ${state.firm.settled ? "is-settled" : ""}">
          ${state.firm.settled ? "SETTLED · 480 PROOF" : "READY TO RELEASE"}
        </span>
      </div>
      <div class="hero-amount-block">
        <h1 class="card-title">Vendor Milestone — <span class="money-nowrap">$250,000\u00A0USDC</span></h1>
        <p class="card-subtitle">Northstar Supply Co. claims the <span class="money-nowrap">$250,000</span> milestone pool upon role sign-off.</p>
      </div>
      <div class="badge-row">
        <span class="trust-tag is-green">Ops ${state.firm.opsConfirmed}/${state.firm.opsRequired}</span>
        <span class="trust-tag is-green">Compliance ${state.firm.complianceConfirmed}/${state.firm.complianceRequired}</span>
      </div>
      <div class="guardian-prompt">
        <span class="eyebrow">GUARDIAN VISION POLICY CHECK</span>
        <p>Matches Invoice #4812 · Verified Vendor · Within Q4 Limit</p>
      </div>
      <p class="glass-pipe">
        <span class="glass-pipe-dot" aria-hidden="true"></span>
        <span><span class="money-nowrap">$12.50</span> flat protocol fee routed straight to the Community $TANDA Pool</span>
      </p>
      <div class="action-stack">
        ${
          state.firm.settled
            ? `<button id="resetFirmBtn" class="cta-secondary" type="button">Reset milestone preview</button>`
            : `<button id="releaseFirmBtn" class="cta-primary" type="button">Release <span class="money-nowrap">$250,000\u00A0USDC</span></button>`
        }
        <button id="openAuditBtn" class="cta-secondary" type="button">1-Click Audit Packet (PDF · CSV · JSON)</button>
      </div>
      <p class="money-rule-note">Same calm escrow logic as a dinner split — if a milestone stalls past 72h, treasury pulls back 100% in 1 tap.</p>
    `;

    const releaseBtn = document.getElementById("releaseFirmBtn");
    if (releaseBtn) {
      releaseBtn.addEventListener("click", () => {
        openPermitSheet({
          ruleText: "Authorizes exact $250,000.00\u00A0USDC milestone release for Invoice #4812; expires in 5 minutes.",
          amountText: "$250,000.00\u00A0USDC",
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
    pill.addEventListener("click", () => setTier(pill.dataset.tier));
  });

  intentInput.addEventListener("input", () => {
    const matched = detectTierFromIntent(intentInput.value);
    if (matched && matched !== state.tier) {
      setTier(matched);
    }
  });

  intentParseBtn.addEventListener("click", () => {
    const matched = detectTierFromIntent(intentInput.value);
    if (matched) setTier(matched);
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
