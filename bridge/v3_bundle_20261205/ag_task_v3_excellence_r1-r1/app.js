(() => {
  const LANG_ORDER = ["en", "es", "pt", "id"];

  const I18N = {
    en: {
      code: "EN",
      timeoutToggle: "72h Timeout",
      intentPlaceholder: "Describe a split or invoice",
      adaptBtn: "Adapt",
      tabPizza: "Pizza\u00A0$64",
      tabTanda: "Tanda\u00A0$200",
      tabFamily: "Family\u00A0$1.5k",
      tabFirm: "Work\u00A0$15k",
      settledEyebrow: "SETTLED RECEIPT",
      settledStatus: "Settled · 200ms",
      glassPipeLine: (fee) => `${fee} goes to shared community payback`,
      detailsArrow: "Details →",
      downloadReceipt: "Download Receipt",
      copyProofLink: "Copy Proof Link",
      copiedCheck: "Copied ✓",
      viewProof: "View Settlement Proof",
      hideProof: "Hide Settlement Proof",
      openPublicProofs: "Open Public Proofs ↗",
      netLabel: "Network",
      paidToLabel: "Paid to",
      confirmsLabel: "Confirmations",
      ruleLabel: "Approval rule",
      rescueLabel: "Self-rescue",
      rescueValue: "72h timeout pull-back guarantee",
      dignityEyebrow: "72-HOUR SELF-RESCUE",
      dignityPulled: "Pulled back",
      dignityReady: "Ready to pull",
      dignityTitleDone: "Full share returned.",
      dignityTitleWait: "72h hold window ended.",
      dignitySubDone: (s) => `Your ${s} landed back in your wallet — zero support tickets, zero deductions.`,
      dignitySubWait: (s) => `Your full share (${s}) is untouched and ready to pull back in 1 tap.`,
      dignityProtected: "Protected balance",
      dignityExit: "Exit condition",
      dignityExitVal: "72h timeout reached",
      dignityPath: "Recovery path",
      dignityPathVal: "Direct 1-tap self-refund",
      dignityPullBtn: (s) => `Pull back 100% (${s})`,
      dignityReturnBtn: "Return to live view",
      pizzaEyebrowCustom: "SHARED BILL",
      pizzaEyebrow: "DINNER SPLIT",
      pizzaPaidCount: (p, t) => `${p} of ${t} paid`,
      pizzaTitleDefault: "Pizza Night",
      pizzaShareTag: (n) => `Your 1/${n} share`,
      pizzaPaidTo: "Paid to ",
      pizzaVerifiedOrg: "Verified organizer",
      seatPaid: "Paid ✓",
      seatYou: "You · due",
      seatPending: "Pending",
      payVerb: (amt) => `Pay ${amt}`,
      pizzaDetailsBtn: "Receipt & split details",
      pizzaBreakdownLabel: "Receipt breakdown",
      pizzaBreakdownDefault: (tot) => `${tot} dinner bill split evenly 4 ways (includes shared table apps).`,
      pizzaBreakdownCustom: (tot, n) => `${tot} total split evenly ${n} ways.`,
      pizzaRescueLabel: "72h self-rescue",
      pizzaRescueVal: "Pull back 100% in 1 tap if stalled",
      pizzaPaybackLabel: "Community payback",
      pizzaPaybackVal: "12¢ flat fee (never self-paid)",
      previewGuestBtn: "Preview guest link",
      backActiveSplit: "Back to active split",
      tandaEyebrow: "WEEKLY CIRCLE",
      tandaRoundStatus: "Round 3 of 8",
      tandaTitle: "8-Person Weekly Circle",
      tandaShareTag: "Weekly share",
      tandaRecipient: "Paid to ",
      tandaVerifiedMember: "Verified member",
      tandaGlanceTrust: "8 verified members · No deposit needed",
      tandaTrust1: "World ID verified · 14 mo tenure",
      tandaTrust2: "Social Vouch active: @elena vouched for @mateo",
      tandaMemberCheckK: "Member check",
      tandaVouchK: "Social Vouch",
      tandaPayoutK: "Round 3 payout",
      tandaPayoutV: "$1,600.00 to @rosa",
      tandaCollatK: "Deposit required",
      tandaCollatV: "$0 (Social Vouch active)",
      tandaPayBtn: "Pay $200.00",
      tandaDetailsBtn: "Circle rules & details",
      tandaNote: "Quiet community accountability — no social pressure, no public rankings. If a round stalls past 72h, every member pulls back 100% in 1 tap.",
      tandaResetBtn: "Reset round preview",
      familyEyebrow: "FAMILY SAFETY NET",
      familyStatus: (c, r) => `${c} of ${r} backups signed`,
      familyTitle: "Trusted Backups",
      familyShareTag: "Family release",
      familyDest: "Paid to ",
      familyVerifiedWallet: "Verified wallet",
      familyCheckBody: "Mom already signed. Tap Confirm only if you spoke to Daniel directly.",
      familyBackupsK: "Trusted Backups",
      familyBackupsV: "Daniel, Mom (signed), You",
      familyTimerK: "30-day Check-In Timer",
      familyTimerV: "Next quiet check-in: 24 days",
      familyConfirmBtn: "Confirm — I spoke to Daniel",
      familyDetailsBtn: "Backup rules & details",
      familyNote: "If Daniel cancels or backup checks stall past 72h, funds stay untouched and pull back in 1 tap.",
      familyResetBtn: "Reset family request",
      firmEyebrow: "CONTRACTOR MILESTONE",
      firmStatus: "Q4 Budget",
      firmReadiness: (s, r) => `${s} of ${r} approvers signed — Ready to release`,
      firmSub: "Studio Build · Milestone 2",
      firmRecipient: "Recipient",
      firmVerifiedVendor: "Verified vendor",
      firmInvoiceMatched: "Matched & within Q4 limit",
      firmViewInvoice: "View invoice ↗",
      firmGlassLine: "$5 flat fee funds community payback",
      firmReleaseBtn: (amt) => `Release ${amt}`,
      firmAuditBtn: "Audit Packet (PDF · CSV · JSON)",
      firmDetailsBtn: "Signers & treasury details",
      firmApprover1: "Approver 1",
      firmApprover1Val: "Elena R. (Ops) · Signed",
      firmApprover2: "Approver 2",
      firmApprover2Val: "Marcus T. (Finance) · Signed",
      firmSafeguardK: "72h safeguard",
      firmSafeguardV: "Treasury pulls back 100% in 1 tap if unclaimed",
      firmResetBtn: "Reset milestone preview",
      permitTitle: "Review before paying",
      permitCancel: "Cancel",
      strangerCancel: "Back to split",
      doneBtn: "Done"
    },
    es: {
      code: "ES",
      timeoutToggle: "Límite 72h",
      intentPlaceholder: "Describe un gasto o factura",
      adaptBtn: "Adaptar",
      tabPizza: "Pizza\u00A0$64",
      tabTanda: "Tanda\u00A0$200",
      tabFamily: "Familia\u00A0$1.5k",
      tabFirm: "Obra\u00A0$15k",
      settledEyebrow: "RECIBO LIQUIDADO",
      settledStatus: "Liquidado · 200ms",
      glassPipeLine: (fee) => `${fee} aporta al fondo comunitario compartido`,
      detailsArrow: "Detalles →",
      downloadReceipt: "Descargar recibo",
      copyProofLink: "Copiar enlace",
      copiedCheck: "Copiado ✓",
      viewProof: "Ver prueba de liquidación",
      hideProof: "Ocultar prueba de liquidación",
      openPublicProofs: "Abrir pruebas públicas ↗",
      netLabel: "Red",
      paidToLabel: "Pagado a",
      confirmsLabel: "Confirmaciones",
      ruleLabel: "Regla de aprobación",
      rescueLabel: "Autorescate",
      rescueValue: "Garantía de retiro a las 72h",
      dignityEyebrow: "AUTORESCATE DE 72 HORAS",
      dignityPulled: "Devuelto",
      dignityReady: "Listo para retirar",
      dignityTitleDone: "Tu parte completa volvió.",
      dignityTitleWait: "Ventana de 72h finalizada.",
      dignitySubDone: (s) => `Tus ${s} regresaron a tu billetera — sin soporte ni descuentos.`,
      dignitySubWait: (s) => `Tu parte (${s}) está intacta y lista para retirarse en 1 toque.`,
      dignityProtected: "Saldo protegido",
      dignityExit: "Condición de salida",
      dignityExitVal: "Límite de 72h cumplido",
      dignityPath: "Ruta de recuperación",
      dignityPathVal: "Reembolso directo en 1 toque",
      dignityPullBtn: (s) => `Retirar 100% (${s})`,
      dignityReturnBtn: "Volver a la vista activa",
      pizzaEyebrowCustom: "CUENTA COMPARTIDA",
      pizzaEyebrow: "DIVISIÓN DE CENA",
      pizzaPaidCount: (p, t) => `${p} de ${t} pagaron`,
      pizzaTitleDefault: "Noche de Pizza",
      pizzaShareTag: (n) => `Tu parte 1/${n}`,
      pizzaPaidTo: "Pagado a ",
      pizzaVerifiedOrg: "Organizadora verificada",
      seatPaid: "Pagado ✓",
      seatYou: "Tú · falta",
      seatPending: "Pendiente",
      payVerb: (amt) => `Pagar ${amt}`,
      pizzaDetailsBtn: "Detalles del recibo",
      pizzaBreakdownLabel: "Desglose",
      pizzaBreakdownDefault: (tot) => `Cuenta de ${tot} dividida en 4 partes iguales (incluye entradas).`,
      pizzaBreakdownCustom: (tot, n) => `Total de ${tot} dividido en ${n} partes iguales.`,
      pizzaRescueLabel: "Autorescate 72h",
      pizzaRescueVal: "Retira el 100% en 1 toque si se detiene",
      pizzaPaybackLabel: "Retorno comunitario",
      pizzaPaybackVal: "Tarifa fija de 12¢ (nunca autopagada)",
      previewGuestBtn: "Vista previa para invitados",
      backActiveSplit: "Volver al gasto activo",
      tandaEyebrow: "CÍRCULO SEMANAL",
      tandaRoundStatus: "Ronda 3 de 8",
      tandaTitle: "Círculo Semanal de 8",
      tandaShareTag: "Cuota semanal",
      tandaRecipient: "Pagado a ",
      tandaVerifiedMember: "Miembro verificado",
      tandaGlanceTrust: "8 miembros verificados · Sin depósito",
      tandaTrust1: "World ID verificado · 14 meses activo",
      tandaTrust2: "Aval social activo: @elena avaló a @mateo",
      tandaMemberCheckK: "Verificación",
      tandaVouchK: "Aval social",
      tandaPayoutK: "Pago Ronda 3",
      tandaPayoutV: "$1,600.00 para @rosa",
      tandaCollatK: "Depósito requerido",
      tandaCollatV: "$0 (Aval social activo)",
      tandaPayBtn: "Pagar $200.00",
      tandaDetailsBtn: "Reglas y detalles del círculo",
      tandaNote: "Confianza comunitaria tranquila — sin presión social ni rankings públicos. Si se detiene 72h, todos retiran el 100% en 1 toque.",
      tandaResetBtn: "Reiniciar ronda",
      familyEyebrow: "RESPALDO FAMILIAR",
      familyStatus: (c, r) => `${c} de ${r} respaldos firmaron`,
      familyTitle: "Respaldos de Confianza",
      familyShareTag: "Envío familiar",
      familyDest: "Pagado a ",
      familyVerifiedWallet: "Billetera verificada",
      familyCheckBody: "Mamá ya firmó. Confirma solo si hablaste directamente con Daniel.",
      familyBackupsK: "Respaldos",
      familyBackupsV: "Daniel, Mamá (firmó), Tú",
      familyTimerK: "Aviso de 30 días",
      familyTimerV: "Próximo aviso tranquilo: 24 días",
      familyConfirmBtn: "Confirmar — hablé con Daniel",
      familyDetailsBtn: "Reglas y detalles de respaldo",
      familyNote: "Si Daniel cancela o se detiene más de 72h, los fondos siguen intactos y se recuperan en 1 toque.",
      familyResetBtn: "Reiniciar solicitud familiar",
      firmEyebrow: "HITO DE CONTRATISTA",
      firmStatus: "Presupuesto Q4",
      firmReadiness: (s, r) => `${s} de ${r} aprobadores firmaron — Listo para liberar`,
      firmSub: "Construcción Estudio · Hito 2",
      firmRecipient: "Destinatario",
      firmVerifiedVendor: "Proveedor verificado",
      firmInvoiceMatched: "Verificada dentro del límite Q4",
      firmViewInvoice: "Ver factura ↗",
      firmGlassLine: "Tarifa fija de $5 aporta al fondo comunitario",
      firmReleaseBtn: (amt) => `Liberar ${amt}`,
      firmAuditBtn: "Paquete de auditoría (PDF · CSV · JSON)",
      firmDetailsBtn: "Firmantes y detalles de tesorería",
      firmApprover1: "Aprobador 1",
      firmApprover1Val: "Elena R. (Ops) · Firmó",
      firmApprover2: "Aprobador 2",
      firmApprover2Val: "Marcus T. (Finanzas) · Firmó",
      firmSafeguardK: "Resguardo 72h",
      firmSafeguardV: "Tesorería recupera 100% en 1 toque si no se reclama",
      firmResetBtn: "Reiniciar hito",
      permitTitle: "Revisar antes de pagar",
      permitCancel: "Cancelar",
      strangerCancel: "Volver a la cuenta",
      doneBtn: "Listo"
    },
    pt: {
      code: "PT",
      timeoutToggle: "Prazo 72h",
      intentPlaceholder: "Descreva uma conta ou fatura",
      adaptBtn: "Adaptar",
      tabPizza: "Pizza\u00A0$64",
      tabTanda: "Roda\u00A0$200",
      tabFamily: "Família\u00A0$1.5k",
      tabFirm: "Obra\u00A0$15k",
      settledEyebrow: "RECIBO LIQUIDADO",
      settledStatus: "Liquidado · 200ms",
      glassPipeLine: (fee) => `${fee} vai para o fundo comunitário compartilhado`,
      detailsArrow: "Detalhes →",
      downloadReceipt: "Baixar recibo",
      copyProofLink: "Copiar link",
      copiedCheck: "Copiado ✓",
      viewProof: "Ver prova de liquidação",
      hideProof: "Ocultar prova de liquidação",
      openPublicProofs: "Abrir provas públicas ↗",
      netLabel: "Rede",
      paidToLabel: "Pago para",
      confirmsLabel: "Confirmações",
      ruleLabel: "Regra de aprovação",
      rescueLabel: "Autorresgate",
      rescueValue: "Garantia de retirada em 72h",
      dignityEyebrow: "AUTORRESGATE DE 72 HORAS",
      dignityPulled: "Devolvido",
      dignityReady: "Pronto para retirar",
      dignityTitleDone: "Valor integral devolvido.",
      dignityTitleWait: "Janela de 72h encerrada.",
      dignitySubDone: (s) => `Seus ${s} voltaram à sua carteira — sem chamados ou descontos.`,
      dignitySubWait: (s) => `Sua parte (${s}) está intacta e pronta para voltar em 1 toque.`,
      dignityProtected: "Saldo protegido",
      dignityExit: "Condição de saída",
      dignityExitVal: "Prazo de 72h atingido",
      dignityPath: "Via de recuperação",
      dignityPathVal: "Reembolso direto em 1 toque",
      dignityPullBtn: (s) => `Retirar 100% (${s})`,
      dignityReturnBtn: "Voltar à visualização",
      pizzaEyebrowCustom: "CONTA COMPARTILHADA",
      pizzaEyebrow: "DIVISÃO DE JANTAR",
      pizzaPaidCount: (p, t) => `${p} de ${t} pagaram`,
      pizzaTitleDefault: "Noite da Pizza",
      pizzaShareTag: (n) => `Sua parte 1/${n}`,
      pizzaPaidTo: "Pago para ",
      pizzaVerifiedOrg: "Organizadora verificada",
      seatPaid: "Pago ✓",
      seatYou: "Você · falta",
      seatPending: "Pendente",
      payVerb: (amt) => `Pagar ${amt}`,
      pizzaDetailsBtn: "Detalhes do recibo",
      pizzaBreakdownLabel: "Resumo",
      pizzaBreakdownDefault: (tot) => `Conta de ${tot} dividida igualmente em 4 (inclui entradas).`,
      pizzaBreakdownCustom: (tot, n) => `Total de ${tot} dividido em ${n} partes iguais.`,
      pizzaRescueLabel: "Autorresgate 72h",
      pizzaRescueVal: "Recupere 100% em 1 toque se travar",
      pizzaPaybackLabel: "Retorno comunitário",
      pizzaPaybackVal: "Taxa fixa de 12¢ (nunca autopaga)",
      previewGuestBtn: "Visualizar link de convidado",
      backActiveSplit: "Voltar à divisão ativa",
      tandaEyebrow: "RODA SEMANAL",
      tandaRoundStatus: "Rodada 3 de 8",
      tandaTitle: "Roda Semanal de 8 Pessoas",
      tandaShareTag: "Cota semanal",
      tandaRecipient: "Pago para ",
      tandaVerifiedMember: "Membro verificado",
      tandaGlanceTrust: "8 membros verificados · Sem caução",
      tandaTrust1: "World ID verificado · 14 meses",
      tandaTrust2: "Aval social ativo: @elena avalizou @mateo",
      tandaMemberCheckK: "Verificação",
      tandaVouchK: "Aval social",
      tandaPayoutK: "Repasse Rodada 3",
      tandaPayoutV: "$1,600.00 para @rosa",
      tandaCollatK: "Caução exigida",
      tandaCollatV: "$0 (Aval social ativo)",
      tandaPayBtn: "Pagar $200.00",
      tandaDetailsBtn: "Regras e detalhes da roda",
      tandaNote: "Confiança comunitária calma — sem pressão nem rankings públicos. Se travar após 72h, todos resgatam 100% em 1 toque.",
      tandaResetBtn: "Reiniciar rodada",
      familyEyebrow: "REDE DE APOIO FAMILIAR",
      familyStatus: (c, r) => `${c} de ${r} contatos assinaram`,
      familyTitle: "Contatos de Confiança",
      familyShareTag: "Liberação familiar",
      familyDest: "Pago para ",
      familyVerifiedWallet: "Carteira verificada",
      familyCheckBody: "Mãe já assinou. Confirme apenas se falou diretamente com Daniel.",
      familyBackupsK: "Contatos de confiança",
      familyBackupsV: "Daniel, Mãe (assinou), Você",
      familyTimerK: "Check-in de 30 dias",
      familyTimerV: "Próximo aviso calmo: 24 dias",
      familyConfirmBtn: "Confirmar — falei com Daniel",
      familyDetailsBtn: "Regras e detalhes de apoio",
      familyNote: "Se Daniel cancelar ou travar após 72h, o valor continua intacto e volta em 1 toque.",
      familyResetBtn: "Reiniciar pedido familiar",
      firmEyebrow: "MARCO DE CONTRATADA",
      firmStatus: "Orçamento Q4",
      firmReadiness: (s, r) => `${s} de ${r} aprovadores assinaram — Pronto para liberar`,
      firmSub: "Obra do Estúdio · Marco 2",
      firmRecipient: "Beneficiário",
      firmVerifiedVendor: "Fornecedor verificado",
      firmInvoiceMatched: "Conferida e dentro do limite Q4",
      firmViewInvoice: "Ver fatura ↗",
      firmGlassLine: "Taxa fixa de $5 vai para o retorno comunitário",
      firmReleaseBtn: (amt) => `Liberar ${amt}`,
      firmAuditBtn: "Pacote de auditoria (PDF · CSV · JSON)",
      firmDetailsBtn: "Aprovadores e detalhes",
      firmApprover1: "Aprovador 1",
      firmApprover1Val: "Elena R. (Ops) · Assinou",
      firmApprover2: "Aprovador 2",
      firmApprover2Val: "Marcus T. (Finanças) · Assinou",
      firmSafeguardK: "Proteção 72h",
      firmSafeguardV: "Tesouraria recolhe 100% em 1 toque se não sacado",
      firmResetBtn: "Reiniciar marco",
      permitTitle: "Revisar antes de pagar",
      permitCancel: "Cancelar",
      strangerCancel: "Voltar à divisão",
      doneBtn: "Concluído"
    },
    id: {
      code: "ID",
      timeoutToggle: "Batas 72j",
      intentPlaceholder: "Tulis patungan atau tagihan",
      adaptBtn: "Sesuaikan",
      tabPizza: "Pizza\u00A0$64",
      tabTanda: "Arisan\u00A0$200",
      tabFamily: "Keluarga\u00A0$1.5k",
      tabFirm: "Proyek\u00A0$15k",
      settledEyebrow: "BUKTI LUNAS",
      settledStatus: "Selesai · 200ms",
      glassPipeLine: (fee) => `${fee} masuk ke kas komunitas bersama`,
      detailsArrow: "Rincian →",
      downloadReceipt: "Unduh bukti",
      copyProofLink: "Salin tautan",
      copiedCheck: "Tersalin ✓",
      viewProof: "Lihat bukti penyelesaian",
      hideProof: "Tutup bukti penyelesaian",
      openPublicProofs: "Buka Bukti Publik ↗",
      netLabel: "Jaringan",
      paidToLabel: "Dibayar ke",
      confirmsLabel: "Konfirmasi",
      ruleLabel: "Aturan persetujuan",
      rescueLabel: "Penyelamatan mandiri",
      rescueValue: "Jaminan tarik kembali 72 jam",
      dignityEyebrow: "TARIK MANDIRI 72 JAM",
      dignityPulled: "Sudah ditarik",
      dignityReady: "Siap ditarik",
      dignityTitleDone: "Dana penuh kembali.",
      dignityTitleWait: "Masa tunggu 72 jam selesai.",
      dignitySubDone: (s) => `Bagian ${s} Anda kembali ke dompet — tanpa tiket bantuan atau potongan.`,
      dignitySubWait: (s) => `Bagian Anda (${s}) utuh dan siap ditarik kembali dalam 1 ketukan.`,
      dignityProtected: "Saldo terlindungi",
      dignityExit: "Syarat keluar",
      dignityExitVal: "Batas 72 jam tercapai",
      dignityPath: "Jalur pemulihan",
      dignityPathVal: "Pengembalian 1 ketukan langsung",
      dignityPullBtn: (s) => `Tarik 100% (${s})`,
      dignityReturnBtn: "Kembali ke tampilan aktif",
      pizzaEyebrowCustom: "TAGIHAN BERSAMA",
      pizzaEyebrow: "PATUNGAN MAKAN",
      pizzaPaidCount: (p, t) => `${p} dari ${t} bayar`,
      pizzaTitleDefault: "Malam Pizza",
      pizzaShareTag: (n) => `Bagianmu 1/${n}`,
      pizzaPaidTo: "Dibayar ke ",
      pizzaVerifiedOrg: "Penyelenggara terverifikasi",
      seatPaid: "Lunas ✓",
      seatYou: "Anda · belum",
      seatPending: "Menunggu",
      payVerb: (amt) => `Bayar ${amt}`,
      pizzaDetailsBtn: "Rincian tagihan",
      pizzaBreakdownLabel: "Rincian",
      pizzaBreakdownDefault: (tot) => `Tagihan ${tot} dibagi rata 4 orang (termasuk menu bersama).`,
      pizzaBreakdownCustom: (tot, n) => `Total ${tot} dibagi rata ${n} orang.`,
      pizzaRescueLabel: "Tarik mandiri 72j",
      pizzaRescueVal: "Tarik 100% dalam 1 ketukan jika macet",
      pizzaPaybackLabel: "Dana komunitas",
      pizzaPaybackVal: "Biaya tetap 12¢ (bukan bayar sendiri)",
      previewGuestBtn: "Pratinjau tautan tamu",
      backActiveSplit: "Kembali ke patungan aktif",
      tandaEyebrow: "ARISAN MINGGUAN",
      tandaRoundStatus: "Putaran 3 dari 8",
      tandaTitle: "Arisan Mingguan 8 Orang",
      tandaShareTag: "Iuran mingguan",
      tandaRecipient: "Dibayar ke ",
      tandaVerifiedMember: "Anggota terverifikasi",
      tandaGlanceTrust: "8 anggota terverifikasi · Tanpa deposit",
      tandaTrust1: "World ID terverifikasi · 14 bulan",
      tandaTrust2: "Penjaminan aktif: @elena menjamin @mateo",
      tandaMemberCheckK: "Verifikasi",
      tandaVouchK: "Penjaminan",
      tandaPayoutK: "Pencairan Putaran 3",
      tandaPayoutV: "$1,600.00 ke @rosa",
      tandaCollatK: "Deposit wajib",
      tandaCollatV: "$0 (Penjaminan sosial aktif)",
      tandaPayBtn: "Bayar $200.00",
      tandaDetailsBtn: "Aturan & rincian arisan",
      tandaNote: "Akuntabilitas komunitas tenang — tanpa tekanan sosial atau peringkat publik. Jika macet lewat 72 jam, semua tarik 100% dalam 1 ketukan.",
      tandaResetBtn: "Ulang pratinjau putaran",
      familyEyebrow: "JARING PENGAMAN KELUARGA",
      familyStatus: (c, r) => `${c} dari ${r} wali menyetujui`,
      familyTitle: "Wali Terpercaya",
      familyShareTag: "Pencairan keluarga",
      familyDest: "Dibayar ke ",
      familyVerifiedWallet: "Dompet terverifikasi",
      familyCheckBody: "Ibu sudah menyetujui. Ketuk Konfirmasi hanya jika sudah bicara langsung dengan Daniel.",
      familyBackupsK: "Wali terpercaya",
      familyBackupsV: "Daniel, Ibu (setuju), Anda",
      familyTimerK: "Pengingat 30 hari",
      familyTimerV: "Cek tenang berikutnya: 24 hari",
      familyConfirmBtn: "Konfirmasi — saya bicara dengan Daniel",
      familyDetailsBtn: "Aturan & rincian wali",
      familyNote: "Jika Daniel membatalkan atau macet lewat 72 jam, dana tetap utuh dan ditarik dalam 1 ketukan.",
      familyResetBtn: "Ulang permintaan keluarga",
      firmEyebrow: "TAHAP KONTRAKTOR",
      firmStatus: "Anggaran Q4",
      firmReadiness: (s, r) => `${s} dari ${r} penyetuju menandatangani — Siap dirilis`,
      firmSub: "Pembangunan Studio · Tahap 2",
      firmRecipient: "Penerima",
      firmVerifiedVendor: "Vendor terverifikasi",
      firmInvoiceMatched: "Cocok & sesuai batas Q4",
      firmViewInvoice: "Lihat faktur ↗",
      firmGlassLine: "Biaya tetap $5 masuk ke kas komunitas",
      firmReleaseBtn: (amt) => `Rilis ${amt}`,
      firmAuditBtn: "Paket Audit (PDF · CSV · JSON)",
      firmDetailsBtn: "Penyetuju & rincian kas",
      firmApprover1: "Penyetuju 1",
      firmApprover1Val: "Elena R. (Ops) · Setuju",
      firmApprover2: "Penyetuju 2",
      firmApprover2Val: "Marcus T. (Keuangan) · Setuju",
      firmSafeguardK: "Proteksi 72 jam",
      firmSafeguardV: "Kas menarik 100% dalam 1 ketukan jika belum diklaim",
      firmResetBtn: "Ulang pratinjau tahap",
      permitTitle: "Tinjau sebelum membayar",
      permitCancel: "Batal",
      strangerCancel: "Kembali ke patungan",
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
      proofOpen: false,
      copied: false,
      round: 3,
      totalRounds: 8
    },
    family: {
      confirmedCount: 1,
      requiredCount: 2,
      released: false,
      proofOpen: false,
      copied: false
    },
    firm: {
      title: "Contractor Milestone",
      totalUsd: 15000,
      invoice: "Invoice #4812",
      contractor: "Northstar Build Co.",
      approversSigned: 2,
      approversRequired: 2,
      settled: false,
      proofOpen: false,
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

  function makeInfoRow(label, value) {
    return el(
      "div",
      { className: "info-row" },
      el("span", { className: "info-k" }, label),
      el("span", { className: "info-v" }, value)
    );
  }

  function makeDisclosure(summaryLabel, ...bodyChildren) {
    return el(
      "details",
      { className: "details-disclosure" },
      el(
        "summary",
        { className: "details-summary" },
        el("span", {}, summaryLabel),
        el("span", { className: "details-chevron", "aria-hidden": "true" }, "▾")
      ),
      el("div", { className: "details-body" }, ...bodyChildren)
    );
  }

  function buildAuditPackets() {
    const amountStr = fmtUsd(state.firm.totalUsd);
    return {
      pdf: [
        "TANDABILL CONTROLLER AUDIT PACKET (PDF)",
        "----------------------------------------",
        `Milestone:     ${state.firm.title} — ${state.firm.invoice}`,
        `Amount:        ${amountStr}`,
        "Network:       World Chain Mainnet (480)",
        `Approvers:     ${state.firm.approversSigned} of ${state.firm.approversRequired} signed (Elena R. · Ops, Marcus T. · Finance)`,
        `Policy Check:  Matches ${state.firm.invoice} · Verified Vendor · Within Q4 Limit`,
        `Vendor:        ${state.firm.contractor} (verified vendor)`,
        "Flat Fee:      $5.00 flat -> shared community payback pool (never self-paid)",
        "Timeout Rule:  Treasury pulls back 100% in 1 tap if unclaimed past 72h"
      ].join("\n"),
      csv: [
        "invoice,milestone_usd,chain_id,approvers_signed,fee_usd,fee_destination,status",
        `INV-4812,${state.firm.totalUsd.toFixed(2)},480,${state.firm.approversSigned}/${state.firm.approversRequired},5.00,Community Payback Pool,READY_TO_RELEASE`
      ].join("\n"),
      json: JSON.stringify(
        {
          invoice: state.firm.invoice,
          vendor: state.firm.contractor,
          vendor_verified: true,
          amount_usd: amountStr,
          chain_id: 480,
          approvers: {
            signed: state.firm.approversSigned,
            required: state.firm.approversRequired,
            signers: ["Elena R. (Ops)", "Marcus T. (Finance)"]
          },
          policy_check: `Matches ${state.firm.invoice} · Verified Vendor · Within Q4 Limit`,
          flat_fee: "$5.00 flat -> shared community payback pool (never self-paid)",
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
  const langToggle = document.getElementById("langToggle");
  const dignityToggle = document.getElementById("dignityToggle");
  const dignityToggleLabel = document.getElementById("dignityToggleLabel");
  const scenarioPills = Array.from(document.querySelectorAll(".scenario-pill"));
  const permitSheetTitle = document.getElementById("permitSheetTitle");
  const cancelPermitBtn = document.getElementById("cancelPermitBtn");
  const strangerPayBtn = document.getElementById("strangerPayBtn");
  const cancelStrangerBtn = document.getElementById("cancelStrangerBtn");
  const doneAuditBtn = document.getElementById("doneAuditBtn");
  const doneGlassPipeBtn = document.getElementById("doneGlassPipeBtn");

  const permitBackdrop = document.getElementById("permitSheetBackdrop");
  const permitRuleText = document.getElementById("permitRuleText");
  const permitAmountVal = document.getElementById("permitAmountVal");
  const permitClaimerVal = document.getElementById("permitClaimerVal");
  const confirmPermitBtn = document.getElementById("confirmPermitBtn");
  const closePermitBtn = document.getElementById("closePermitBtn");

  const auditBackdrop = document.getElementById("auditModalBackdrop");
  const auditModalTitle = document.getElementById("auditModalTitle");
  const auditPreview = document.getElementById("auditPreview");
  const closeAuditBtn = document.getElementById("closeAuditBtn");
  const auditTabs = Array.from(document.querySelectorAll(".audit-tab"));

  const strangerBackdrop = document.getElementById("strangerSheetBackdrop");
  const strangerWhoVal = document.getElementById("strangerWhoVal");
  const strangerShareVal = document.getElementById("strangerShareVal");
  const closeStrangerBtn = document.getElementById("closeStrangerBtn");

  const glassPipeBackdrop = document.getElementById("glassPipeBackdrop");
  const glassPipeLead = document.getElementById("glassPipeLead");
  const glassPipeFeeVal = document.getElementById("glassPipeFeeVal");
  const closeGlassPipeBtn = document.getElementById("closeGlassPipeBtn");

  function applyStaticLocale() {
    const t = tr();
    document.documentElement.lang = state.lang;
    if (langToggle) langToggle.textContent = t.code;
    if (dignityToggleLabel) dignityToggleLabel.textContent = t.timeoutToggle;
    if (intentInput) intentInput.placeholder = t.intentPlaceholder;
    if (intentParseBtn) intentParseBtn.textContent = t.adaptBtn;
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
    if (permitSheetTitle) permitSheetTitle.textContent = t.permitTitle;
    if (cancelPermitBtn) cancelPermitBtn.textContent = t.permitCancel;
    if (cancelStrangerBtn) cancelStrangerBtn.textContent = t.strangerCancel;
    if (doneAuditBtn) doneAuditBtn.textContent = t.doneBtn;
    if (doneGlassPipeBtn) doneGlassPipeBtn.textContent = t.doneBtn;
  }

  function parseNaturalIntent(raw) {
    const clean = (raw || "").trim();
    if (!clean) return false;
    const lower = clean.toLowerCase();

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

    if (/(firm|work|contractor|studio|vendor|invoice|finance|controller|milestone)/.test(lower) || (parsedAmount && parsedAmount >= 5000)) {
      state.firm.totalUsd = parsedAmount && parsedAmount >= 5000 ? parsedAmount : 15000;
      const invMatch = clean.match(/#\s*(\d+)/);
      state.firm.invoice = invMatch ? `Invoice #${invMatch[1]}` : "Invoice #4812";
      state.firm.settled = false;
      state.firm.proofOpen = false;
      state.firm.copied = false;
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
    auditModalTitle.textContent = `${state.firm.invoice} · Verified Proof`;
    auditBackdrop.hidden = false;
    renderAuditPreview();
    doneAuditBtn.focus();
  }

  function closeAuditModal() {
    auditBackdrop.hidden = true;
    restoreModalFocus();
  }

  function openStrangerSheet(whoText, shareText, onPay) {
    rememberModalFocus();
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
    ctx.fillText(spec.badge || "SETTLED", pillX + pillW / 2, pillY + pillH / 2 + 1);

    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = "#ffffff";

    const s1 = fitCanvasText(ctx, spec.line1, maxTextW, 60, 44, "700");
    ctx.font = `700 ${s1}px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif`;
    ctx.fillText(spec.line1, 64, 256);

    const s2 = fitCanvasText(ctx, spec.line2, maxTextW, 60, 40, "700");
    ctx.font = `700 ${s2}px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif`;
    ctx.fillText(spec.line2, 64, 338);

    const sSub = fitCanvasText(ctx, spec.subline, maxTextW, 32, 24, "500");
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
      "aria-label": "Shareable 1200 by 630 TandaBill Settled Receipt Card"
    });

    const proofDrawer = el(
      "div",
      { id: "proofDrawer", className: "proof-drawer", hidden: !tierState.proofOpen },
      makeInfoRow(t.netLabel, "World Chain Mainnet (480)"),
      makeInfoRow(t.paidToLabel, spec.claimerRow),
      makeInfoRow(t.confirmsLabel, spec.confirmRow),
      makeInfoRow(t.ruleLabel, spec.approvalRow),
      makeInfoRow(t.rescueLabel, t.rescueValue),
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
      pizza: fmtUsd(state.pizza.totalUsd / state.pizza.seatCount),
      tanda: "$200.00",
      family: "$1,500.00",
      firm: fmtUsd(state.firm.totalUsd)
    };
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
        makeInfoRow(t.dignityExit, t.dignityExitVal),
        makeInfoRow(t.dignityPath, t.dignityPathVal)
      ),
      el("div", { className: "action-stack" }, actionBtn)
    );
  }

  function renderPizza() {
    const t = tr();
    const paidCount = state.pizza.seats.filter((s) => s.paid).length;
    const perSeat = fmtUsd(state.pizza.totalUsd / state.pizza.seatCount);
    const totalFmt = fmtUsd(state.pizza.totalUsd);
    const displayTitle = state.pizza.customParsed ? state.pizza.title : t.pizzaTitleDefault;

    if (state.pizza.settled) {
      renderSettledStudio({
        og: {
          badge: "SETTLED",
          line1: `${displayTitle}, split ${state.pizza.seatCount} ways.`,
          line2: `${perSeat}\u00A0each \u2014 paid in full.`,
          subline: "Nobody chased anybody. It just settled."
        },
        feeLabel: "12¢ flat fee",
        glassPipeContext:
          "Everyday splits add a flat 12¢ service fee to the shared community payback pool — never deducted from your share or refund, and never paid back to yourself.",
        downloadName: "tandabill-settled-1200x630.png",
        claimerRow: `@maya (organizer) · ${totalFmt}`,
        confirmRow: `${state.pizza.seatCount} of ${state.pizza.seatCount} (${perSeat} each)`,
        approvalRow: "Exact-amount approval · 5m window",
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

    // Non-tappable status items: eliminates the dual-CTA fork (no tapping seats vs CTA)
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

    const triggerPizzaPay = () => {
      openPermitSheet({
        ruleText: `Pays exactly ${perSeat} toward ${displayTitle}; approval expires in 5 minutes.`,
        amountText: perSeat,
        claimerText: "@maya (organizer)",
        ctaLabel: t.payVerb(perSeat),
        onConfirm: () => {
          state.pizza.seats.forEach((s) => {
            s.paid = true;
          });
          state.pizza.settled = true;
        }
      });
    };

    const receiptBreakdownNote = state.pizza.customParsed
      ? t.pizzaBreakdownCustom(totalFmt, state.pizza.seatCount)
      : t.pizzaBreakdownDefault(totalFmt);

    livingCard.replaceChildren(
      el(
        "div",
        { className: "card-top" },
        el("span", { className: "eyebrow" }, state.pizza.customParsed ? t.pizzaEyebrowCustom : t.pizzaEyebrow),
        makeStatusReadout(t.pizzaPaidCount(paidCount, state.pizza.seatCount))
      ),
      el(
        "div",
        { className: "hero-amount-block" },
        el("span", { className: "card-title" }, displayTitle),
        el(
          "div",
          { className: "hero-figure-row" },
          el("h1", { className: "hero-figure" }, perSeat),
          el("span", { className: "hero-share-tag" }, t.pizzaShareTag(state.pizza.seatCount))
        ),
        el(
          "div",
          { className: "counterparty-line" },
          el("span", {}, t.pizzaPaidTo),
          el("span", { className: "counterparty-name" }, "@maya"),
          makeCounterpartyProof(t.pizzaVerifiedOrg)
        )
      ),
      el("div", { className: "seat-grid", "aria-label": "Split progress" }, ...seatItems),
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
          t.payVerb(perSeat)
        )
      ),
      makeDisclosure(
        t.pizzaDetailsBtn,
        el(
          "div",
          { className: "info-panel" },
          makeInfoRow(t.pizzaBreakdownLabel, receiptBreakdownNote),
          makeInfoRow(t.pizzaRescueLabel, t.pizzaRescueVal),
          makeInfoRow(t.pizzaPaybackLabel, t.pizzaPaybackVal)
        ),
        el(
          "button",
          {
            id: "previewStrangerBtn",
            className: "cta-secondary",
            type: "button",
            onClick: () => openStrangerSheet(`@maya (${t.pizzaVerifiedOrg.toLowerCase()})`, perSeat, triggerPizzaPay)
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
          badge: "SETTLED",
          line1: "Weekly Circle Round 3.",
          line2: "$200.00\u00A0each \u2014 paid in full.",
          subline: "8 verified members. Zero collateral required."
        },
        feeLabel: "12¢ flat fee",
        glassPipeContext:
          "Weekly circles add a flat 12¢ service fee to the shared community payback pool — never deducted from your share or refund, and never paid back to yourself.",
        downloadName: "tandabill-tanda-round3-1200x630.png",
        claimerRow: "@rosa (Round 3 recipient · $1,600.00)",
        confirmRow: "8 of 8 verified members",
        approvalRow: "Exact-amount approval · Social Vouch active",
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
          el("h1", { className: "hero-figure" }, "$200.00"),
          el("span", { className: "hero-share-tag" }, t.tandaShareTag)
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
                ruleText: "Pays exactly $200.00 for Round 3 only; approval expires in 5 minutes.",
                amountText: "$200.00",
                claimerText: "@rosa (Round 3 recipient)",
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
        el(
          "div",
          { className: "info-panel" },
          makeInfoRow(t.tandaPayoutK, t.tandaPayoutV),
          makeInfoRow(t.tandaCollatK, t.tandaCollatV),
          makeInfoRow(t.tandaMemberCheckK, t.tandaTrust1),
          makeInfoRow(t.tandaVouchK, t.tandaTrust2)
        ),
        el(
          "p",
          { className: "money-rule-note" },
          t.tandaNote
        )
      )
    );
  }

  function renderFamily() {
    const t = tr();
    if (state.family.released) {
      renderSettledStudio({
        og: {
          badge: "SETTLED",
          line1: "Family Safety Release.",
          line2: "$1,500.00 \u2014 verified by 2 backups.",
          subline: "Guardian confirmation completed in plain English."
        },
        feeLabel: "12¢ flat fee",
        glassPipeContext:
          "Family Trusted Backups add a flat 12¢ service fee to the shared community payback pool — never deducted from your savings or paid back to yourself.",
        downloadName: "tandabill-family-release-1200x630.png",
        claimerRow: "Daniel's verified bank wallet",
        confirmRow: "2 of 2 Trusted Backups (Mom + You)",
        approvalRow: "Family confirmation + 30-day Check-In Timer",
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
          el("h1", { className: "hero-figure" }, "$1,500.00"),
          el("span", { className: "hero-share-tag" }, t.familyShareTag)
        ),
        el(
          "div",
          { className: "counterparty-line" },
          el("span", {}, t.familyDest),
          el("span", { className: "counterparty-name" }, "Daniel's bank wallet"),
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
        el(
          "div",
          { className: "info-panel" },
          makeInfoRow(t.familyBackupsK, t.familyBackupsV),
          makeInfoRow(t.familyTimerK, t.familyTimerV)
        ),
        el(
          "p",
          { className: "money-rule-note" },
          t.familyNote
        )
      )
    );
  }

  function renderFirm() {
    const t = tr();
    const firmFmt = fmtUsd(state.firm.totalUsd);
    if (state.firm.settled) {
      renderSettledStudio({
        og: {
          badge: "SETTLED",
          line1: `${state.firm.invoice} Milestone.`,
          line2: `${firmFmt} \u2014 released in full.`,
          subline: `${state.firm.approversSigned} of ${state.firm.approversRequired} approvers signed · Audit packet ready.`
        },
        feeLabel: "$5 flat fee",
        glassPipeContext:
          "Contractor milestones route one flat $5 service fee into the shared community payback pool — never deducted from refunds and never paid back to yourself.",
        downloadName: "tandabill-milestone-1200x630.png",
        claimerRow: `${state.firm.contractor} (${firmFmt})`,
        confirmRow: `${state.firm.approversSigned} of ${state.firm.approversRequired} approvers signed`,
        approvalRow: `Verified ${state.firm.invoice} · Within Q4 limit`,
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
        el("span", {}, t.firmReadiness(state.firm.approversSigned, state.firm.approversRequired))
      ),
      el(
        "div",
        { className: "hero-amount-block" },
        el("h1", { className: "hero-figure" }, firmFmt),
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
            el("span", { className: "invoice-code" }, state.firm.invoice),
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
                ruleText: `Releases exactly ${firmFmt} to ${state.firm.contractor} for ${state.firm.invoice}; approval expires in 5 minutes.`,
                amountText: firmFmt,
                claimerText: `${state.firm.contractor} (verified vendor)`,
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
        el(
          "div",
          { className: "info-panel" },
          makeInfoRow(t.firmApprover1, t.firmApprover1Val),
          makeInfoRow(t.firmApprover2, t.firmApprover2Val),
          makeInfoRow(t.firmSafeguardK, t.firmSafeguardV)
        ),
        el(
          "button",
          {
            id: "firmGlassPipeBtn",
            className: "glass-pipe-btn",
            type: "button",
            onClick: () =>
              openGlassPipeSheet(
                "$5 flat fee",
                "Contractor milestones add one flat $5 service fee to the shared community payback pool — never deducted from this payout and never paid back to yourself."
              )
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

  // Optional URL query-param bootstrap (?lang=en|es|pt|id&tier=pizza|tanda|family|firm)
  try {
    const params = new URLSearchParams(window.location.search);
    const qLang = params.get("lang");
    if (qLang && LANG_ORDER.includes(qLang)) {
      state.lang = qLang;
    }
    const qTier = params.get("tier");
    if (qTier && ["pizza", "tanda", "family", "firm"].includes(qTier)) {
      applyStaticLocale();
      setTier(qTier);
      return;
    }
  } catch (_) {
    // Ignore URL parsing issues on restricted environments
  }

  applyStaticLocale();
  render();
})();
