(() => {
  const LANG_ORDER = ["en", "es", "pt", "id"];

  const CHAIN_480_TOKENS = {
    "0x2cfc85d8e48f8eab294be644d9e25c3030863003": { symbol: "WLD", decimals: 18, fiat: false },
    "0x79a02482a880bce3f13e09da970dc34db4cd24d1": { symbol: "USDC", decimals: 6, fiat: true }
  };

  const I18N = {
    en: {
      code: "EN",
      langAria: (next) => `Language: English. Switch to ${next}`,
      intentSectionAria: "Intent Bar",
      scenarioRowAria: "Deal scales",
      liveStripAria: "Live World Chain 480 status",
      auditTabsAria: "Audit export format",
      closePermitAria: "Close review",
      closeAuditAria: "Close audit packet",
      closeStrangerAria: "Close guest preview",
      closeGlassAria: "Close fee details",
      ogCanvasAria: "Shareable 1200 by 630 TandaBill Preview Receipt Card",
      defaultCustomTitle: "Shared Split",
      proofOriginK: "Receipt mode",
      proofOriginV: "Preview simulation · not settled on chain",
      timeoutToggle: "72h Timeout",
      intentPlaceholder: "Describe a split or invoice",
      intentLabel: "Describe a split or invoice",
      adaptBtn: "Adapt",
      adaptAria: "Adapt card to deal",
      tabPizza: "Live\u00A0Split",
      tabTanda: "Circle",
      tabFamily: "Family",
      tabFirm: "Milestone",
      liveBadgeWithBlock: (b) => `Live from World Chain · #${b}`,
      liveBadgeNoBlock: "Live from World Chain",
      previewBadge: "Preview · not live",
      previewBadgeShort: "Preview",
      seatLedgerHead: "Preview seats · demo roster",
      liveStripLive: "Live · World Chain 480",
      liveStripPartial: "World Chain 480 · Partial",
      liveStripPreview: "World Chain 480 · Preview",
      liveStripBlock: (b) => `Block #${b}`,
      liveStripBlockOffline: "Read model offline",
      liveStripLatestPrefix: "Latest settled ",
      liveStripLatestFallback: "Preview mode · not live",
      liveStripCounts: (idx, res) => `${idx} indexed · ${res} settled`,
      liveStripCountsFallback: "Fallback mode active",
      settledEyebrow: "SETTLED RECEIPT · PREVIEW",
      settledStatus: "Preview settled · 200ms",
      settledBadgeCanvas: "PREVIEW",
      glassPipeLine: (fee) => `${fee} goes to shared community payback`,
      detailsArrow: "Details →",
      downloadReceipt: "Download Receipt",
      copyProofLink: "Copy Proof Link",
      copiedCheck: "Copied ✓",
      viewProof: "View Settlement Proof",
      hideProof: "Hide Settlement Proof",
      openPublicProofs: "Open Public Proofs ↗",
      netLabel: "Network",
      blockLabel: "Indexed block",
      paidToLabel: "Paid to",
      confirmsLabel: "Confirmations",
      ruleLabel: "Approval rule",
      rescueLabel: "72h auto-exit",
      rescueValue: "Pull back 100% in 1 tap after 72h",
      holdLabel: "1-hour safety hold",
      holdValue: "Final-pull hold protects payer, never locks a refund",
      dignityEyebrow: "72-HOUR AUTO-EXIT",
      dignityPulled: "Pulled back",
      dignityReady: "Ready to pull",
      dignityTitleDone: "Full share returned.",
      dignityTitleWait: "72h auto-exit window open.",
      dignitySubDone: (s) => `Your ${s} landed back in your wallet with zero support tickets and zero deductions.`,
      dignitySubWait: (s) => `Your full share (${s}) is untouched and ready to pull back in 1 tap.`,
      dignityProtected: "Protected balance",
      dignitySourceK: "Figure source",
      dignityExit: "72h auto-exit",
      dignityExitVal: "100% pull-back in 1 tap",
      dignityHold: "1-hour safety hold",
      dignityHoldVal: "Protects payer on final pull, never locks a refund",
      dignityPullBtn: (s) => `Pull back 100% (${s})`,
      dignityReturnBtn: "Return to live view",
      pizzaEyebrowLive: "LIVE SPLIT · CHAIN 480",
      pizzaEyebrowPreview: "SANDBOX PREVIEW",
      pizzaEyebrowCustom: "SHARED BILL · PREVIEW",
      pizzaSettledCount: (r, i) => `${r} of ${i} settled`,
      pizzaPaidCount: (p, t) => `${p} of ${t} paid`,
      pizzaStatusPreview: "Preview mode",
      pizzaTitleLive: "Latest Chain Split",
      pizzaTitlePreview: "Pizza Night (Preview)",
      pizzaShareCustom: (n) => `Preview · 1/${n} share`,
      pizzaPaidTo: "Paid to ",
      pizzaVerifiedOrg: "Verified organizer",
      seatPaid: "Paid ✓",
      seatYou: "You · due",
      seatPending: "Pending",
      payVerb: (amt) => `Pay ${amt}`,
      pizzaDetailsLive: "Receipt & chain details",
      pizzaDetailsPreview: "Receipt & split details",
      pizzaSourceLabel: "Live read model",
      pizzaSourceLive: (amt, via) => `${amt} settled (via ${via})`,
      pizzaSourceFallback: "Preview only (live feed offline)",
      pizzaBillsLabel: "Chain bills",
      pizzaRosterLabel: "Organizer & seats",
      pizzaRosterVal: "Preview seats (@maya demo roster)",
      pizzaBreakdownLabel: "Receipt breakdown",
      pizzaBreakdownCustom: (tot, n) => `${tot} preview total split evenly ${n} ways.`,
      pizzaPaybackLabel: "Community payback",
      pizzaPaybackVal: "12¢ flat fee (never self-paid)",
      previewGuestBtn: "Preview guest link",
      backActiveSplit: "Back to active split",
      tandaEyebrow: "WEEKLY CIRCLE · PREVIEW",
      tandaRoundStatus: "Round 3 of 8",
      tandaTitle: "8-Person Weekly Circle",
      tandaRecipient: "Paid to ",
      tandaVerifiedMember: "Verified member",
      tandaGlanceTrust: "8 verified members · No deposit needed",
      tandaTrust1: "World ID verified · 14 mo tenure",
      tandaTrust2: "Social Vouch active: @elena vouched for @mateo",
      tandaMemberCheckK: "Member check",
      tandaVouchK: "Social Vouch",
      tandaPayoutK: "Round 3 payout",
      tandaPayoutV: "$1,600.00 to @rosa (preview)",
      tandaCollatK: "Deposit required",
      tandaCollatV: "$0 (preview · Social Vouch)",
      tandaPayBtn: "Pay $200.00",
      tandaDetailsBtn: "Circle rules & details",
      tandaNote: "Quiet community accountability with no social pressure or public rankings. 72h auto-exit returns 100% in 1 tap; the 1-hour final-pull safety hold protects the payer and never locks a refund.",
      tandaResetBtn: "Reset round preview",
      familyEyebrow: "FAMILY · PREVIEW",
      familyStatus: (c, r) => `${c} of ${r} backups signed`,
      familyTitle: "Trusted Backups",
      familyDest: "Paid to ",
      familyWalletName: "Daniel's bank wallet",
      familyVerifiedWallet: "Verified wallet",
      familyCheckBody: "Mom already signed. Tap Confirm only if you spoke to Daniel directly.",
      familyBackupsK: "Trusted Backups",
      familyBackupsV: "Daniel, Mom (signed), You",
      familyTimerK: "30-day Check-In Timer",
      familyTimerV: "Next quiet check-in: 24 days",
      familyConfirmBtn: "Confirm — I spoke to Daniel",
      familyDetailsBtn: "Backup rules & details",
      familyNote: "72h auto-exit pulls funds back 100% in 1 tap if stalled. The 1-hour safety hold on final pull protects the payer and never locks a refund.",
      familyResetBtn: "Reset family request",
      firmEyebrow: "MILESTONE · PREVIEW",
      firmStatus: "Q4 Budget",
      firmReadiness: (s, r) => `${s} of ${r} approvers signed — Ready to release`,
      firmSub: "Studio Build · Milestone 2",
      firmRecipient: "Recipient",
      firmVerifiedVendor: "Verified vendor",
      firmInvoiceCode: (num) => `Invoice #${num}`,
      firmInvoiceMatched: "Matched & within Q4 limit",
      firmViewInvoice: "View invoice ↗",
      firmGlassLine: "$5 flat fee funds community payback",
      firmReleaseBtn: (amt) => `Release ${amt}`,
      firmAuditBtn: "Audit Packet (PDF · CSV · JSON)",
      firmDetailsBtn: "Signers & treasury details",
      firmAmountSourceK: "Amount source",
      firmAmountSourceV: (amt) => `Preview (${amt} demo milestone)`,
      firmTelemetryK: "Chain telemetry",
      firmTelemetryOffline: "Preview · read model offline",
      firmReleaseRuleK: "Release status",
      firmReleaseRuleV: "Payment released after signatures from the 2 approvers",
      firmApprover1: "Approver 1",
      firmApprover1Val: "Elena R. (Ops) · Signed",
      firmApprover2: "Approver 2",
      firmApprover2Val: "Marcus T. (Finance) · Signed",
      firmSafeguardK: "72h auto-exit",
      firmSafeguardV: "Treasury pulls back 100% in 1 tap after 72h",
      firmHoldK: "1-hour safety hold",
      firmHoldV: "Protects payer on final pull, never locks a refund",
      firmResetBtn: "Reset milestone preview",
      permitEyebrow: "EXACT-AMOUNT REVIEW",
      permitTitle: "Review before paying",
      permitOriginLabel: "Data source",
      permitAmountLabel: "Exact amount",
      permitWindowLabel: "Approval window",
      permitWindowVal: "Expires in 5\u00A0minutes",
      permitPaidToLabel: "Paid to",
      permitExitLabel: "72h auto-exit",
      permitExitVal: "100% pull-back in 1\u00A0tap",
      permitHoldLabel: "1-hour safety hold",
      permitHoldVal: "Protects payer, never locks a refund",
      permitCancel: "Cancel",
      permitRulePizza: (amt, title, live) => live
        ? `Simulates paying ${amt} (live World Chain figure) toward ${title}; approval expires in 5 minutes.`
        : `Preview simulation: pays ${amt} toward ${title}; approval expires in 5 minutes.`,
      permitRuleTanda: "Preview simulation: pays $200.00 for Round 3; approval expires in 5 minutes.",
      permitRuleFirm: (amt, contractor, inv) => `Preview simulation: releases ${amt} to ${contractor} for ${inv}; approval expires in 5 minutes.`,
      auditEyebrow: "VERIFIED INVOICE & AUDIT PACKET · PREVIEW",
      auditTitle: (inv) => `${inv} · Verified Proof`,
      auditLead: "Verified vendor identity, signed approvers, and exportable records for finance teams (preview data).",
      auditTabPdf: "PDF Summary",
      auditTabCsv: "CSV Ledger",
      auditTabJson: "JSON Proof",
      strangerEyebrow: "GUEST LINK · ZERO LOGIN",
      strangerTitle: "No account needed to verify",
      strangerLead: "Anyone tapping your shared link sees these facts in 3 seconds:",
      strangerOriginLabel: "Data source",
      strangerWhoLabel: "Who gets paid",
      strangerShareLabel: "Your exact share",
      strangerCustodyLabel: "Custody held by us",
      strangerCustodyVal: "$0 (isolated bill protection)",
      strangerCancel: "Back to split",
      glassEyebrow: "FEE TRANSPARENCY",
      glassTitle: "Community Payback Pool",
      glassFeeLabel: "This payment's flat fee",
      glassEverydayLabel: "Everyday splits",
      glassEverydayVal: "12¢ flat to community payback",
      glassMilestoneLabel: "Contractor milestones",
      glassMilestoneVal: "$5 flat to community payback",
      glassRefundLabel: "Your refund protection",
      glassRefundVal: "100% untouched on 72h auto-exit",
      glassRuleNote: "Flat service fees fund shared community payback across active members — never paid back to yourself and never deducted from your share or refund.",
      glassCtxPizza: "Everyday splits add a flat 12¢ service fee to the shared community payback pool (never deducted from your share or refund, and never paid back to yourself).",
      glassCtxTanda: "Weekly circles add a flat 12¢ service fee to the shared community payback pool (never deducted from your share or refund, and never paid back to yourself).",
      glassCtxFamily: "Family Trusted Backups add a flat 12¢ service fee to the shared community payback pool (never deducted from your savings or paid back to yourself).",
      glassCtxFirm: "Contractor milestones add one flat $5 service fee to the shared community payback pool (never deducted from this payout and never paid back to yourself).",
      fee12Label: "12¢ flat fee",
      fee5Label: "$5 flat fee",
      approvalExact5m: "Exact-amount approval · 5m window",
      approvalVouch: "Exact-amount approval · Social Vouch active",
      approvalFamily: "Family confirmation + 30-day Check-In Timer",
      approvalFirm: (inv) => `Verified ${inv} · Within Q4 limit`,
      ogPizzaLive1: "Latest Chain Split · World Chain 480",
      ogPizzaLive2: (amt) => `${amt} · preview simulation`,
      ogPizzaLiveSub: (b, r, i) => `Live block #${b} · ${r} of ${i} settled on chain.`,
      ogPizzaPrev1: (title, n) => `${title}, split ${n} ways.`,
      ogPizzaPrev2: (amt) => `${amt}\u00A0each · preview receipt`,
      ogPizzaPrevSub: "Sandbox preview receipt. Not settled on chain.",
      ogTanda1: "Weekly Circle Round 3 (Preview)",
      ogTanda2: "$200.00\u00A0each · preview receipt",
      ogTandaSub: "8 verified members. Sandbox preview receipt.",
      ogFamily1: "Family Safety Release (Preview)",
      ogFamily2: "$1,500.00 · verified by 2 backups",
      ogFamilySub: "Guardian confirmation completed. Sandbox preview.",
      ogFirm1: (inv) => `${inv} Milestone (Preview)`,
      ogFirm2: (amt) => `${amt} · ready for release`,
      ogFirmSub: (s, r) => `${s} of ${r} approvers signed · Sandbox preview.`,
      doneBtn: "Done"
    },
    es: {
      code: "ES",
      langAria: (next) => `Idioma: Español. Cambiar a ${next}`,
      intentSectionAria: "Barra de intención",
      scenarioRowAria: "Escalas de acuerdo",
      liveStripAria: "Estado en vivo de World Chain 480",
      auditTabsAria: "Formato de exportación de auditoría",
      closePermitAria: "Cerrar revisión",
      closeAuditAria: "Cerrar paquete de auditoría",
      closeStrangerAria: "Cerrar vista de invitado",
      closeGlassAria: "Cerrar detalles de tarifa",
      ogCanvasAria: "Tarjeta de recibo previo TandaBill de 1200 por 630",
      defaultCustomTitle: "Cuenta compartida",
      proofOriginK: "Modo de recibo",
      proofOriginV: "Simulación previa · no liquidado en cadena",
      timeoutToggle: "Límite 72h",
      intentPlaceholder: "Describe un gasto o factura",
      intentLabel: "Describe un gasto o factura",
      adaptBtn: "Adaptar",
      adaptAria: "Adaptar tarjeta al acuerdo",
      tabPizza: "En\u00A0vivo",
      tabTanda: "Círculo",
      tabFamily: "Familia",
      tabFirm: "Hito",
      liveBadgeWithBlock: (b) => `En vivo · World Chain #${b}`,
      liveBadgeNoBlock: "En vivo · World Chain",
      previewBadge: "Vista previa · demo",
      previewBadgeShort: "Vista previa",
      seatLedgerHead: "Asientos de vista previa · demo",
      liveStripLive: "En vivo · World Chain 480",
      liveStripPartial: "World Chain 480 · Parcial",
      liveStripPreview: "World Chain 480 · Vista previa",
      liveStripBlock: (b) => `Bloque #${b}`,
      liveStripBlockOffline: "Lectura sin conexión",
      liveStripLatestPrefix: "Último pago ",
      liveStripLatestFallback: "Vista previa · no en vivo",
      liveStripCounts: (idx, res) => `${idx} indexadas · ${res} pagadas`,
      liveStripCountsFallback: "Modo respaldo activo",
      settledEyebrow: "RECIBO LIQUIDADO · VISTA PREVIA",
      settledStatus: "Vista previa · 200ms",
      settledBadgeCanvas: "PREVIA",
      glassPipeLine: (fee) => `${fee} aporta al fondo comunitario compartido`,
      detailsArrow: "Detalles →",
      downloadReceipt: "Descargar recibo",
      copyProofLink: "Copiar enlace",
      copiedCheck: "Copiado ✓",
      viewProof: "Ver prueba de liquidación",
      hideProof: "Ocultar prueba de liquidación",
      openPublicProofs: "Abrir pruebas públicas ↗",
      netLabel: "Red",
      blockLabel: "Bloque indexado",
      paidToLabel: "Pagado a",
      confirmsLabel: "Confirmaciones",
      ruleLabel: "Regla de aprobación",
      rescueLabel: "Salida automática 72h",
      rescueValue: "Retiro del 100% en 1 toque tras 72h",
      holdLabel: "Espera de seguridad 1h",
      holdValue: "Protege al pagador en el retiro final, nunca bloquea reembolsos",
      dignityEyebrow: "SALIDA AUTOMÁTICA 72H",
      dignityPulled: "Devuelto",
      dignityReady: "Listo para retirar",
      dignityTitleDone: "Tu parte completa volvió.",
      dignityTitleWait: "Ventana de salida 72h abierta.",
      dignitySubDone: (s) => `Tus ${s} regresaron a tu billetera sin soporte ni descuentos.`,
      dignitySubWait: (s) => `Tu parte (${s}) está intacta y lista para retirarse en 1 toque.`,
      dignityProtected: "Saldo protegido",
      dignitySourceK: "Origen del monto",
      dignityExit: "Salida automática 72h",
      dignityExitVal: "Retiro del 100% en 1 toque",
      dignityHold: "Espera de seguridad 1h",
      dignityHoldVal: "Protege al pagador, nunca bloquea un reembolso",
      dignityPullBtn: (s) => `Retirar 100% (${s})`,
      dignityReturnBtn: "Volver a la vista activa",
      pizzaEyebrowLive: "EN VIVO · CADENA 480",
      pizzaEyebrowPreview: "VISTA PREVIA SANDBOX",
      pizzaEyebrowCustom: "CUENTA · VISTA PREVIA",
      pizzaSettledCount: (r, i) => `${r} de ${i} pagadas`,
      pizzaPaidCount: (p, t) => `${p} de ${t} pagaron`,
      pizzaStatusPreview: "Modo vista previa",
      pizzaTitleLive: "Última cuenta en cadena",
      pizzaTitlePreview: "Noche de Pizza (Vista previa)",
      pizzaShareCustom: (n) => `Vista previa · 1/${n}`,
      pizzaPaidTo: "Pagado a ",
      pizzaVerifiedOrg: "Organizadora verificada",
      seatPaid: "Pagado ✓",
      seatYou: "Tú · falta",
      seatPending: "Pendiente",
      payVerb: (amt) => `Pagar ${amt}`,
      pizzaDetailsLive: "Detalles y datos de cadena",
      pizzaDetailsPreview: "Detalles del recibo",
      pizzaSourceLabel: "Lectura en vivo",
      pizzaSourceLive: (amt, via) => `${amt} liquidado (vía ${via})`,
      pizzaSourceFallback: "Solo vista previa (sin conexión)",
      pizzaBillsLabel: "Cuentas en cadena",
      pizzaRosterLabel: "Organizador y asientos",
      pizzaRosterVal: "Asientos de vista previa (@maya demo)",
      pizzaBreakdownLabel: "Desglose",
      pizzaBreakdownCustom: (tot, n) => `Total previo de ${tot} dividido en ${n} partes.`,
      pizzaPaybackLabel: "Retorno comunitario",
      pizzaPaybackVal: "Tarifa fija de 12¢ (nunca autopagada)",
      previewGuestBtn: "Vista previa para invitados",
      backActiveSplit: "Volver al gasto activo",
      tandaEyebrow: "CÍRCULO · VISTA PREVIA",
      tandaRoundStatus: "Ronda 3 de 8",
      tandaTitle: "Círculo Semanal de 8",
      tandaRecipient: "Pagado a ",
      tandaVerifiedMember: "Miembro verificado",
      tandaGlanceTrust: "8 miembros verificados · Sin depósito",
      tandaTrust1: "World ID verificado · 14 meses activo",
      tandaTrust2: "Aval social activo: @elena avaló a @mateo",
      tandaMemberCheckK: "Verificación",
      tandaVouchK: "Aval social",
      tandaPayoutK: "Pago Ronda 3",
      tandaPayoutV: "$1,600.00 para @rosa (previa)",
      tandaCollatK: "Depósito requerido",
      tandaCollatV: "$0 (previa · Aval social)",
      tandaPayBtn: "Pagar $200.00",
      tandaDetailsBtn: "Reglas y detalles del círculo",
      tandaNote: "Confianza comunitaria tranquila sin presión social. Salida automática de 72h devuelve el 100%; espera de seguridad de 1h protege al pagador y nunca bloquea reembolsos.",
      tandaResetBtn: "Reiniciar ronda",
      familyEyebrow: "FAMILIA · PREVIA",
      familyStatus: (c, r) => `${c} de ${r} respaldos firmaron`,
      familyTitle: "Respaldos de Confianza",
      familyDest: "Pagado a ",
      familyWalletName: "Billetera bancaria de Daniel",
      familyVerifiedWallet: "Billetera verificada",
      familyCheckBody: "Mamá ya firmó. Confirma solo si hablaste directamente con Daniel.",
      familyBackupsK: "Respaldos",
      familyBackupsV: "Daniel, Mamá (firmó), Tú",
      familyTimerK: "Aviso de 30 días",
      familyTimerV: "Próximo aviso tranquilo: 24 días",
      familyConfirmBtn: "Confirmar — hablé con Daniel",
      familyDetailsBtn: "Reglas y detalles de respaldo",
      familyNote: "Salida automática a las 72h devuelve el 100% en 1 toque. La espera de seguridad de 1h protege al pagador y nunca bloquea un reembolso.",
      familyResetBtn: "Reiniciar solicitud familiar",
      firmEyebrow: "HITO · VISTA PREVIA",
      firmStatus: "Presupuesto Q4",
      firmReadiness: () => "Pago listo tras la firma de los 2 aprobadores",
      firmSub: "Construcción Estudio · Hito 2",
      firmRecipient: "Destinatario",
      firmVerifiedVendor: "Proveedor verificado",
      firmInvoiceCode: (num) => `Factura #${num}`,
      firmInvoiceMatched: "Verificada dentro del límite Q4",
      firmViewInvoice: "Ver factura ↗",
      firmGlassLine: "Tarifa fija de $5 aporta al fondo comunitario",
      firmReleaseBtn: (amt) => `Liberar ${amt}`,
      firmAuditBtn: "Paquete de auditoría (PDF · CSV · JSON)",
      firmDetailsBtn: "Firmantes y detalles de tesorería",
      firmAmountSourceK: "Origen del monto",
      firmAmountSourceV: (amt) => `Vista previa (${amt} hito demo)`,
      firmTelemetryK: "Telemetría en cadena",
      firmTelemetryOffline: "Vista previa · lectura sin conexión",
      firmReleaseRuleK: "Estado de liberación",
      firmReleaseRuleV: "Pago liberado tras la firma de los 2 aprobadores",
      firmApprover1: "Aprobador 1",
      firmApprover1Val: "Elena R. (Ops) · Firmó",
      firmApprover2: "Aprobador 2",
      firmApprover2Val: "Marcus T. (Finanzas) · Firmó",
      firmSafeguardK: "Salida automática 72h",
      firmSafeguardV: "Tesorería recupera 100% en 1 toque tras 72h",
      firmHoldK: "Espera de seguridad 1h",
      firmHoldV: "Protege al pagador, nunca bloquea reembolsos",
      firmResetBtn: "Reiniciar hito",
      permitEyebrow: "REVISIÓN DE MONTO EXACTO",
      permitTitle: "Revisar antes de pagar",
      permitOriginLabel: "Origen de datos",
      permitAmountLabel: "Monto exacto",
      permitWindowLabel: "Ventana de aprobación",
      permitWindowVal: "Expira en 5\u00A0minutos",
      permitPaidToLabel: "Pagado a",
      permitExitLabel: "Salida automática 72h",
      permitExitVal: "Retiro del 100% en 1\u00A0toque",
      permitHoldLabel: "Espera de seguridad 1h",
      permitHoldVal: "Protege al pagador, nunca bloquea reembolsos",
      permitCancel: "Cancelar",
      permitRulePizza: (amt, title, live) => live
        ? `Simula pagar ${amt} (dato en vivo de World Chain) para ${title}; la aprobación expira en 5 minutos.`
        : `Simulación previa: paga ${amt} para ${title}; la aprobación expira en 5 minutos.`,
      permitRuleTanda: "Simulación previa: paga $200.00 para la Ronda 3; la aprobación expira en 5 minutos.",
      permitRuleFirm: (amt, contractor, inv) => `Simulación previa: libera ${amt} a ${contractor} por ${inv}; la aprobación expira en 5 minutos.`,
      auditEyebrow: "FACTURA VERIFICADA Y AUDITORÍA · PREVIA",
      auditTitle: (inv) => `${inv} · Prueba verificada`,
      auditLead: "Identidad de proveedor verificada, aprobadores firmados y registros exportables para finanzas (datos de vista previa).",
      auditTabPdf: "Resumen PDF",
      auditTabCsv: "Libro CSV",
      auditTabJson: "Prueba JSON",
      strangerEyebrow: "ENLACE DE INVITADO · SIN CUENTA",
      strangerTitle: "No necesitas cuenta para verificar",
      strangerLead: "Quien abra tu enlace compartido ve estos datos en 3 segundos:",
      strangerOriginLabel: "Origen de datos",
      strangerWhoLabel: "Quién recibe el pago",
      strangerShareLabel: "Tu parte exacta",
      strangerCustodyLabel: "Custodia retenida",
      strangerCustodyVal: "$0 (protección aislada)",
      strangerCancel: "Volver a la cuenta",
      glassEyebrow: "TRANSPARENCIA DE TARIFAS",
      glassTitle: "Fondo Comunitario de Retorno",
      glassFeeLabel: "Tarifa fija de este pago",
      glassEverydayLabel: "Divisiones diarias",
      glassEverydayVal: "12¢ fijos al fondo comunitario",
      glassMilestoneLabel: "Hitos de contratistas",
      glassMilestoneVal: "$5 fijos al fondo comunitario",
      glassRefundLabel: "Protección de reembolso",
      glassRefundVal: "100% intacto con salida automática 72h",
      glassRuleNote: "Las tarifas fijas financian el retorno comunitario compartido — nunca se autopagan ni se descuentan de tu parte o reembolso.",
      glassCtxPizza: "Las divisiones diarias suman una tarifa fija de 12¢ al fondo comunitario (nunca descontada de tu parte ni autopagada).",
      glassCtxTanda: "Los círculos semanales suman una tarifa fija de 12¢ al fondo comunitario (nunca descontada de tu parte ni autopagada).",
      glassCtxFamily: "Los respaldos familiares suman una tarifa fija de 12¢ al fondo comunitario (nunca descontada de tus ahorros).",
      glassCtxFirm: "Los hitos de contratistas suman una tarifa fija de $5 al fondo comunitario (nunca descontada del pago).",
      fee12Label: "Tarifa fija 12¢",
      fee5Label: "Tarifa fija $5",
      approvalExact5m: "Aprobación monto exacto · ventana 5m",
      approvalVouch: "Aprobación monto exacto · Aval social",
      approvalFamily: "Confirmación familiar + aviso de 30 días",
      approvalFirm: (inv) => `${inv} verificada · Dentro del límite Q4`,
      ogPizzaLive1: "Última cuenta · World Chain 480",
      ogPizzaLive2: (amt) => `${amt} · simulación previa`,
      ogPizzaLiveSub: (b, r, i) => `Bloque en vivo #${b} · ${r} de ${i} pagadas en cadena.`,
      ogPizzaPrev1: (title, n) => `${title}, dividida en ${n}.`,
      ogPizzaPrev2: (amt) => `${amt}\u00A0c/u · recibo previo`,
      ogPizzaPrevSub: "Recibo de vista previa. No liquidado en cadena.",
      ogTanda1: "Círculo Semanal Ronda 3 (Previa)",
      ogTanda2: "$200.00\u00A0c/u · recibo previo",
      ogTandaSub: "8 miembros verificados. Recibo de vista previa.",
      ogFamily1: "Liberación Familiar (Previa)",
      ogFamily2: "$1,500.00 · 2 respaldos confirmaron",
      ogFamilySub: "Confirmación completada. Vista previa sandbox.",
      ogFirm1: (inv) => `Hito ${inv} (Previa)`,
      ogFirm2: (amt) => `${amt} · listo para liberar`,
      ogFirmSub: (s, r) => `${s} de ${r} aprobadores firmaron · Vista previa.`,
      doneBtn: "Listo"
    },
    pt: {
      code: "PT",
      langAria: (next) => `Idioma: Português. Mudar para ${next}`,
      intentSectionAria: "Barra de intenção",
      scenarioRowAria: "Escalas de acordo",
      liveStripAria: "Status ao vivo da World Chain 480",
      auditTabsAria: "Formato de exportação da auditoria",
      closePermitAria: "Fechar revisão",
      closeAuditAria: "Fechar pacote de auditoria",
      closeStrangerAria: "Fechar prévia de convidado",
      closeGlassAria: "Fechar detalhes de taxa",
      ogCanvasAria: "Cartão de recibo prévio TandaBill de 1200 por 630",
      defaultCustomTitle: "Conta dividida",
      proofOriginK: "Modo do recibo",
      proofOriginV: "Simulação prévia · não liquidado na rede",
      timeoutToggle: "Prazo 72h",
      intentPlaceholder: "Descreva uma conta ou fatura",
      intentLabel: "Descreva uma conta ou fatura",
      adaptBtn: "Adaptar",
      adaptAria: "Adaptar cartão ao acordo",
      tabPizza: "Ao\u00A0vivo",
      tabTanda: "Roda",
      tabFamily: "Família",
      tabFirm: "Marco",
      liveBadgeWithBlock: (b) => `Ao vivo · World Chain #${b}`,
      liveBadgeNoBlock: "Ao vivo · World Chain",
      previewBadge: "Prévia · demonstração",
      previewBadgeShort: "Prévia",
      seatLedgerHead: "Assentos de prévia · demonstração",
      liveStripLive: "Ao vivo · World Chain 480",
      liveStripPartial: "World Chain 480 · Parcial",
      liveStripPreview: "World Chain 480 · Prévia",
      liveStripBlock: (b) => `Bloco #${b}`,
      liveStripBlockOffline: "Leitura indisponível",
      liveStripLatestPrefix: "Último pago ",
      liveStripLatestFallback: "Modo prévia · fora da rede",
      liveStripCounts: (idx, res) => `${idx} indexadas · ${res} pagas`,
      liveStripCountsFallback: "Modo reserva ativo",
      settledEyebrow: "RECIBO LIQUIDADO · PRÉVIA",
      settledStatus: "Prévia liquidada · 200ms",
      settledBadgeCanvas: "PRÉVIA",
      glassPipeLine: (fee) => `${fee} vai para o fundo comunitário compartilhado`,
      detailsArrow: "Detalhes →",
      downloadReceipt: "Baixar recibo",
      copyProofLink: "Copiar link",
      copiedCheck: "Copiado ✓",
      viewProof: "Ver prova de liquidação",
      hideProof: "Ocultar prova de liquidação",
      openPublicProofs: "Abrir provas públicas ↗",
      netLabel: "Rede",
      blockLabel: "Bloco indexado",
      paidToLabel: "Pago para",
      confirmsLabel: "Confirmações",
      ruleLabel: "Regra de aprovação",
      rescueLabel: "Saída automática 72h",
      rescueValue: "Resgate de 100% em 1 toque após 72h",
      holdLabel: "Trava de segurança 1h",
      holdValue: "Protege o pagador no saque final, nunca bloqueia reembolsos",
      dignityEyebrow: "SAÍDA AUTOMÁTICA 72H",
      dignityPulled: "Devolvido",
      dignityReady: "Pronto para retirar",
      dignityTitleDone: "Valor integral devolvido.",
      dignityTitleWait: "Janela de saída 72h aberta.",
      dignitySubDone: (s) => `Seus ${s} voltaram à carteira sem chamados ou descontos.`,
      dignitySubWait: (s) => `Sua parte (${s}) está intacta e pronta para voltar em 1 toque.`,
      dignityProtected: "Saldo protegido",
      dignitySourceK: "Origem do valor",
      dignityExit: "Saída automática 72h",
      dignityExitVal: "Resgate de 100% em 1 toque",
      dignityHold: "Trava de segurança 1h",
      dignityHoldVal: "Protege o pagador, nunca bloqueia um reembolso",
      dignityPullBtn: (s) => `Retirar 100% (${s})`,
      dignityReturnBtn: "Voltar à visualização",
      pizzaEyebrowLive: "AO VIVO · CADEIA 480",
      pizzaEyebrowPreview: "PRÉVIA SANDBOX",
      pizzaEyebrowCustom: "CONTA · PRÉVIA",
      pizzaSettledCount: (r, i) => `${r} de ${i} pagas`,
      pizzaPaidCount: (p, t) => `${p} de ${t} pagaram`,
      pizzaStatusPreview: "Modo prévia",
      pizzaTitleLive: "Última conta na rede",
      pizzaTitlePreview: "Noite da Pizza (Prévia)",
      pizzaShareCustom: (n) => `Prévia · 1/${n}`,
      pizzaPaidTo: "Pago para ",
      pizzaVerifiedOrg: "Organizadora verificada",
      seatPaid: "Pago ✓",
      seatYou: "Você · falta",
      seatPending: "Pendente",
      payVerb: (amt) => `Pagar ${amt}`,
      pizzaDetailsLive: "Detalhes e dados da rede",
      pizzaDetailsPreview: "Detalhes do recibo",
      pizzaSourceLabel: "Leitura ao vivo",
      pizzaSourceLive: (amt, via) => `${amt} liquidado (via ${via})`,
      pizzaSourceFallback: "Apenas prévia (leitura offline)",
      pizzaBillsLabel: "Contas na rede",
      pizzaRosterLabel: "Organizador e assentos",
      pizzaRosterVal: "Assentos de prévia (@maya demo)",
      pizzaBreakdownLabel: "Resumo",
      pizzaBreakdownCustom: (tot, n) => `Total prévio de ${tot} dividido em ${n} partes.`,
      pizzaPaybackLabel: "Retorno comunitário",
      pizzaPaybackVal: "Taxa fixa de 12¢ (nunca autopaga)",
      previewGuestBtn: "Visualizar link de convidado",
      backActiveSplit: "Voltar à divisão ativa",
      tandaEyebrow: "RODA · PRÉVIA",
      tandaRoundStatus: "Rodada 3 de 8",
      tandaTitle: "Roda Semanal de 8 Pessoas",
      tandaRecipient: "Pago para ",
      tandaVerifiedMember: "Membro verificado",
      tandaGlanceTrust: "8 membros verificados · Sem caução",
      tandaTrust1: "World ID verificado · 14 meses",
      tandaTrust2: "Aval social ativo: @elena avalizou @mateo",
      tandaMemberCheckK: "Verificação",
      tandaVouchK: "Aval social",
      tandaPayoutK: "Repasse Rodada 3",
      tandaPayoutV: "$1,600.00 para @rosa (prévia)",
      tandaCollatK: "Caução exigida",
      tandaCollatV: "$0 (prévia · Aval social)",
      tandaPayBtn: "Pagar $200.00",
      tandaDetailsBtn: "Regras e detalhes da roda",
      tandaNote: "Confiança comunitária calma sem pressão. Saída automática de 72h devolve 100%; trava de 1h no saque final protege o pagador e nunca bloqueia reembolsos.",
      tandaResetBtn: "Reiniciar rodada",
      familyEyebrow: "FAMÍLIA · PRÉVIA",
      familyStatus: (c, r) => `${c} de ${r} contatos assinaram`,
      familyTitle: "Contatos de Confiança",
      familyDest: "Pago para ",
      familyWalletName: "Carteira bancária de Daniel",
      familyVerifiedWallet: "Carteira verificada",
      familyCheckBody: "Mãe já assinou. Confirme apenas se falou diretamente com Daniel.",
      familyBackupsK: "Contatos de confiança",
      familyBackupsV: "Daniel, Mãe (assinou), Você",
      familyTimerK: "Check-in de 30 dias",
      familyTimerV: "Próximo aviso calmo: 24 dias",
      familyConfirmBtn: "Confirmar — falei com Daniel",
      familyDetailsBtn: "Regras e detalhes de apoio",
      familyNote: "Saída automática em 72h devolve 100% em 1 toque. A trava de segurança de 1h protege o pagador e nunca bloqueia reembolsos.",
      familyResetBtn: "Reiniciar pedido familiar",
      firmEyebrow: "MARCO · PRÉVIA",
      firmStatus: "Orçamento Q4",
      firmReadiness: () => "Pagamento liberado após assinatura dos 2 aprovadores",
      firmSub: "Obra do Estúdio · Marco 2",
      firmRecipient: "Beneficiário",
      firmVerifiedVendor: "Fornecedor verificado",
      firmInvoiceCode: (num) => `Fatura #${num}`,
      firmInvoiceMatched: "Conferida e dentro do limite Q4",
      firmViewInvoice: "Ver fatura ↗",
      firmGlassLine: "Taxa fixa de $5 vai para o retorno comunitário",
      firmReleaseBtn: (amt) => `Liberar ${amt}`,
      firmAuditBtn: "Pacote de auditoria (PDF · CSV · JSON)",
      firmDetailsBtn: "Aprovadores e detalhes da tesouraria",
      firmAmountSourceK: "Origem do valor",
      firmAmountSourceV: (amt) => `Prévia (${amt} marco demo)`,
      firmTelemetryK: "Telemetria na rede",
      firmTelemetryOffline: "Prévia · leitura indisponível",
      firmReleaseRuleK: "Condição de liberação",
      firmReleaseRuleV: "Pagamento liberado após assinatura dos 2 aprovadores",
      firmApprover1: "Aprovador 1",
      firmApprover1Val: "Elena R. (Ops) · Assinou",
      firmApprover2: "Aprovador 2",
      firmApprover2Val: "Marcus T. (Finanças) · Assinou",
      firmSafeguardK: "Saída automática 72h",
      firmSafeguardV: "Tesouraria recolhe 100% em 1 toque após 72h",
      firmHoldK: "Trava de segurança 1h",
      firmHoldV: "Protege o pagador, nunca bloqueia reembolsos",
      firmResetBtn: "Reiniciar marco",
      permitEyebrow: "REVISÃO DE VALOR EXATO",
      permitTitle: "Revisar antes de pagar",
      permitOriginLabel: "Origem dos dados",
      permitAmountLabel: "Valor exato",
      permitWindowLabel: "Janela de aprovação",
      permitWindowVal: "Expira em 5\u00A0minutos",
      permitPaidToLabel: "Pago para",
      permitExitLabel: "Saída automática 72h",
      permitExitVal: "Resgate de 100% em 1\u00A0toque",
      permitHoldLabel: "Trava de segurança 1h",
      permitHoldVal: "Protege o pagador, nunca bloqueia reembolsos",
      permitCancel: "Cancelar",
      permitRulePizza: (amt, title, live) => live
        ? `Simula pagar ${amt} (valor ao vivo da World Chain) para ${title}; aprovação expira em 5 minutos.`
        : `Simulação prévia: paga ${amt} para ${title}; aprovação expira em 5 minutos.`,
      permitRuleTanda: "Simulação prévia: paga $200.00 na Rodada 3; aprovação expira em 5 minutos.",
      permitRuleFirm: (amt, contractor, inv) => `Simulação prévia: libera ${amt} para ${contractor} referente à ${inv}; aprovação expira em 5 minutos.`,
      auditEyebrow: "FATURA VERIFICADA E AUDITORIA · PRÉVIA",
      auditTitle: (inv) => `${inv} · Prova verificada`,
      auditLead: "Identidade do fornecedor verificada, aprovadores assinados e registros exportáveis para finanças (dados de prévia).",
      auditTabPdf: "Resumo PDF",
      auditTabCsv: "Planilha CSV",
      auditTabJson: "Prova JSON",
      strangerEyebrow: "LINK DE CONVIDADO · SEM LOGIN",
      strangerTitle: "Sem conta necessária para verificar",
      strangerLead: "Quem abrir seu link compartilhado vê estes fatos em 3 segundos:",
      strangerOriginLabel: "Origem dos dados",
      strangerWhoLabel: "Quem recebe",
      strangerShareLabel: "Sua parte exata",
      strangerCustodyLabel: "Custódia retida",
      strangerCustodyVal: "$0 (proteção isolada)",
      strangerCancel: "Voltar à divisão",
      glassEyebrow: "TRANSPARÊNCIA DE TAXAS",
      glassTitle: "Fundo Comunitário de Retorno",
      glassFeeLabel: "Taxa fixa deste pagamento",
      glassEverydayLabel: "Divisões diárias",
      glassEverydayVal: "12¢ fixos para retorno comunitário",
      glassMilestoneLabel: "Marcos de fornecedores",
      glassMilestoneVal: "$5 fixos para retorno comunitário",
      glassRefundLabel: "Proteção de reembolso",
      glassRefundVal: "100% intacto na saída automática 72h",
      glassRuleNote: "Taxas fixas financiam o retorno comunitário compartilhado — nunca pagas a você mesmo e nunca descontadas da sua parte ou reembolso.",
      glassCtxPizza: "Divisões diárias adicionam taxa fixa de 12¢ ao fundo comunitário (nunca descontada da sua parte ou reembolso).",
      glassCtxTanda: "Rodas semanais adicionam taxa fixa de 12¢ ao fundo comunitário (nunca descontada da sua parte ou reembolso).",
      glassCtxFamily: "Contatos familiares adicionam taxa fixa de 12¢ ao fundo comunitário (nunca descontada da sua reserva).",
      glassCtxFirm: "Marcos de fornecedores adicionam taxa fixa de $5 ao fundo comunitário (nunca descontada deste repasse).",
      fee12Label: "Taxa fixa 12¢",
      fee5Label: "Taxa fixa $5",
      approvalExact5m: "Aprovação valor exato · janela 5m",
      approvalVouch: "Aprovação valor exato · Aval social",
      approvalFamily: "Confirmação familiar + check-in de 30 dias",
      approvalFirm: (inv) => `${inv} verificada · Dentro do limite Q4`,
      ogPizzaLive1: "Última conta · World Chain 480",
      ogPizzaLive2: (amt) => `${amt} · simulação prévia`,
      ogPizzaLiveSub: (b, r, i) => `Bloco ao vivo #${b} · ${r} de ${i} pagas na rede.`,
      ogPizzaPrev1: (title, n) => `${title}, dividida em ${n}.`,
      ogPizzaPrev2: (amt) => `${amt}\u00A0cada · recibo prévio`,
      ogPizzaPrevSub: "Recibo de prévia sandbox. Não liquidado na rede.",
      ogTanda1: "Roda Semanal Rodada 3 (Prévia)",
      ogTanda2: "$200.00\u00A0cada · recibo prévio",
      ogTandaSub: "8 membros verificados. Recibo de prévia sandbox.",
      ogFamily1: "Liberação Familiar (Prévia)",
      ogFamily2: "$1,500.00 · 2 contatos assinaram",
      ogFamilySub: "Confirmação concluída. Prévia sandbox.",
      ogFirm1: (inv) => `Marco ${inv} (Prévia)`,
      ogFirm2: (amt) => `${amt} · pronto para liberar`,
      ogFirmSub: (s, r) => `${s} de ${r} aprovadores assinaram · Prévia.`,
      doneBtn: "Concluído"
    },
    id: {
      code: "ID",
      langAria: (next) => `Bahasa: Indonesia. Ganti ke ${next}`,
      intentSectionAria: "Bilah niat",
      scenarioRowAria: "Skala kesepakatan",
      liveStripAria: "Status langsung World Chain 480",
      auditTabsAria: "Format ekspor audit",
      closePermitAria: "Tutup tinjauan",
      closeAuditAria: "Tutup paket audit",
      closeStrangerAria: "Tutup pratinjau tamu",
      closeGlassAria: "Tutup rincian biaya",
      ogCanvasAria: "Kartu bukti pratinjau TandaBill 1200 kali 630",
      defaultCustomTitle: "Patungan bersama",
      proofOriginK: "Mode bukti",
      proofOriginV: "Simulasi pratinjau · belum lunas di rantai",
      timeoutToggle: "Batas 72j",
      intentPlaceholder: "Tulis patungan atau tagihan",
      intentLabel: "Tulis patungan atau tagihan",
      adaptBtn: "Sesuaikan",
      adaptAria: "Sesuaikan kartu dengan kesepakatan",
      tabPizza: "Langsung",
      tabTanda: "Arisan",
      tabFamily: "Keluarga",
      tabFirm: "Proyek",
      liveBadgeWithBlock: (b) => `Langsung · World Chain #${b}`,
      liveBadgeNoBlock: "Langsung · World Chain",
      previewBadge: "Pratinjau · demo",
      previewBadgeShort: "Pratinjau",
      seatLedgerHead: "Kursi pratinjau · daftar demo",
      liveStripLive: "Langsung · World Chain 480",
      liveStripPartial: "World Chain 480 · Parsial",
      liveStripPreview: "World Chain 480 · Pratinjau",
      liveStripBlock: (b) => `Blok #${b}`,
      liveStripBlockOffline: "Data baca luring",
      liveStripLatestPrefix: "Terakhir lunas ",
      liveStripLatestFallback: "Mode pratinjau · bukan langsung",
      liveStripCounts: (idx, res) => `${idx} terindeks · ${res} lunas`,
      liveStripCountsFallback: "Mode cadangan aktif",
      settledEyebrow: "BUKTI LUNAS · PRATINJAU",
      settledStatus: "Pratinjau lunas · 200ms",
      settledBadgeCanvas: "PRATINJAU",
      glassPipeLine: (fee) => `${fee} masuk ke kas komunitas bersama`,
      detailsArrow: "Rincian →",
      downloadReceipt: "Unduh bukti",
      copyProofLink: "Salin tautan",
      copiedCheck: "Tersalin ✓",
      viewProof: "Lihat bukti penyelesaian",
      hideProof: "Tutup bukti penyelesaian",
      openPublicProofs: "Buka Bukti Publik ↗",
      netLabel: "Jaringan",
      blockLabel: "Blok terindeks",
      paidToLabel: "Dibayar ke",
      confirmsLabel: "Konfirmasi",
      ruleLabel: "Aturan persetujuan",
      rescueLabel: "Keluar otomatis 72j",
      rescueValue: "Tarik 100% dalam 1 ketukan lewat 72 jam",
      holdLabel: "Tahan aman 1 jam",
      holdValue: "Melindungi pembayar di tarikan akhir, tidak pernah mengunci refund",
      dignityEyebrow: "KELUAR OTOMATIS 72 JAM",
      dignityPulled: "Sudah ditarik",
      dignityReady: "Siap ditarik",
      dignityTitleDone: "Dana penuh kembali.",
      dignityTitleWait: "Jendela keluar 72 jam terbuka.",
      dignitySubDone: (s) => `Bagian ${s} Anda kembali ke dompet tanpa tiket bantuan atau potongan.`,
      dignitySubWait: (s) => `Bagian Anda (${s}) utuh dan siap ditarik kembali dalam 1 ketukan.`,
      dignityProtected: "Saldo terlindungi",
      dignitySourceK: "Sumber angka",
      dignityExit: "Keluar otomatis 72j",
      dignityExitVal: "Tarik 100% dalam 1 ketukan",
      dignityHold: "Tahan aman 1 jam",
      dignityHoldVal: "Melindungi pembayar, tidak pernah mengunci refund",
      dignityPullBtn: (s) => `Tarik 100% (${s})`,
      dignityReturnBtn: "Kembali ke tampilan aktif",
      pizzaEyebrowLive: "LANGSUNG · RANTAI 480",
      pizzaEyebrowPreview: "PRATINJAU SANDBOX",
      pizzaEyebrowCustom: "TAGIHAN · PRATINJAU",
      pizzaSettledCount: (r, i) => `${r} dari ${i} lunas`,
      pizzaPaidCount: (p, t) => `${p} dari ${t} bayar`,
      pizzaStatusPreview: "Mode pratinjau",
      pizzaTitleLive: "Tagihan Rantai Terbaru",
      pizzaTitlePreview: "Malam Pizza (Pratinjau)",
      pizzaShareCustom: (n) => `Pratinjau · 1/${n}`,
      pizzaPaidTo: "Dibayar ke ",
      pizzaVerifiedOrg: "Penyelenggara terverifikasi",
      seatPaid: "Lunas ✓",
      seatYou: "Anda · belum",
      seatPending: "Menunggu",
      payVerb: (amt) => `Bayar ${amt}`,
      pizzaDetailsLive: "Rincian & data rantai",
      pizzaDetailsPreview: "Rincian tagihan",
      pizzaSourceLabel: "Model baca langsung",
      pizzaSourceLive: (amt, via) => `${amt} lunas (via ${via})`,
      pizzaSourceFallback: "Hanya pratinjau (umpan luring)",
      pizzaBillsLabel: "Tagihan rantai",
      pizzaRosterLabel: "Penyelenggara & kursi",
      pizzaRosterVal: "Kursi pratinjau (daftar demo @maya)",
      pizzaBreakdownLabel: "Rincian",
      pizzaBreakdownCustom: (tot, n) => `Total pratinjau ${tot} dibagi rata ${n} orang.`,
      pizzaPaybackLabel: "Dana komunitas",
      pizzaPaybackVal: "Biaya tetap 12¢ (bukan bayar sendiri)",
      previewGuestBtn: "Pratinjau tautan tamu",
      backActiveSplit: "Kembali ke patungan aktif",
      tandaEyebrow: "ARISAN · PRATINJAU",
      tandaRoundStatus: "Putaran 3 dari 8",
      tandaTitle: "Arisan Mingguan 8 Orang",
      tandaRecipient: "Dibayar ke ",
      tandaVerifiedMember: "Anggota terverifikasi",
      tandaGlanceTrust: "8 anggota terverifikasi · Tanpa deposit",
      tandaTrust1: "World ID terverifikasi · 14 bulan",
      tandaTrust2: "Penjaminan aktif: @elena menjamin @mateo",
      tandaMemberCheckK: "Verifikasi",
      tandaVouchK: "Penjaminan",
      tandaPayoutK: "Pencairan Putaran 3",
      tandaPayoutV: "$1,600.00 ke @rosa (pratinjau)",
      tandaCollatK: "Deposit wajib",
      tandaCollatV: "$0 (pratinjau · Penjaminan sosial)",
      tandaPayBtn: "Bayar $200.00",
      tandaDetailsBtn: "Aturan & rincian arisan",
      tandaNote: "Akuntabilitas komunitas tenang tanpa tekanan sosial. Keluar otomatis 72 jam mengembalikan 100%; tahan aman 1 jam di tarikan akhir melindungi pembayar dan tidak mengunci refund.",
      tandaResetBtn: "Ulang pratinjau putaran",
      familyEyebrow: "KELUARGA · PRATINJAU",
      familyStatus: (c, r) => `${c} dari ${r} wali setuju`,
      familyTitle: "Wali Terpercaya",
      familyDest: "Dibayar ke ",
      familyWalletName: "Dompet bank Daniel",
      familyVerifiedWallet: "Dompet terverifikasi",
      familyCheckBody: "Ibu sudah menyetujui. Ketuk Konfirmasi hanya jika sudah bicara langsung dengan Daniel.",
      familyBackupsK: "Wali terpercaya",
      familyBackupsV: "Daniel, Ibu (setuju), Anda",
      familyTimerK: "Pengingat 30 hari",
      familyTimerV: "Cek tenang berikutnya: 24 hari",
      familyConfirmBtn: "Konfirmasi — saya bicara dengan Daniel",
      familyDetailsBtn: "Aturan & rincian wali",
      familyNote: "Keluar otomatis 72 jam menarik 100% dalam 1 ketukan jika macet. Tahan aman 1 jam melindungi pembayar dan tidak pernah mengunci refund.",
      familyResetBtn: "Ulang permintaan keluarga",
      firmEyebrow: "TAHAP · PRATINJAU",
      firmStatus: "Anggaran Q4",
      firmReadiness: () => "Pembayaran siap dirilis setelah tanda tangan 2 penyetuju",
      firmSub: "Pembangunan Studio · Tahap 2",
      firmRecipient: "Penerima",
      firmVerifiedVendor: "Vendor terverifikasi",
      firmInvoiceCode: (num) => `Faktur #${num}`,
      firmInvoiceMatched: "Cocok & sesuai batas Q4",
      firmViewInvoice: "Lihat faktur ↗",
      firmGlassLine: "Biaya tetap $5 masuk ke kas komunitas",
      firmReleaseBtn: (amt) => `Rilis ${amt}`,
      firmAuditBtn: "Paket Audit (PDF · CSV · JSON)",
      firmDetailsBtn: "Penyetuju & rincian kas",
      firmAmountSourceK: "Sumber nominal",
      firmAmountSourceV: (amt) => `Pratinjau (${amt} tahap demo)`,
      firmTelemetryK: "Telemetri rantai",
      firmTelemetryOffline: "Pratinjau · data baca luring",
      firmReleaseRuleK: "Status pelepasan",
      firmReleaseRuleV: "Pembayaran dirilis setelah tanda tangan dari 2 penyetuju",
      firmApprover1: "Penyetuju 1",
      firmApprover1Val: "Elena R. (Ops) · Setuju",
      firmApprover2: "Penyetuju 2",
      firmApprover2Val: "Marcus T. (Keuangan) · Setuju",
      firmSafeguardK: "Keluar otomatis 72j",
      firmSafeguardV: "Kas menarik 100% dalam 1 ketukan lewat 72 jam",
      firmHoldK: "Tahan aman 1 jam",
      firmHoldV: "Melindungi pembayar, tidak mengunci refund",
      firmResetBtn: "Ulang pratinjau tahap",
      permitEyebrow: "TINJAUAN NOMINAL TEPAT",
      permitTitle: "Tinjau sebelum membayar",
      permitOriginLabel: "Sumber data",
      permitAmountLabel: "Nominal tepat",
      permitWindowLabel: "Batas persetujuan",
      permitWindowVal: "Berakhir dalam 5\u00A0menit",
      permitPaidToLabel: "Dibayar ke",
      permitExitLabel: "Keluar otomatis 72j",
      permitExitVal: "Tarik 100% dalam 1\u00A0ketukan",
      permitHoldLabel: "Tahan aman 1 jam",
      permitHoldVal: "Melindungi pembayar, tidak mengunci refund",
      permitCancel: "Batal",
      permitRulePizza: (amt, title, live) => live
        ? `Simulasi membayar ${amt} (angka langsung World Chain) untuk ${title}; persetujuan berakhir dalam 5 menit.`
        : `Simulasi pratinjau: membayar ${amt} untuk ${title}; persetujuan berakhir dalam 5 menit.`,
      permitRuleTanda: "Simulasi pratinjau: membayar $200.00 untuk Putaran 3; persetujuan berakhir dalam 5 menit.",
      permitRuleFirm: (amt, contractor, inv) => `Simulasi pratinjau: merilis ${amt} ke ${contractor} untuk ${inv}; persetujuan berakhir dalam 5 menit.`,
      auditEyebrow: "FAKTUR TERVERIFIKASI & AUDIT · PRATINJAU",
      auditTitle: (inv) => `${inv} · Bukti terverifikasi`,
      auditLead: "Identitas vendor terverifikasi, penyetuju bertanda tangan, dan catatan siap ekspor untuk tim keuangan (data pratinjau).",
      auditTabPdf: "Ringkasan PDF",
      auditTabCsv: "Buku CSV",
      auditTabJson: "Bukti JSON",
      strangerEyebrow: "TAUTAN TAMU · TANPA MASUK",
      strangerTitle: "Tidak perlu akun untuk memeriksa",
      strangerLead: "Siapa pun yang membuka tautan melihat fakta ini dalam 3 detik:",
      strangerOriginLabel: "Sumber data",
      strangerWhoLabel: "Penerima dana",
      strangerShareLabel: "Bagian tepat Anda",
      strangerCustodyLabel: "Dana ditahan kami",
      strangerCustodyVal: "$0 (perlindungan terpisah)",
      strangerCancel: "Kembali ke patungan",
      glassEyebrow: "TRANSPARANSI BIAYA",
      glassTitle: "Kas Komunitas Bersama",
      glassFeeLabel: "Biaya tetap pembayaran ini",
      glassEverydayLabel: "Patungan harian",
      glassEverydayVal: "12¢ tetap ke kas komunitas",
      glassMilestoneLabel: "Tahap kontraktor",
      glassMilestoneVal: "$5 tetap ke kas komunitas",
      glassRefundLabel: "Perlindungan refund",
      glassRefundVal: "100% utuh pada keluar otomatis 72j",
      glassRuleNote: "Biaya layanan tetap mendanai kas komunitas bersama — tidak pernah dibayar kembali ke diri sendiri dan tidak pernah dipotong dari bagian atau refund Anda.",
      glassCtxPizza: "Patungan harian menambahkan biaya tetap 12¢ ke kas komunitas bersama (tidak dipotong dari bagian atau refund Anda).",
      glassCtxTanda: "Arisan mingguan menambahkan biaya tetap 12¢ ke kas komunitas bersama (tidak dipotong dari bagian atau refund Anda).",
      glassCtxFamily: "Wali keluarga menambahkan biaya tetap 12¢ ke kas komunitas bersama (tidak dipotong dari simpanan Anda).",
      glassCtxFirm: "Tahap kontraktor menambahkan biaya tetap $5 ke kas komunitas bersama (tidak dipotong dari pencairan ini).",
      fee12Label: "Biaya tetap 12¢",
      fee5Label: "Biaya tetap $5",
      approvalExact5m: "Persetujuan nominal tepat · batas 5m",
      approvalVouch: "Persetujuan nominal tepat · Penjaminan sosial",
      approvalFamily: "Konfirmasi keluarga + pengingat 30 hari",
      approvalFirm: (inv) => `${inv} terverifikasi · Sesuai batas Q4`,
      ogPizzaLive1: "Tagihan Terbaru · World Chain 480",
      ogPizzaLive2: (amt) => `${amt} · simulasi pratinjau`,
      ogPizzaLiveSub: (b, r, i) => `Blok langsung #${b} · ${r} dari ${i} lunas di rantai.`,
      ogPizzaPrev1: (title, n) => `${title}, dibagi ${n} orang.`,
      ogPizzaPrev2: (amt) => `${amt}\u00A0per orang · bukti pratinjau`,
      ogPizzaPrevSub: "Bukti pratinjau sandbox. Belum lunas di rantai.",
      ogTanda1: "Arisan Mingguan Putaran 3 (Pratinjau)",
      ogTanda2: "$200.00\u00A0per orang · bukti pratinjau",
      ogTandaSub: "8 anggota terverifikasi. Bukti pratinjau sandbox.",
      ogFamily1: "Pelepasan Keluarga (Pratinjau)",
      ogFamily2: "$1,500.00 · disetujui 2 wali",
      ogFamilySub: "Konfirmasi wali selesai. Pratinjau sandbox.",
      ogFirm1: (inv) => `Tahap ${inv} (Pratinjau)`,
      ogFirm2: (amt) => `${amt} · siap dirilis`,
      ogFirmSub: (s, r) => `${s} dari ${r} penyetuju menandatangani · Pratinjau.`,
      doneBtn: "Selesai"
    }
  };

  function tr() {
    return I18N[state.lang] || I18N.en;
  }

  const DEFAULT_PIZZA_SEATS = [
    { id: "maya", handle: "@maya", role: "Organizer", paid: true },
    { id: "carlos", handle: "@carlos", role: "Seat 2", paid: true },
    { id: "sam", handle: "@sam", role: "Seat 3", paid: true },
    { id: "alice", handle: "@alice", role: "You", paid: false, isYou: true }
  ];

  const EXTRA_HANDLES = ["@nina", "@dev", "@leo", "@zoe"];

  const state = {
    lang: "en",
    tier: "pizza",
    dignityTimeout: false,
    refunded: false,
    live: {
      latestOk: false,
      statusOk: false,
      latestDisplay: null,
      latestTokenSymbol: null,
      latestTokenAddress: null,
      latestVia: null,
      chainId: 480,
      blockNumber: null,
      indexedAt: null,
      billsIndexed: null,
      billsResolved: null,
      originMode: "fallback"
    },
    pizza: {
      title: "Pizza Night",
      totalUsd: 64,
      seatCount: 4,
      customParsed: false,
      seats: DEFAULT_PIZZA_SEATS.map((s) => ({ ...s })),
      settled: false,
      proofOpen: false,
      drawerOpen: false,
      copied: false
    },
    tanda: {
      confirmed: false,
      proofOpen: false,
      drawerOpen: false,
      copied: false,
      round: 3,
      totalRounds: 8
    },
    family: {
      confirmedCount: 1,
      requiredCount: 2,
      released: false,
      proofOpen: false,
      drawerOpen: false,
      copied: false
    },
    firm: {
      title: "Contractor Milestone",
      totalUsd: 15000,
      invoiceNumber: "4812",
      contractor: "Northstar Build Co.",
      approversSigned: 2,
      approversRequired: 2,
      settled: false,
      proofOpen: false,
      drawerOpen: false,
      copied: false,
      auditFormat: "pdf"
    },
    pendingPermitAction: null,
    pendingStrangerPermit: null
  };

  function el(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, val] of Object.entries(props)) {
      if (val === undefined || val === null || val === false) continue;
      if (key === "className") node.className = val;
      else if (key === "id") node.id = val;
      else if (key === "hidden") node.hidden = Boolean(val);
      else if (key === "open") node.open = Boolean(val);
      else if (key === "type") node.type = val;
      else if (key === "width") node.width = val;
      else if (key === "height") node.height = val;
      else if (key.startsWith("on") && typeof val === "function") {
        node.addEventListener(key.slice(2).toLowerCase(), val);
      } else {
        node.setAttribute(key, String(val));
      }
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      if (typeof child === "string" || typeof child === "number") {
        node.appendChild(document.createTextNode(String(child)));
      } else {
        node.appendChild(child);
      }
    }
    return node;
  }

  function fmtUsd(num) {
    return (
      "$" +
      Number(num).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
      })
    );
  }

  function fmtInt(num) {
    return Number(num).toLocaleString("en-US");
  }

  function formatTokenUnits(rawUnits, decimals) {
    let digits = "";
    if (typeof rawUnits === "number" && Number.isFinite(rawUnits) && rawUnits >= 0) {
      digits = Math.trunc(rawUnits).toLocaleString("fullwide", { useGrouping: false });
    } else if (typeof rawUnits === "string" && /^\d+$/.test(rawUnits.trim())) {
      digits = rawUnits.trim();
    } else {
      return null;
    }
    try {
      const bi = BigInt(digits);
      const divisor = BigInt(10) ** BigInt(decimals);
      const whole = bi / divisor;
      const frac = bi % divisor;
      const fracPadded = frac.toString().padStart(decimals, "0");
      let fracTrimmed = fracPadded.slice(0, 4).replace(/0+$/, "");
      if (fracTrimmed.length < 2) fracTrimmed = fracPadded.slice(0, 2);
      const wholeFmt = whole.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
      return `${wholeFmt}.${fracTrimmed}`;
    } catch (_) {
      return null;
    }
  }

  function parseLatestSettled(payload) {
    if (!payload || typeof payload !== "object" || !payload.top || typeof payload.top !== "object") {
      return null;
    }
    const tokenRaw = typeof payload.top.token === "string" ? payload.top.token.trim().toLowerCase() : "";
    if (!/^0x[0-9a-f]{40}$/.test(tokenRaw)) return null;

    const meta = CHAIN_480_TOKENS[tokenRaw];
    const viaRaw = typeof payload.via === "string" ? payload.via.trim().toLowerCase() : "chain";
    const safeVia = /^[a-z0-9_-]{1,24}$/.test(viaRaw) ? viaRaw : "chain";

    if (meta) {
      const formatted = formatTokenUnits(payload.top.amount_units, meta.decimals);
      if (!formatted) return null;
      const display = meta.fiat ? `$${formatted}` : `${formatted}\u00A0${meta.symbol}`;
      return {
        display,
        symbol: meta.symbol,
        tokenAddress: tokenRaw,
        via: safeVia
      };
    }

    const fallbackUnits = formatTokenUnits(payload.top.amount_units, 18);
    if (!fallbackUnits) return null;
    return {
      display: `${fallbackUnits}\u00A0units`,
      symbol: "TOKEN",
      tokenAddress: tokenRaw,
      via: safeVia
    };
  }

  function parseLiveStatus(payload) {
    if (!payload || typeof payload !== "object") return null;
    const chainId = Number(payload.chainId ?? payload.chain_id);
    const blockNumber = Number(payload.blockNumber);
    const billsIndexed = Number(payload.bills_indexed);
    const billsResolved = Number(payload.bills_resolved);
    if (
      !Number.isInteger(chainId) || chainId <= 0 ||
      !Number.isInteger(blockNumber) || blockNumber <= 0 ||
      !Number.isInteger(billsIndexed) || billsIndexed < 0 ||
      !Number.isInteger(billsResolved) || billsResolved < 0
    ) {
      return null;
    }
    const indexedAt =
      typeof payload.indexedAt === "string" && /^\d{4}-\d{2}-\d{2}T[\d:.]+Z$/.test(payload.indexedAt)
        ? payload.indexedAt
        : null;
    return {
      indexed: Boolean(payload.indexed),
      chainId,
      blockNumber,
      billsIndexed,
      billsResolved,
      indexedAt
    };
  }

  function resolveReadModelUrls() {
    try {
      const params = new URLSearchParams(window.location.search);
      if (params.get("offline") === "1") return null;
      const proto = window.location.protocol;
      if (proto === "https:" || proto === "http:") {
        return {
          latestSettled: "/api/latest-settled",
          liveStatus: "/api/live-status",
          originMode: "same-origin"
        };
      }
      if (params.get("live") === "fetch") {
        return {
          latestSettled: "https://tandabill-website.vercel.app/api/latest-settled",
          liveStatus: "https://tandabill-website.vercel.app/api/live-status",
          originMode: "explicit-cross-origin"
        };
      }
    } catch (_) {
      return null;
    }
    return null;
  }

  async function safeFetchJson(url) {
    try {
      const controller = typeof AbortController === "function" ? new AbortController() : null;
      const timer = controller ? window.setTimeout(() => controller.abort(), 5000) : null;
      const res = await fetch(url, {
        method: "GET",
        cache: "no-store",
        headers: { Accept: "application/json" },
        signal: controller ? controller.signal : undefined
      });
      if (timer) window.clearTimeout(timer);
      if (!res || !res.ok) return null;
      return await res.json();
    } catch (_) {
      return null;
    }
  }

  async function hydrateLiveReadModel() {
    const urls = resolveReadModelUrls();
    if (!urls) {
      state.live.originMode = "fallback";
      renderLiveStrip();
      return;
    }

    state.live.originMode = urls.originMode;
    const [latestRes, statusRes] = await Promise.allSettled([
      safeFetchJson(urls.latestSettled),
      safeFetchJson(urls.liveStatus)
    ]);

    const parsedLatest = latestRes.status === "fulfilled" ? parseLatestSettled(latestRes.value) : null;
    const parsedStatus = statusRes.status === "fulfilled" ? parseLiveStatus(statusRes.value) : null;

    if (parsedLatest) {
      state.live.latestOk = true;
      state.live.latestDisplay = parsedLatest.display;
      state.live.latestTokenSymbol = parsedLatest.symbol;
      state.live.latestTokenAddress = parsedLatest.tokenAddress;
      state.live.latestVia = parsedLatest.via;
    } else {
      state.live.latestOk = false;
      state.live.latestDisplay = null;
    }

    if (parsedStatus) {
      state.live.statusOk = true;
      state.live.chainId = parsedStatus.chainId;
      state.live.blockNumber = parsedStatus.blockNumber;
      state.live.billsIndexed = parsedStatus.billsIndexed;
      state.live.billsResolved = parsedStatus.billsResolved;
      state.live.indexedAt = parsedStatus.indexedAt;
    } else {
      state.live.statusOk = false;
      state.live.blockNumber = null;
      state.live.billsIndexed = null;
      state.live.billsResolved = null;
    }

    renderLiveStrip();
    const needsCardRefresh =
      state.tier === "pizza" ||
      state.dignityTimeout ||
      (state.tier === "firm" && (state.firm.drawerOpen || state.firm.settled)) ||
      (state.tier === "tanda" && state.tanda.confirmed) ||
      (state.tier === "family" && state.family.released);
    if (needsCardRefresh) {
      render();
    }
  }

  function liveAttributionText() {
    const t = tr();
    return state.live.statusOk
      ? t.liveBadgeWithBlock(fmtInt(state.live.blockNumber))
      : t.liveBadgeNoBlock;
  }

  function makeOriginBadge(isLive, customText) {
    const t = tr();
    const label = customText || (isLive ? liveAttributionText() : t.previewBadge);
    return el(
      "span",
      {
        className: `origin-badge ${isLive ? "is-live" : "is-preview"}`,
        "data-origin": isLive ? "live" : "preview"
      },
      el("span", { className: "origin-dot", "aria-hidden": "true" }),
      el("span", {}, label)
    );
  }

  function makeStatusReadout(text, modifierClass = "") {
    const cls = modifierClass ? `status-readout ${modifierClass}` : "status-readout";
    return el(
      "span",
      { className: cls },
      el("span", { className: "status-dot", "aria-hidden": "true" }),
      text
    );
  }

  function makeCounterpartyProof(label) {
    return el(
      "span",
      { className: "counterparty-proof" },
      el("span", { className: "proof-check", "aria-hidden": "true" }, "✓"),
      label
    );
  }

  function makeInfoRow(label, value, opts = {}) {
    const rowCls = opts.stacked ? "info-row is-stacked" : "info-row";
    const valCls = opts.valClass ? `info-v ${opts.valClass}` : "info-v";
    return el(
      "div",
      { className: rowCls },
      el("span", { className: "info-k" }, label),
      el("span", { className: valCls }, value)
    );
  }

  function makeDisclosure(summaryLabel, opts, ...bodyChildren) {
    const detailsProps = {
      className: "details-disclosure",
      open: Boolean(opts && opts.open),
      id: opts && opts.id ? opts.id : undefined,
      onToggle: opts && typeof opts.onToggle === "function" ? opts.onToggle : undefined
    };
    return el(
      "details",
      detailsProps,
      el(
        "summary",
        { className: "details-summary", id: opts && opts.summaryId ? opts.summaryId : undefined },
        el("span", {}, summaryLabel),
        el("span", { className: "details-chevron", "aria-hidden": "true" }, "▾")
      ),
      el("div", { className: "details-body" }, ...bodyChildren)
    );
  }

  function getFirmInvoiceLabel() {
    return tr().firmInvoiceCode(state.firm.invoiceNumber);
  }

  function buildAuditPackets() {
    const t = tr();
    const amountStr = fmtUsd(state.firm.totalUsd);
    const invLabel = getFirmInvoiceLabel();
    const blockNote = state.live.statusOk
      ? `World Chain Mainnet (480) · #${fmtInt(state.live.blockNumber)}`
      : "World Chain Mainnet (480) · offline";
    return {
      pdf: [
        `TANDABILL — ${t.auditEyebrow}`,
        "---------------------------------------------------------",
        `${t.firmSub} — ${invLabel}`,
        `${t.firmAmountSourceK}: ${t.firmAmountSourceV(amountStr)}`,
        `${t.firmTelemetryK}: ${blockNote}`,
        `${t.firmReleaseRuleK}: ${t.firmReleaseRuleV}`,
        `${t.firmApprover1}: ${t.firmApprover1Val}`,
        `${t.firmApprover2}: ${t.firmApprover2Val}`,
        `${t.firmRecipient}: ${state.firm.contractor} (${t.firmVerifiedVendor})`,
        `${t.glassFeeLabel}: ${t.fee5Label}`,
        `${t.firmSafeguardK}: ${t.firmSafeguardV}`,
        `${t.firmHoldK}: ${t.firmHoldV}`
      ].join("\n"),
      csv: [
        "invoice,milestone_usd,data_origin,chain_id,live_block,approvers_signed,fee_usd,status",
        `INV-${state.firm.invoiceNumber},${state.firm.totalUsd.toFixed(2)},preview,480,${state.live.blockNumber || "offline"},${state.firm.approversSigned}/${state.firm.approversRequired},5.00,READY_TO_RELEASE_PREVIEW`
      ].join("\n"),
      json: JSON.stringify(
        {
          mode: "sandbox_preview",
          locale: state.lang,
          invoice: invLabel,
          vendor: state.firm.contractor,
          vendor_verified: true,
          amount_usd: amountStr,
          amount_origin: "preview",
          chain_id: state.live.chainId,
          live_block_number: state.live.blockNumber,
          release_rule: t.firmReleaseRuleV,
          approvers: {
            signed: state.firm.approversSigned,
            required: state.firm.approversRequired,
            signers: [t.firmApprover1Val, t.firmApprover2Val]
          },
          flat_fee: t.fee5Label,
          auto_exit_72h: t.firmSafeguardV,
          safety_hold_1h: t.firmHoldV
        },
        null,
        2
      )
    };
  }

  const livingCard = document.getElementById("livingCard");
  const liveDataStrip = document.getElementById("liveDataStrip");
  const liveStripTitle = document.getElementById("liveStripTitle");
  const liveStripBlock = document.getElementById("liveStripBlock");
  const liveStripLatest = document.getElementById("liveStripLatest");
  const liveStripCounts = document.getElementById("liveStripCounts");

  const intentSection = document.getElementById("intentSection");
  const scenarioRow = document.getElementById("scenarioRow");
  const intentInput = document.getElementById("intentInput");
  const intentInputLabel = document.getElementById("intentInputLabel");
  const intentParseBtn = document.getElementById("intentParseBtn");
  const langToggle = document.getElementById("langToggle");
  const dignityToggle = document.getElementById("dignityToggle");
  const dignityToggleLabel = document.getElementById("dignityToggleLabel");
  const scenarioPills = Array.from(document.querySelectorAll(".scenario-pill"));

  const permitBackdrop = document.getElementById("permitSheetBackdrop");
  const permitEyebrow = document.getElementById("permitEyebrow");
  const permitSheetTitle = document.getElementById("permitSheetTitle");
  const permitRuleText = document.getElementById("permitRuleText");
  const permitOriginLabel = document.getElementById("permitOriginLabel");
  const permitOriginVal = document.getElementById("permitOriginVal");
  const permitAmountLabel = document.getElementById("permitAmountLabel");
  const permitAmountVal = document.getElementById("permitAmountVal");
  const permitWindowLabel = document.getElementById("permitWindowLabel");
  const permitWindowVal = document.getElementById("permitWindowVal");
  const permitPaidToLabel = document.getElementById("permitPaidToLabel");
  const permitClaimerVal = document.getElementById("permitClaimerVal");
  const permitExitLabel = document.getElementById("permitExitLabel");
  const permitExitVal = document.getElementById("permitExitVal");
  const permitHoldLabel = document.getElementById("permitHoldLabel");
  const permitHoldVal = document.getElementById("permitHoldVal");
  const confirmPermitBtn = document.getElementById("confirmPermitBtn");
  const cancelPermitBtn = document.getElementById("cancelPermitBtn");
  const closePermitBtn = document.getElementById("closePermitBtn");

  const auditBackdrop = document.getElementById("auditModalBackdrop");
  const auditEyebrow = document.getElementById("auditEyebrow");
  const auditModalTitle = document.getElementById("auditModalTitle");
  const auditModalLead = document.getElementById("auditModalLead");
  const auditTabPdf = document.getElementById("auditTabPdf");
  const auditTabCsv = document.getElementById("auditTabCsv");
  const auditTabJson = document.getElementById("auditTabJson");
  const auditPreview = document.getElementById("auditPreview");
  const closeAuditBtn = document.getElementById("closeAuditBtn");
  const doneAuditBtn = document.getElementById("doneAuditBtn");
  const auditTabsContainer = document.getElementById("auditTabs");
  const auditTabs = Array.from(document.querySelectorAll(".audit-tab"));

  const strangerBackdrop = document.getElementById("strangerSheetBackdrop");
  const strangerEyebrow = document.getElementById("strangerEyebrow");
  const strangerSheetTitle = document.getElementById("strangerSheetTitle");
  const strangerSheetLead = document.getElementById("strangerSheetLead");
  const strangerOriginLabel = document.getElementById("strangerOriginLabel");
  const strangerOriginVal = document.getElementById("strangerOriginVal");
  const strangerWhoLabel = document.getElementById("strangerWhoLabel");
  const strangerWhoVal = document.getElementById("strangerWhoVal");
  const strangerShareLabel = document.getElementById("strangerShareLabel");
  const strangerShareVal = document.getElementById("strangerShareVal");
  const strangerExitLabel = document.getElementById("strangerExitLabel");
  const strangerExitVal = document.getElementById("strangerExitVal");
  const strangerHoldLabel = document.getElementById("strangerHoldLabel");
  const strangerHoldVal = document.getElementById("strangerHoldVal");
  const strangerCustodyLabel = document.getElementById("strangerCustodyLabel");
  const strangerCustodyVal = document.getElementById("strangerCustodyVal");
  const strangerPayBtn = document.getElementById("strangerPayBtn");
  const cancelStrangerBtn = document.getElementById("cancelStrangerBtn");
  const closeStrangerBtn = document.getElementById("closeStrangerBtn");

  const glassPipeBackdrop = document.getElementById("glassPipeBackdrop");
  const glassPipeEyebrow = document.getElementById("glassPipeEyebrow");
  const glassPipeTitle = document.getElementById("glassPipeTitle");
  const glassPipeLead = document.getElementById("glassPipeLead");
  const glassPipeFeeLabel = document.getElementById("glassPipeFeeLabel");
  const glassPipeFeeVal = document.getElementById("glassPipeFeeVal");
  const glassPipeEverydayLabel = document.getElementById("glassPipeEverydayLabel");
  const glassPipeEverydayVal = document.getElementById("glassPipeEverydayVal");
  const glassPipeMilestoneLabel = document.getElementById("glassPipeMilestoneLabel");
  const glassPipeMilestoneVal = document.getElementById("glassPipeMilestoneVal");
  const glassPipeRefundLabel = document.getElementById("glassPipeRefundLabel");
  const glassPipeRefundVal = document.getElementById("glassPipeRefundVal");
  const glassPipeRuleNote = document.getElementById("glassPipeRuleNote");
  const closeGlassPipeBtn = document.getElementById("closeGlassPipeBtn");
  const doneGlassPipeBtn = document.getElementById("doneGlassPipeBtn");

  function renderLiveStrip() {
    if (!liveDataStrip) return;
    const t = tr();
    const bothLive = state.live.latestOk && state.live.statusOk;
    const anyLive = state.live.latestOk || state.live.statusOk;

    liveDataStrip.classList.toggle("is-live", anyLive);
    liveStripTitle.textContent = bothLive
      ? t.liveStripLive
      : anyLive
        ? t.liveStripPartial
        : t.liveStripPreview;

    liveStripBlock.textContent = state.live.statusOk
      ? t.liveStripBlock(fmtInt(state.live.blockNumber))
      : t.liveStripBlockOffline;

    if (state.live.latestOk && state.live.latestDisplay) {
      liveStripLatest.replaceChildren(
        document.createTextNode(t.liveStripLatestPrefix),
        el("strong", {}, state.live.latestDisplay)
      );
    } else {
      liveStripLatest.textContent = t.liveStripLatestFallback;
    }

    liveStripCounts.textContent = state.live.statusOk
      ? t.liveStripCounts(fmtInt(state.live.billsIndexed), fmtInt(state.live.billsResolved))
      : t.liveStripCountsFallback;
  }

  function applyStaticLocale() {
    const t = tr();
    const nextLang = LANG_ORDER[(LANG_ORDER.indexOf(state.lang) + 1) % LANG_ORDER.length].toUpperCase();
    document.documentElement.lang = state.lang;
    if (langToggle) {
      langToggle.textContent = t.code;
      langToggle.setAttribute("data-lang", state.lang);
      langToggle.setAttribute("aria-label", t.langAria(nextLang));
    }
    if (intentSection) intentSection.setAttribute("aria-label", t.intentSectionAria);
    if (scenarioRow) scenarioRow.setAttribute("aria-label", t.scenarioRowAria);
    if (liveDataStrip) liveDataStrip.setAttribute("aria-label", t.liveStripAria);
    if (auditTabsContainer) auditTabsContainer.setAttribute("aria-label", t.auditTabsAria);
    if (closePermitBtn) closePermitBtn.setAttribute("aria-label", t.closePermitAria);
    if (closeAuditBtn) closeAuditBtn.setAttribute("aria-label", t.closeAuditAria);
    if (closeStrangerBtn) closeStrangerBtn.setAttribute("aria-label", t.closeStrangerAria);
    if (closeGlassPipeBtn) closeGlassPipeBtn.setAttribute("aria-label", t.closeGlassAria);
    if (dignityToggleLabel) dignityToggleLabel.textContent = t.timeoutToggle;
    if (intentInput) intentInput.placeholder = t.intentPlaceholder;
    if (intentInputLabel) intentInputLabel.textContent = t.intentLabel;
    if (intentParseBtn) {
      intentParseBtn.textContent = t.adaptBtn;
      intentParseBtn.setAttribute("aria-label", t.adaptAria);
    }
    const tabMap = {
      pizza: t.tabPizza,
      tanda: t.tabTanda,
      family: t.tabFamily,
      firm: t.tabFirm
    };
    scenarioPills.forEach((pill) => {
      if (tabMap[pill.dataset.tier]) {
        pill.textContent = tabMap[pill.dataset.tier];
      }
    });

    if (permitEyebrow) permitEyebrow.textContent = t.permitEyebrow;
    if (permitSheetTitle) permitSheetTitle.textContent = t.permitTitle;
    if (permitOriginLabel) permitOriginLabel.textContent = t.permitOriginLabel;
    if (permitAmountLabel) permitAmountLabel.textContent = t.permitAmountLabel;
    if (permitWindowLabel) permitWindowLabel.textContent = t.permitWindowLabel;
    if (permitWindowVal) permitWindowVal.textContent = t.permitWindowVal;
    if (permitPaidToLabel) permitPaidToLabel.textContent = t.permitPaidToLabel;
    if (permitExitLabel) permitExitLabel.textContent = t.permitExitLabel;
    if (permitExitVal) permitExitVal.textContent = t.permitExitVal;
    if (permitHoldLabel) permitHoldLabel.textContent = t.permitHoldLabel;
    if (permitHoldVal) permitHoldVal.textContent = t.permitHoldVal;
    if (cancelPermitBtn) cancelPermitBtn.textContent = t.permitCancel;

    if (auditEyebrow) auditEyebrow.textContent = t.auditEyebrow;
    if (auditModalTitle) auditModalTitle.textContent = t.auditTitle(getFirmInvoiceLabel());
    if (auditModalLead) auditModalLead.textContent = t.auditLead;
    if (auditTabPdf) auditTabPdf.textContent = t.auditTabPdf;
    if (auditTabCsv) auditTabCsv.textContent = t.auditTabCsv;
    if (auditTabJson) auditTabJson.textContent = t.auditTabJson;
    if (doneAuditBtn) doneAuditBtn.textContent = t.doneBtn;

    if (strangerEyebrow) strangerEyebrow.textContent = t.strangerEyebrow;
    if (strangerSheetTitle) strangerSheetTitle.textContent = t.strangerTitle;
    if (strangerSheetLead) strangerSheetLead.textContent = t.strangerLead;
    if (strangerOriginLabel) strangerOriginLabel.textContent = t.strangerOriginLabel;
    if (strangerWhoLabel) strangerWhoLabel.textContent = t.strangerWhoLabel;
    if (strangerShareLabel) strangerShareLabel.textContent = t.strangerShareLabel;
    if (strangerExitLabel) strangerExitLabel.textContent = t.permitExitLabel;
    if (strangerExitVal) strangerExitVal.textContent = t.permitExitVal;
    if (strangerHoldLabel) strangerHoldLabel.textContent = t.permitHoldLabel;
    if (strangerHoldVal) strangerHoldVal.textContent = t.permitHoldVal;
    if (strangerCustodyLabel) strangerCustodyLabel.textContent = t.strangerCustodyLabel;
    if (strangerCustodyVal) strangerCustodyVal.textContent = t.strangerCustodyVal;
    if (cancelStrangerBtn) cancelStrangerBtn.textContent = t.strangerCancel;

    if (glassPipeEyebrow) glassPipeEyebrow.textContent = t.glassEyebrow;
    if (glassPipeTitle) glassPipeTitle.textContent = t.glassTitle;
    if (glassPipeFeeLabel) glassPipeFeeLabel.textContent = t.glassFeeLabel;
    if (glassPipeEverydayLabel) glassPipeEverydayLabel.textContent = t.glassEverydayLabel;
    if (glassPipeEverydayVal) glassPipeEverydayVal.textContent = t.glassEverydayVal;
    if (glassPipeMilestoneLabel) glassPipeMilestoneLabel.textContent = t.glassMilestoneLabel;
    if (glassPipeMilestoneVal) glassPipeMilestoneVal.textContent = t.glassMilestoneVal;
    if (glassPipeRefundLabel) glassPipeRefundLabel.textContent = t.glassRefundLabel;
    if (glassPipeRefundVal) glassPipeRefundVal.textContent = t.glassRefundVal;
    if (glassPipeRuleNote) glassPipeRuleNote.textContent = t.glassRuleNote;
    if (doneGlassPipeBtn) doneGlassPipeBtn.textContent = t.doneBtn;

    renderLiveStrip();
  }

  function parseNaturalIntent(raw) {
    const clean = (raw || "").trim();
    if (!clean) return false;
    const lower = clean.toLowerCase();

    const kMatch = lower.match(/\$?\s*(\d+(?:\.\d+)?)\s*k\b/);
    const numMatch = clean.match(/\$\s*([\d,]+(?:\.\d+)?)/) || clean.match(/\b(\d{2,6}(?:,\d{3})*(?:\.\d+)?)\b/);
    const seatMatch = lower.match(/\b([2-8])\s*(?:ways?|people|friends?|seats?|personas?|pessoas?|amigos?|partes?|orang)\b/);

    let parsedAmount = null;
    if (kMatch) {
      parsedAmount = parseFloat(kMatch[1]) * 1000;
    } else if (numMatch) {
      const candidate = parseFloat(numMatch[1].replace(/,/g, ""));
      if (!Number.isNaN(candidate) && candidate > 0) {
        parsedAmount = candidate;
      }
    }

    if (/(firm|work|contractor|studio|vendor|invoice|factura|fatura|faktur|finance|controller|milestone)/.test(lower) || (parsedAmount && parsedAmount >= 5000)) {
      state.firm.totalUsd = parsedAmount && parsedAmount >= 5000 ? parsedAmount : 15000;
      const invMatch = clean.match(/#\s*(\d+)/);
      state.firm.invoiceNumber = invMatch ? invMatch[1] : "4812";
      state.firm.settled = false;
      state.firm.proofOpen = false;
      state.firm.copied = false;
      setTier("firm");
      return true;
    }

    if (/(family|familia|família|keluarga|daniel|backup|bank|guardian|mom|dad)/.test(lower)) {
      setTier("family");
      return true;
    }

    if (/(tanda|circle|círculo|roda|arisan|weekly|rosa|vouch|round)/.test(lower)) {
      setTier("tanda");
      return true;
    }

    const isSplitCue = /(pizza|sushi|dinner|airbnb|lunch|tab|split|trip|drinks|coffee|ways|friends|seats|cena|almuerzo|cuenta|conta|jantar|patungan|tagihan|makan)/.test(lower);
    if (isSplitCue || parsedAmount || seatMatch) {
      const total = parsedAmount && parsedAmount < 5000 ? parsedAmount : 64;
      const seatsN = seatMatch ? parseInt(seatMatch[1], 10) : 4;
      const titleWord = clean
        .replace(/\$[\d,]+(?:\.\d+)?k?/gi, "")
        .replace(/\b\d+\s*(?:ways?|people|friends?|seats?|personas?|pessoas?|amigos?|partes?|orang)\b/gi, "")
        .replace(/\b\d+(?:,\d{3})*(?:\.\d+)?\b/g, "")
        .trim();
      const niceTitle = titleWord
        ? titleWord.replace(/\b\w/g, (c) => c.toUpperCase()).slice(0, 26)
        : tr().defaultCustomTitle;

      const pool = [
        ...DEFAULT_PIZZA_SEATS.map((s) => ({ ...s, isYou: false })),
        ...EXTRA_HANDLES.map((h, i) => ({ id: `extra${i}`, handle: h, role: `Seat ${i + 5}`, paid: true, isYou: false }))
      ];
      state.pizza.title = niceTitle;
      state.pizza.totalUsd = total;
      state.pizza.seatCount = seatsN;
      state.pizza.customParsed = true;
      state.pizza.settled = false;
      state.pizza.proofOpen = false;
      state.pizza.copied = false;
      state.pizza.seats = pool.slice(0, seatsN).map((s, idx) => ({
        ...s,
        paid: idx < seatsN - 1,
        isYou: idx === seatsN - 1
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

  function isTier1Live() {
    return !state.pizza.customParsed && state.live.latestOk && Boolean(state.live.latestDisplay);
  }

  function getActiveTier1Amount() {
    if (isTier1Live()) {
      return state.live.latestDisplay;
    }
    return fmtUsd(state.pizza.totalUsd / state.pizza.seatCount);
  }

  function flashConfirm(callback) {
    livingCard.classList.add("is-flash");
    window.setTimeout(() => {
      callback();
      livingCard.classList.remove("is-flash");
      render();
    }, 200);
  }

  let lastFocusedBeforeModal = null;

  function rememberModalFocus() {
    if (document.activeElement && document.activeElement !== document.body) {
      lastFocusedBeforeModal = document.activeElement;
    }
  }

  function restoreModalFocus() {
    if (lastFocusedBeforeModal && typeof lastFocusedBeforeModal.focus === "function" && lastFocusedBeforeModal.isConnected) {
      lastFocusedBeforeModal.focus();
    }
    lastFocusedBeforeModal = null;
  }

  function openPermitSheet(config) {
    rememberModalFocus();
    state.pendingPermitAction = config.onConfirm;
    permitRuleText.textContent = config.ruleText;
    permitOriginVal.textContent = config.originText;
    permitAmountVal.textContent = config.amountText;
    permitClaimerVal.textContent = config.claimerText;
    confirmPermitBtn.textContent = config.ctaLabel;
    permitBackdrop.hidden = false;
    confirmPermitBtn.focus();
  }

  function closePermitSheet() {
    permitBackdrop.hidden = true;
    state.pendingPermitAction = null;
    restoreModalFocus();
  }

  function openAuditModal() {
    rememberModalFocus();
    auditModalTitle.textContent = tr().auditTitle(getFirmInvoiceLabel());
    auditBackdrop.hidden = false;
    renderAuditPreview();
    doneAuditBtn.focus();
  }

  function closeAuditModal() {
    auditBackdrop.hidden = true;
    restoreModalFocus();
  }

  function openStrangerSheet(whoText, shareText, originText, onPay) {
    rememberModalFocus();
    strangerOriginVal.textContent = originText;
    strangerWhoVal.textContent = whoText;
    strangerShareVal.textContent = shareText;
    strangerPayBtn.textContent = tr().payVerb(shareText);
    state.pendingStrangerPermit = onPay;
    strangerBackdrop.hidden = false;
    strangerPayBtn.focus();
  }

  function closeStrangerSheet() {
    strangerBackdrop.hidden = true;
    state.pendingStrangerPermit = null;
    restoreModalFocus();
  }

  function openGlassPipeSheet(feeLabel, contextLine) {
    rememberModalFocus();
    glassPipeFeeVal.textContent = feeLabel;
    glassPipeLead.textContent = contextLine;
    glassPipeBackdrop.hidden = false;
    doneGlassPipeBtn.focus();
  }

  function closeGlassPipeSheet() {
    glassPipeBackdrop.hidden = true;
    restoreModalFocus();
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

  function fitCanvasText(ctx, text, maxWidth, startSize, minSize, weight) {
    let size = startSize;
    while (size >= minSize) {
      ctx.font = `${weight} ${size}px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif`;
      if (ctx.measureText(text).width <= maxWidth) return size;
      size -= 2;
    }
    return minSize;
  }

  function drawSettledOgCanvas(canvas, spec) {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const W = 1200;
    const H = 630;
    const maxTextW = W - 128;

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

    ctx.fillStyle = "#f3f5fa";
    ctx.font = "700 34px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif";
    ctx.textBaseline = "middle";
    ctx.fillText("TandaBill", 136, 94);

    const pillW = 210;
    const pillH = 54;
    const pillX = W - 64 - pillW;
    const pillY = 66;
    ctx.beginPath();
    ctx.roundRect(pillX, pillY, pillW, pillH, 27);
    ctx.fillStyle = "rgba(245, 181, 71, 0.14)";
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = "rgba(245, 181, 71, 0.55)";
    ctx.stroke();

    ctx.fillStyle = "#ffd990";
    ctx.font = "700 22px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(spec.badge || "PREVIEW", pillX + pillW / 2, pillY + pillH / 2 + 1);

    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = "#ffffff";

    const s1 = fitCanvasText(ctx, spec.line1, maxTextW, 56, 38, "700");
    ctx.font = `700 ${s1}px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif`;
    ctx.fillText(spec.line1, 64, 256);

    const s2 = fitCanvasText(ctx, spec.line2, maxTextW, 56, 36, "700");
    ctx.font = `700 ${s2}px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif`;
    ctx.fillText(spec.line2, 64, 338);

    const sSub = fitCanvasText(ctx, spec.subline, maxTextW, 30, 22, "500");
    ctx.fillStyle = "#a6aec3";
    ctx.font = `500 ${sSub}px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif`;
    ctx.fillText(spec.subline, 64, 416);

    ctx.fillStyle = "#b7c3dc";
    ctx.font = "600 26px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif";
    ctx.fillText("tandabill.world", 64, 558);
  }

  function renderSettledStudio(spec) {
    const t = tr();
    const tierState = state[state.tier];
    livingCard.className = "living-card is-flash";

    const canvas = el("canvas", {
      id: "ogPreviewCanvas",
      className: "og-canvas",
      width: 1200,
      height: 630,
      "aria-label": t.ogCanvasAria
    });

    const proofRows = [
      makeInfoRow(t.proofOriginK, t.proofOriginV, { valClass: "is-preview-val" }),
      makeInfoRow(t.netLabel, "World Chain Mainnet (480)")
    ];
    if (state.live.statusOk) {
      proofRows.push(makeInfoRow(t.blockLabel, `#${fmtInt(state.live.blockNumber)}`, { valClass: "is-live-val" }));
    }
    proofRows.push(
      makeInfoRow(t.paidToLabel, spec.claimerRow),
      makeInfoRow(t.confirmsLabel, spec.confirmRow),
      makeInfoRow(t.ruleLabel, spec.approvalRow),
      makeInfoRow(t.rescueLabel, t.rescueValue),
      makeInfoRow(t.holdLabel, t.holdValue)
    );

    const proofDrawer = el(
      "div",
      { id: "proofDrawer", className: "proof-drawer", hidden: !tierState.proofOpen },
      ...proofRows,
      el(
        "a",
        {
          id: "openPublicProofsLink",
          className: "proof-ext-link",
          href: "https://app.tandabill.world/proofs",
          target: "_blank",
          rel: "noopener noreferrer"
        },
        t.openPublicProofs
      )
    );

    const actionStackChildren = [
      el(
        "button",
        {
          id: "toggleProofBtn",
          className: "cta-secondary",
          type: "button",
          "aria-expanded": tierState.proofOpen ? "true" : "false",
          onClick: () => {
            tierState.proofOpen = !tierState.proofOpen;
            render();
          }
        },
        tierState.proofOpen ? t.hideProof : t.viewProof
      )
    ];

    if (spec.extraButton) {
      actionStackChildren.push(spec.extraButton);
    }

    actionStackChildren.push(
      el(
        "button",
        {
          id: "resetSettledBtn",
          className: "cta-secondary",
          type: "button",
          onClick: spec.onReset
        },
        spec.resetLabel
      )
    );

    livingCard.replaceChildren(
      el(
        "div",
        { className: "card-top" },
        el("span", { className: "eyebrow" }, t.settledEyebrow),
        makeStatusReadout(t.settledStatus, "is-settled")
      ),
      el("div", { className: "og-canvas-wrap" }, canvas),
      el(
        "button",
        {
          id: "glassPipeBtn",
          className: "glass-pipe-btn",
          type: "button",
          onClick: () => openGlassPipeSheet(spec.feeLabel, spec.glassPipeContext)
        },
        el(
          "span",
          { className: "glass-pipe-left" },
          el("span", { className: "glass-pipe-dot", "aria-hidden": "true" }),
          el("span", {}, t.glassPipeLine(spec.feeLabel))
        ),
        el("span", { className: "glass-pipe-chevron", "aria-hidden": "true" }, t.detailsArrow)
      ),
      el(
        "div",
        { className: "dual-actions" },
        el(
          "button",
          {
            id: "downloadOgBtn",
            className: "cta-secondary",
            type: "button",
            onClick: () => {
              const link = document.createElement("a");
              link.download = spec.downloadName;
              link.href = canvas.toDataURL("image/png");
              link.click();
            }
          },
          t.downloadReceipt
        ),
        el(
          "button",
          {
            id: "copyProofBtn",
            className: `cta-secondary ${tierState.copied ? "is-copied" : ""}`,
            type: "button",
            onClick: () => {
              const proofUrl = "https://app.tandabill.world/proofs";
              if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(proofUrl).catch(() => {});
              }
              tierState.copied = true;
              render();
            }
          },
          tierState.copied ? t.copiedCheck : t.copyProofLink
        )
      ),
      el("div", { className: "action-stack" }, ...actionStackChildren),
      proofDrawer
    );

    drawSettledOgCanvas(canvas, spec.og);
  }

  function renderDignityState() {
    const t = tr();
    const shareByTier = {
      pizza: getActiveTier1Amount(),
      tanda: "$200.00",
      family: "$1,500.00",
      firm: fmtUsd(state.firm.totalUsd)
    };
    const isLiveAmount = state.tier === "pizza" && isTier1Live();
    const share = shareByTier[state.tier];
    livingCard.className = "living-card is-dignity";

    const actionBtn = state.refunded
      ? el(
          "button",
          {
            id: "exitDignityBtn",
            className: "cta-secondary",
            type: "button",
            onClick: () => {
              state.dignityTimeout = false;
              state.refunded = false;
              dignityToggle.setAttribute("aria-pressed", "false");
              render();
            }
          },
          t.dignityReturnBtn
        )
      : el(
          "button",
          {
            id: "pullRefundBtn",
            className: "cta-primary is-dignity",
            type: "button",
            onClick: () => {
              flashConfirm(() => {
                state.refunded = true;
              });
            }
          },
          t.dignityPullBtn(share)
        );

    livingCard.replaceChildren(
      el(
        "div",
        { className: "card-top" },
        el("span", { className: "eyebrow" }, t.dignityEyebrow),
        makeStatusReadout(state.refunded ? t.dignityPulled : t.dignityReady, "is-dignity")
      ),
      el(
        "div",
        { className: "hero-amount-block" },
        el("h1", { className: "card-title" }, state.refunded ? t.dignityTitleDone : t.dignityTitleWait),
        el("div", { className: "origin-badge-row" }, makeOriginBadge(isLiveAmount)),
        el(
          "p",
          { className: "card-subtitle" },
          state.refunded ? t.dignitySubDone(share) : t.dignitySubWait(share)
        )
      ),
      el(
        "div",
        { className: "info-panel" },
        makeInfoRow(t.dignityProtected, share),
        makeInfoRow(t.dignitySourceK, isLiveAmount ? liveAttributionText() : t.previewBadge, {
          valClass: isLiveAmount ? "is-live-val" : "is-preview-val"
        }),
        makeInfoRow(t.dignityExit, t.dignityExitVal),
        makeInfoRow(t.dignityHold, t.dignityHoldVal)
      ),
      el("div", { className: "action-stack" }, actionBtn)
    );
  }

  function renderPizza() {
    const t = tr();
    const isLiveFeed = isTier1Live();
    const paidCount = state.pizza.seats.filter((s) => s.paid).length;
    const activeAmount = getActiveTier1Amount();
    const totalFmt = fmtUsd(state.pizza.totalUsd);
    const displayTitle = state.pizza.customParsed
      ? state.pizza.title
      : isLiveFeed
        ? t.pizzaTitleLive
        : t.pizzaTitlePreview;

    if (state.pizza.settled) {
      const ogLine1 = isLiveFeed
        ? t.ogPizzaLive1
        : t.ogPizzaPrev1(displayTitle, state.pizza.seatCount);
      const ogLine2 = isLiveFeed
        ? t.ogPizzaLive2(activeAmount)
        : t.ogPizzaPrev2(activeAmount);
      const ogSubline = isLiveFeed && state.live.statusOk
        ? t.ogPizzaLiveSub(fmtInt(state.live.blockNumber), fmtInt(state.live.billsResolved), fmtInt(state.live.billsIndexed))
        : t.ogPizzaPrevSub;

      renderSettledStudio({
        og: {
          badge: t.settledBadgeCanvas,
          line1: ogLine1,
          line2: ogLine2,
          subline: ogSubline
        },
        feeLabel: t.fee12Label,
        glassPipeContext: t.glassCtxPizza,
        downloadName: "tandabill-settled-1200x630.png",
        claimerRow: isLiveFeed
          ? `@maya (${t.pizzaVerifiedOrg.toLowerCase()}) · ${activeAmount}`
          : `@maya (${t.pizzaVerifiedOrg.toLowerCase()}) · ${totalFmt} (${t.previewBadgeShort.toLowerCase()})`,
        confirmRow: isLiveFeed && state.live.statusOk
          ? t.pizzaSettledCount(fmtInt(state.live.billsResolved), fmtInt(state.live.billsIndexed))
          : t.pizzaPaidCount(state.pizza.seatCount, state.pizza.seatCount),
        approvalRow: t.approvalExact5m,
        resetLabel: t.backActiveSplit,
        onReset: () => {
          state.pizza.settled = false;
          state.pizza.proofOpen = false;
          state.pizza.copied = false;
          if (state.pizza.seats.length > 0) {
            state.pizza.seats[state.pizza.seats.length - 1].paid = false;
          }
          render();
        }
      });
      return;
    }

    livingCard.className = "living-card";

    const seatItems = state.pizza.seats.map((seat) => {
      const cls = seat.paid ? "seat-item is-paid" : seat.isYou ? "seat-item is-you" : "seat-item";
      const statusText = seat.paid ? t.seatPaid : seat.isYou ? t.seatYou : t.seatPending;
      return el(
        "div",
        { className: cls, "data-seat": seat.id },
        el("span", { className: "seat-name" }, seat.handle),
        el("span", { className: "seat-state" }, statusText)
      );
    });

    const originText = isLiveFeed
      ? liveAttributionText()
      : state.pizza.customParsed
        ? t.pizzaShareCustom(state.pizza.seatCount)
        : t.previewBadge;

    const triggerPizzaPay = () => {
      openPermitSheet({
        ruleText: t.permitRulePizza(activeAmount, displayTitle, isLiveFeed),
        originText,
        amountText: activeAmount,
        claimerText: `@maya (${t.pizzaVerifiedOrg.toLowerCase()})`,
        ctaLabel: t.payVerb(activeAmount),
        onConfirm: () => {
          state.pizza.seats.forEach((s) => {
            s.paid = true;
          });
          state.pizza.settled = true;
        }
      });
    };

    const eyebrowText = state.pizza.customParsed
      ? t.pizzaEyebrowCustom
      : isLiveFeed
        ? t.pizzaEyebrowLive
        : t.pizzaEyebrowPreview;

    const statusText = state.pizza.customParsed
      ? t.pizzaPaidCount(paidCount, state.pizza.seatCount)
      : state.live.statusOk
        ? t.pizzaSettledCount(fmtInt(state.live.billsResolved), fmtInt(state.live.billsIndexed))
        : t.pizzaStatusPreview;

    const statusMod = !state.pizza.customParsed && state.live.statusOk ? "is-settled" : "";

    const detailRows = [];
    if (state.pizza.customParsed) {
      detailRows.push(makeInfoRow(t.pizzaBreakdownLabel, t.pizzaBreakdownCustom(totalFmt, state.pizza.seatCount), { valClass: "is-preview-val" }));
    } else if (isLiveFeed) {
      detailRows.push(makeInfoRow(t.pizzaSourceLabel, t.pizzaSourceLive(activeAmount, state.live.latestVia || "chain"), { valClass: "is-live-val" }));
      if (state.live.statusOk) {
        detailRows.push(makeInfoRow(t.blockLabel, `#${fmtInt(state.live.blockNumber)}`, { valClass: "is-live-val" }));
        detailRows.push(makeInfoRow(t.pizzaBillsLabel, t.liveStripCounts(fmtInt(state.live.billsIndexed), fmtInt(state.live.billsResolved)), { valClass: "is-live-val" }));
      }
      detailRows.push(makeInfoRow(t.pizzaRosterLabel, t.pizzaRosterVal, { valClass: "is-preview-val" }));
    } else {
      detailRows.push(makeInfoRow(t.pizzaSourceLabel, t.pizzaSourceFallback, { valClass: "is-preview-val" }));
      detailRows.push(makeInfoRow(t.pizzaRosterLabel, t.pizzaRosterVal, { valClass: "is-preview-val" }));
    }
    detailRows.push(
      makeInfoRow(t.rescueLabel, t.rescueValue),
      makeInfoRow(t.holdLabel, t.holdValue),
      makeInfoRow(t.pizzaPaybackLabel, t.pizzaPaybackVal)
    );

    livingCard.replaceChildren(
      el(
        "div",
        { className: "card-top" },
        el("span", { className: "eyebrow" }, eyebrowText),
        makeStatusReadout(statusText, statusMod)
      ),
      el(
        "div",
        { className: "hero-amount-block" },
        el("span", { className: "card-title" }, displayTitle),
        el(
          "div",
          { className: "hero-figure-row" },
          el("h1", { className: "hero-figure" }, activeAmount)
        ),
        el(
          "div",
          { className: "origin-badge-row" },
          makeOriginBadge(isLiveFeed, originText)
        ),
        el(
          "div",
          { className: "counterparty-line" },
          el("span", {}, t.pizzaPaidTo),
          el("span", { className: "counterparty-name" }, "@maya"),
          makeCounterpartyProof(t.pizzaVerifiedOrg)
        )
      ),
      el(
        "div",
        { className: "seat-ledger-wrap", "aria-label": t.seatLedgerHead },
        el("div", { className: "seat-ledger-head" }, el("span", {}, t.seatLedgerHead)),
        el("div", { className: "seat-grid" }, ...seatItems)
      ),
      el(
        "div",
        { className: "action-stack" },
        el(
          "button",
          {
            id: "payPizzaBtn",
            className: "cta-primary",
            type: "button",
            onClick: triggerPizzaPay
          },
          t.payVerb(activeAmount)
        )
      ),
      makeDisclosure(
        isLiveFeed ? t.pizzaDetailsLive : t.pizzaDetailsPreview,
        {
          id: "tier1Drawer",
          open: state.pizza.drawerOpen,
          onToggle: (e) => {
            state.pizza.drawerOpen = e.currentTarget.open;
          }
        },
        el("div", { className: "info-panel" }, ...detailRows),
        el(
          "button",
          {
            id: "previewStrangerBtn",
            className: "cta-secondary",
            type: "button",
            onClick: () => openStrangerSheet(`@maya (${t.pizzaVerifiedOrg.toLowerCase()})`, activeAmount, originText, triggerPizzaPay)
          },
          t.previewGuestBtn
        )
      )
    );
  }

  function renderTanda() {
    const t = tr();
    if (state.tanda.confirmed) {
      renderSettledStudio({
        og: {
          badge: t.settledBadgeCanvas,
          line1: t.ogTanda1,
          line2: t.ogTanda2,
          subline: t.ogTandaSub
        },
        feeLabel: t.fee12Label,
        glassPipeContext: t.glassCtxTanda,
        downloadName: "tandabill-tanda-round3-1200x630.png",
        claimerRow: t.tandaPayoutV,
        confirmRow: t.tandaGlanceTrust,
        approvalRow: t.approvalVouch,
        resetLabel: t.tandaResetBtn,
        onReset: () => {
          state.tanda.confirmed = false;
          state.tanda.proofOpen = false;
          state.tanda.copied = false;
          render();
        }
      });
      return;
    }

    livingCard.className = "living-card";
    livingCard.replaceChildren(
      el(
        "div",
        { className: "card-top" },
        el("span", { className: "eyebrow" }, t.tandaEyebrow),
        makeStatusReadout(t.tandaRoundStatus)
      ),
      el(
        "div",
        { className: "hero-amount-block" },
        el("span", { className: "card-title" }, t.tandaTitle),
        el(
          "div",
          { className: "hero-figure-row" },
          el("h1", { className: "hero-figure" }, "$200.00")
        ),
        el(
          "div",
          { className: "origin-badge-row" },
          makeOriginBadge(false)
        ),
        el(
          "div",
          { className: "counterparty-line" },
          el("span", {}, t.tandaRecipient),
          el("span", { className: "counterparty-name" }, "@rosa"),
          makeCounterpartyProof(t.tandaVerifiedMember)
        )
      ),
      el(
        "div",
        { className: "trust-list" },
        el("span", { className: "trust-item is-green" }, t.tandaGlanceTrust)
      ),
      el(
        "div",
        { className: "action-stack" },
        el(
          "button",
          {
            id: "confirmTandaBtn",
            className: "cta-primary",
            type: "button",
            onClick: () => {
              openPermitSheet({
                ruleText: t.permitRuleTanda,
                originText: t.previewBadge,
                amountText: "$200.00",
                claimerText: `@rosa (${t.tandaVerifiedMember.toLowerCase()})`,
                ctaLabel: t.payVerb("$200.00"),
                onConfirm: () => {
                  state.tanda.confirmed = true;
                }
              });
            }
          },
          t.tandaPayBtn
        )
      ),
      makeDisclosure(
        t.tandaDetailsBtn,
        {
          id: "tandaDrawer",
          open: state.tanda.drawerOpen,
          onToggle: (e) => {
            state.tanda.drawerOpen = e.currentTarget.open;
          }
        },
        el(
          "div",
          { className: "info-panel" },
          makeInfoRow(t.tandaPayoutK, t.tandaPayoutV, { valClass: "is-preview-val" }),
          makeInfoRow(t.tandaCollatK, t.tandaCollatV, { valClass: "is-preview-val" }),
          makeInfoRow(t.tandaMemberCheckK, t.tandaTrust1),
          makeInfoRow(t.tandaVouchK, t.tandaTrust2),
          makeInfoRow(t.rescueLabel, t.rescueValue),
          makeInfoRow(t.holdLabel, t.holdValue)
        ),
        el("p", { className: "money-rule-note" }, t.tandaNote)
      )
    );
  }

  function renderFamily() {
    const t = tr();
    if (state.family.released) {
      renderSettledStudio({
        og: {
          badge: t.settledBadgeCanvas,
          line1: t.ogFamily1,
          line2: t.ogFamily2,
          subline: t.ogFamilySub
        },
        feeLabel: t.fee12Label,
        glassPipeContext: t.glassCtxFamily,
        downloadName: "tandabill-family-release-1200x630.png",
        claimerRow: `${t.familyWalletName} (${t.previewBadgeShort.toLowerCase()})`,
        confirmRow: t.familyStatus(2, 2),
        approvalRow: t.approvalFamily,
        resetLabel: t.familyResetBtn,
        onReset: () => {
          state.family.confirmedCount = 1;
          state.family.released = false;
          state.family.proofOpen = false;
          state.family.copied = false;
          render();
        }
      });
      return;
    }

    livingCard.className = "living-card";
    livingCard.replaceChildren(
      el(
        "div",
        { className: "card-top" },
        el("span", { className: "eyebrow" }, t.familyEyebrow),
        makeStatusReadout(t.familyStatus(state.family.confirmedCount, state.family.requiredCount))
      ),
      el(
        "div",
        { className: "hero-amount-block" },
        el("span", { className: "card-title" }, t.familyTitle),
        el(
          "div",
          { className: "hero-figure-row" },
          el("h1", { className: "hero-figure" }, "$1,500.00")
        ),
        el(
          "div",
          { className: "origin-badge-row" },
          makeOriginBadge(false)
        ),
        el(
          "div",
          { className: "counterparty-line" },
          el("span", {}, t.familyDest),
          el("span", { className: "counterparty-name" }, t.familyWalletName),
          makeCounterpartyProof(t.familyVerifiedWallet)
        )
      ),
      el(
        "div",
        { className: "guardian-prompt" },
        el("p", {}, t.familyCheckBody)
      ),
      el(
        "div",
        { className: "action-stack" },
        el(
          "button",
          {
            id: "confirmFamilyBtn",
            className: "cta-primary",
            type: "button",
            onClick: () => {
              flashConfirm(() => {
                state.family.confirmedCount = 2;
                state.family.released = true;
              });
            }
          },
          t.familyConfirmBtn
        )
      ),
      makeDisclosure(
        t.familyDetailsBtn,
        {
          id: "familyDrawer",
          open: state.family.drawerOpen,
          onToggle: (e) => {
            state.family.drawerOpen = e.currentTarget.open;
          }
        },
        el(
          "div",
          { className: "info-panel" },
          makeInfoRow(t.familyBackupsK, t.familyBackupsV),
          makeInfoRow(t.familyTimerK, t.familyTimerV),
          makeInfoRow(t.rescueLabel, t.rescueValue),
          makeInfoRow(t.holdLabel, t.holdValue)
        ),
        el("p", { className: "money-rule-note" }, t.familyNote)
      )
    );
  }

  function renderFirm() {
    const t = tr();
    const firmFmt = fmtUsd(state.firm.totalUsd);
    const invLabel = getFirmInvoiceLabel();

    if (state.firm.settled) {
      renderSettledStudio({
        og: {
          badge: t.settledBadgeCanvas,
          line1: t.ogFirm1(invLabel),
          line2: t.ogFirm2(firmFmt),
          subline: t.ogFirmSub(state.firm.approversSigned, state.firm.approversRequired)
        },
        feeLabel: t.fee5Label,
        glassPipeContext: t.glassCtxFirm,
        downloadName: "tandabill-milestone-1200x630.png",
        claimerRow: `${state.firm.contractor} (${firmFmt} · ${t.previewBadgeShort.toLowerCase()})`,
        confirmRow: t.firmReleaseRuleV,
        approvalRow: t.approvalFirm(invLabel),
        extraButton: el(
          "button",
          {
            id: "openAuditSettledBtn",
            className: "cta-secondary",
            type: "button",
            onClick: openAuditModal
          },
          t.firmAuditBtn
        ),
        resetLabel: t.firmResetBtn,
        onReset: () => {
          state.firm.settled = false;
          state.firm.proofOpen = false;
          state.firm.copied = false;
          render();
        }
      });
      return;
    }

    const telemetryVal = state.live.statusOk ? liveAttributionText() : t.firmTelemetryOffline;
    const telemetryCls = state.live.statusOk ? "is-live-val" : "is-preview-val";

    livingCard.className = "living-card";
    livingCard.replaceChildren(
      el(
        "div",
        { className: "card-top" },
        el("span", { className: "eyebrow" }, t.firmEyebrow),
        makeStatusReadout(t.firmStatus)
      ),
      el(
        "div",
        { className: "readiness-banner", role: "status" },
        el("span", { className: "readiness-dot", "aria-hidden": "true" }),
        el(
          "div",
          { className: "readiness-content" },
          el("span", { className: "readiness-headline" }, t.firmReadiness(state.firm.approversSigned, state.firm.approversRequired)),
          el(
            "div",
            { className: "readiness-signers" },
            el("span", { className: "signer-chip" }, t.firmApprover1Val),
            el("span", { className: "signer-chip" }, t.firmApprover2Val)
          )
        )
      ),
      el(
        "div",
        { className: "hero-amount-block" },
        el(
          "div",
          { className: "hero-figure-row" },
          el("h1", { className: "hero-figure" }, firmFmt)
        ),
        el(
          "div",
          { className: "origin-badge-row" },
          makeOriginBadge(false)
        ),
        el("span", { className: "card-subtitle" }, t.firmSub)
      ),
      el(
        "div",
        { className: "vendor-claim-panel" },
        el(
          "div",
          { className: "vendor-claim-head" },
          el("span", { className: "claim-label" }, t.firmRecipient),
          el(
            "div",
            { className: "vendor-claim-row" },
            el("span", { className: "vendor-name" }, state.firm.contractor),
            makeCounterpartyProof(t.firmVerifiedVendor)
          )
        ),
        el(
          "div",
          { className: "invoice-ref-row" },
          el(
            "div",
            { className: "invoice-meta" },
            el("span", { className: "invoice-code" }, invLabel),
            el("span", { className: "invoice-note" }, t.firmInvoiceMatched)
          ),
          el(
            "button",
            {
              id: "invoiceRefBtn",
              className: "invoice-ref-btn",
              type: "button",
              onClick: openAuditModal
            },
            t.firmViewInvoice
          )
        )
      ),
      el(
        "div",
        { className: "action-stack" },
        el(
          "button",
          {
            id: "releaseFirmBtn",
            className: "cta-primary",
            type: "button",
            onClick: () => {
              openPermitSheet({
                ruleText: t.permitRuleFirm(firmFmt, state.firm.contractor, invLabel),
                originText: t.previewBadge,
                amountText: firmFmt,
                claimerText: `${state.firm.contractor} (${t.firmVerifiedVendor.toLowerCase()})`,
                ctaLabel: t.firmReleaseBtn(firmFmt),
                onConfirm: () => {
                  state.firm.settled = true;
                }
              });
            }
          },
          t.firmReleaseBtn(firmFmt)
        )
      ),
      makeDisclosure(
        t.firmDetailsBtn,
        {
          id: "treasuryDrawer",
          summaryId: "treasuryDrawerSummary",
          open: state.firm.drawerOpen,
          onToggle: (e) => {
            state.firm.drawerOpen = e.currentTarget.open;
          }
        },
        el(
          "div",
          { className: "info-panel" },
          makeInfoRow(t.firmAmountSourceK, t.firmAmountSourceV(firmFmt), { valClass: "is-preview-val" }),
          makeInfoRow(t.firmTelemetryK, telemetryVal, { valClass: telemetryCls, stacked: true }),
          makeInfoRow(t.firmReleaseRuleK, t.firmReleaseRuleV, { stacked: true }),
          makeInfoRow(t.firmApprover1, t.firmApprover1Val),
          makeInfoRow(t.firmApprover2, t.firmApprover2Val),
          makeInfoRow(t.firmSafeguardK, t.firmSafeguardV),
          makeInfoRow(t.firmHoldK, t.firmHoldV)
        ),
        el(
          "button",
          {
            id: "firmGlassPipeBtn",
            className: "glass-pipe-btn",
            type: "button",
            onClick: () => openGlassPipeSheet(t.fee5Label, t.glassCtxFirm)
          },
          el(
            "span",
            { className: "glass-pipe-left" },
            el("span", { className: "glass-pipe-dot", "aria-hidden": "true" }),
            el("span", {}, t.firmGlassLine)
          ),
          el("span", { className: "glass-pipe-chevron", "aria-hidden": "true" }, t.detailsArrow)
        ),
        el(
          "button",
          {
            id: "openAuditBtn",
            className: "cta-secondary",
            type: "button",
            onClick: openAuditModal
          },
          t.firmAuditBtn
        )
      )
    );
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

  if (langToggle) {
    langToggle.addEventListener("click", () => {
      const idx = LANG_ORDER.indexOf(state.lang);
      state.lang = LANG_ORDER[(idx + 1) % LANG_ORDER.length];
      applyStaticLocale();
      render();
      if (!auditBackdrop.hidden) renderAuditPreview();
    });
  }

  strangerPayBtn.addEventListener("click", () => {
    const fn = state.pendingStrangerPermit;
    closeStrangerSheet();
    if (fn) fn();
  });
  closeStrangerBtn.addEventListener("click", closeStrangerSheet);
  cancelStrangerBtn.addEventListener("click", closeStrangerSheet);
  strangerBackdrop.addEventListener("click", (e) => {
    if (e.target === strangerBackdrop) closeStrangerSheet();
  });

  closeGlassPipeBtn.addEventListener("click", closeGlassPipeSheet);
  doneGlassPipeBtn.addEventListener("click", closeGlassPipeSheet);
  glassPipeBackdrop.addEventListener("click", (e) => {
    if (e.target === glassPipeBackdrop) closeGlassPipeSheet();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if (!permitBackdrop.hidden) closePermitSheet();
    else if (!auditBackdrop.hidden) closeAuditModal();
    else if (!strangerBackdrop.hidden) closeStrangerSheet();
    else if (!glassPipeBackdrop.hidden) closeGlassPipeSheet();
  });

  // Optional URL query-param bootstrap (?lang=en|es|pt|id&tier=pizza|tanda|family|firm&drawer=open&offline=1)
  try {
    const params = new URLSearchParams(window.location.search);
    const qLang = params.get("lang");
    if (qLang && LANG_ORDER.includes(qLang)) {
      state.lang = qLang;
    }
    if (params.get("drawer") === "open") {
      state.firm.drawerOpen = true;
      state.pizza.drawerOpen = true;
    }
    const qTier = params.get("tier");
    if (qTier && ["pizza", "tanda", "family", "firm"].includes(qTier)) {
      applyStaticLocale();
      setTier(qTier);
      hydrateLiveReadModel();
      return;
    }
  } catch (_) {
    // Ignore URL parsing issues on restricted environments
  }

  applyStaticLocale();
  render();
  hydrateLiveReadModel();
})();
