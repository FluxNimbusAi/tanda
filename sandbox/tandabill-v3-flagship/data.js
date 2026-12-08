window.V3_FLAGSHIP_DATA = {
  miniappId: "app_d3f03e8bce15b7c4580069bf4ea882c2",
  chainId: 480,
  zeroFeeMvp: true,
  protocolFeeLabel: "$0.00 (0 bps)",
  claimFn: "claimSettlement()",
  rescueFn: "refundExpired()",
  supportEmail: "support@fluxnimbusai.com",
  contracts: [
    { name: "TandaRouter (Stateless Permit2 Pull Path)", address: "0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6" },
    { name: "TandaBillFactory (Per-Bill Proxy Deployer)", address: "0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691" },
    { name: "TandaBillV2 (Escrow Implementation)", address: "0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a" },
    { name: "USDC (World Chain Mainnet)", address: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1" },
    { name: "WLD (World Chain Mainnet)", address: "0x2cFc85d8E48F8EAB294be644d9E25C3030863003" },
    { name: "Permit2 (Canonical Uniswap)", address: "0x000000000022D473030F116dDEE9F6B43aC78BA3" }
  ],
  settledReceipts: [
    { id: "B", label: "Bill B · USDC $0.10/seat", address: "0xabe5154c7dab3ef075abf656f4becabbd554208e", block: 38531701, tx: "0x42a066a1162d3e5cfe4327dbac36ef8e709f1e86909e8dd10273288cdb83adbb" },
    { id: "C", label: "Bill C · WLD 0.10/seat", address: "0xb9004d09003b1be5ee6d0d6d5a9f2781a956283f", block: 38531729, tx: "0xdd72a082a364fe2ddf7081fa765021dcb166e01ad23697572e8d0316cee8a603" },
    { id: "DF-1", label: "Bill DF-1 · USDC $0.25/seat", address: "0xc0901cFD785c31DCB7c4f93620f46EAd11910222", block: 38589365, tx: "0x614bab7e966061056b2f985753558a86f3a7ebc5a2655200fd51ea00406454f8" }
  ],
  bands: [
    {
      band: "B1",
      label: { en: "first trust", es: "primer voto", pt: "primeiro voto", id: "kepercayaan awal" },
      human: 50,
      bistander: 25,
      hba: 0,
      standaloneBot: 0,
      forfeit: { river: 45, stake: 15, devaluation: 20 }
    },
    {
      band: "B2",
      label: { en: "steady hands", es: "mano firme", pt: "mãos firmes", id: "tangan mantap" },
      human: 250,
      bistander: 100,
      hba: 0,
      standaloneBot: 250,
      forfeit: { river: 190, stake: 60, devaluation: 90 }
    },
    {
      band: "B3",
      label: { en: "proven pattern", es: "patrón probado", pt: "padrão provado", id: "pola teruji" },
      human: 1500,
      bistander: 300,
      hba: 150,
      standaloneBot: 250,
      forfeit: { river: 1100, stake: 320, devaluation: 480 }
    },
    {
      band: "B4",
      label: { en: "anchor status", es: "estado ancla", pt: "nível âncora", id: "status jangkar" },
      human: 5000,
      bistander: 500,
      hba: 750,
      standaloneBot: 250,
      forfeit: { river: 3800, stake: 1100, devaluation: 1400 }
    },
    {
      band: "B5",
      label: { en: "full faith", es: "fe plena", pt: "plena fé", id: "kepercayaan penuh" },
      human: 15000,
      bistander: 500,
      hba: 2500,
      standaloneBot: 250,
      forfeit: { river: 11500, stake: 3200, devaluation: 4100 }
    }
  ],
  rollingWindow24h: 2500,
  standaloneCeiling: 250,
  bistanderCeiling: 500,
  attacks: [
    {
      id: "bistander_500",
      band: "B5",
      cls: "bistander",
      billAmount: 1500,
      mandateCap: 0,
      txCount: 1,
      revoked: false,
      title: {
        en: "Break BiStander 500 ceiling",
        es: "Superar tope BiStander 500",
        pt: "Romper teto BiStander 500",
        id: "Tembus batas BiStander 500"
      },
      vector: {
        en: "Attempt a 1,500 USDC split as an unverified BiStander on B5.",
        es: "Intentar dividir 1,500 USDC como BiStander sin verificación en B5.",
        pt: "Tentar dividir 1,500 USDC como BiStander sem verificação em B5.",
        id: "Mencoba tagihan 1,500 USDC sebagai BiStander tanpa verifikasi di B5."
      },
      defense: {
        en: "BiStander ceiling 500 is CODEC-level: the column saturates at B4 (25/100/300/500/500). Only World ID verification unlocks B5 scale while preserving equal escrow & 72h refund safety.",
        es: "El límite BiStander 500 está a nivel CODEC (25/100/300/500/500). Solo World ID desbloquea B5 manteniendo igual custodia cero y reembolso en 72h.",
        pt: "O limite BiStander 500 é fixo no nível CODEC (25/100/300/500/500). Apenas World ID libera B5 mantendo segurança e resgate de 72h idênticos.",
        id: "Batas BiStander 500 dikunci pada tingkat CODEC (25/100/300/500/500). Hanya World ID yang membuka B5 dengan jaminan pengembalian 72 jam yang sama."
      }
    },
    {
      id: "rth3_rolling_24h",
      band: "B5",
      cls: "hba",
      billAmount: 2500,
      mandateCap: 2500,
      txCount: 5,
      revoked: false,
      title: {
        en: "Roll RT-H3 24h windows",
        es: "Rotar ventanas RT-H3 24h",
        pt: "Girar janelas RT-H3 24h",
        id: "Putar jendela RT-H3 24 jam"
      },
      vector: {
        en: "Fire n = 5 sub-cap bursts at 24h window edges under B5 HBA mandate (2,500 USDC).",
        es: "Enviar n = 5 ráfagas en el borde de 24h bajo mandato HBA B5 (2,500 USDC).",
        pt: "Disparar n = 5 rajadas na borda de 24h sob mandato HBA B5 (2,500 USDC).",
        id: "Kirim n = 5 transaksi cepat di tepi jendela 24 jam pada mandat HBA B5 (2,500 USDC)."
      },
      defense: {
        en: "HBA per-bill cap composes multiplicatively: min(mandateCap, bandCol, rolling24h / n) = 500 USDC/bill, preventing window-edge burst drainage.",
        es: "El límite HBA se compone multiplicativamente: min(mandato, banda, ventana24h / n) = 500 USDC/factura, bloqueando drenajes en borde.",
        pt: "O teto HBA compõe multiplicativamente: min(mandato, faixa, janela24h / n) = 500 USDC/conta, bloqueando rajadas de borda.",
        id: "Batas HBA disusun secara multiplikatif: min(mandat, pita, jendela24j / n) = 500 USDC/tagihan, mencegah kebocoran tepi jendela."
      }
    },
    {
      id: "stake_grind_10pct",
      band: "B3",
      cls: "hba",
      billAmount: 400,
      mandateCap: 300,
      txCount: 1,
      revoked: false,
      title: {
        en: "10% sponsor stake grind",
        es: "Grindeo 10% del depósito aval",
        pt: "Farm de 10% de garantia",
        id: "Eksploitasi taruhan sponsor 10%"
      },
      vector: {
        en: "Sponsor rotates cheap clean expiries to milk stake yield above B3 HBA limit (150 USDC).",
        es: "Un patrocinador rota cierres rápidos para farmear sobre el límite B3 HBA (150 USDC).",
        pt: "Patrocinador gira expirações limpas para lucrar além do limite B3 HBA (150 USDC).",
        id: "Sponsor memutar kedaluwarsa bersih di atas batas B3 HBA (150 USDC)."
      },
      defense: {
        en: "Stake risk applies only on breach, capped at min(mandateCap 300, bandCol 150) = 150 USDC with A2 proportionate redemption so clean expiries yield zero extra extraction.",
        es: "El riesgo del aval aplica solo en incumplimiento y se limita a 150 USDC con redención proporcional A2; expiraciones limpias no multiplican retorno.",
        pt: "O risco da garantia só incide em violação e limita-se a 150 USDC com resgate proporcional A2; expirações limpas geram zero multiplicação.",
        id: "Risiko taruhan hanya berlaku saat pelanggaran, dibatasi 150 USDC dengan penebusan proporsional A2 sehingga kedaluwarsa bersih tidak memberi keuntungan berlipat."
      }
    },
    {
      id: "a2_boundary_rth5_revoke",
      band: "B4",
      cls: "hba",
      billAmount: 750,
      mandateCap: 750,
      txCount: 1,
      revoked: true,
      title: {
        en: "A2 boundary + RT-H5 revoke",
        es: "Borde A2 + revocación RT-H5",
        pt: "Fronteira A2 + revogação RT-H5",
        id: "Batas A2 + pencabutan RT-H5"
      },
      vector: {
        en: "Human sponsor fires RT-H5 mandate revoke while a B4 750 USDC HBA attempt is staged.",
        es: "El patrocinador humano ejecuta revocación RT-H5 mientras se intenta 750 USDC en B4 HBA.",
        pt: "Patrocinador humano aciona revogação RT-H5 durante tentativa de 750 USDC em B4 HBA.",
        id: "Sponsor manusia mencabut mandat RT-H5 saat transaksi B4 HBA 750 USDC diajukan."
      },
      defense: {
        en: "RT-H5 drop forces effective HBA cap to 0 USDC immediately; A2 boundary snapshots require >= 3 clean epochs and cannot be pumped in one window.",
        es: "RT-H5 reduce el tope HBA a 0 USDC al instante; el borde A2 exige >= 3 épocas limpias sin bombeo en una sola ventana.",
        pt: "RT-H5 zera o teto HBA imediatamente para 0 USDC; a fronteira A2 exige >= 3 épocas limpas sem manipulação pontual.",
        id: "Pencabutan RT-H5 menurunkan batas HBA ke 0 USDC seketika; batas A2 mensyaratkan minimal 3 epoch bersih tanpa lonjakan sesaat."
      }
    }
  ],
  i18n: {
    en: {
      code: "EN",
      title: "TandaBill V3 Flagship",
      subtitle: "Zero custody, $0.00 (0 bps) protocol fee MVP, direct per-seat claimSettlement(), and permissionless 72h refundExpired() on World Chain Mainnet (480).",
      tiersTitle: "Deal Scale & Settlement Law",
      claimLaw: "Every seat claims its own share directly via claimSettlement() after settlement. Zero host pull. Past 72h MAX_HOLD without full confirmation, refundExpired() returns 100% of stored deposits.",
      simTitle: "TandaHBS v0.3 & PSTI Attack Simulator",
      simLead: "Test structural cap composition and the Positive Sum Trust Inequality (payoff_breach < forfeit) across all five bands and three participant classes.",
      lblBand: "Trust Band",
      lblClass: "Participant Class",
      lblAmount: "Proposed Bill Total (USDC)",
      lblMandate: "HBA Sponsor Mandate Cap (USDC)",
      lblTxCount: "Rolling 24h Burst Count (n)",
      lblRevoke: "Simulate RT-H5 Sponsor Mandate Revoke",
      attackPresetsLabel: "Pre-registered Red-Team Attack Vectors (Harley §4)",
      bandsTitle: "Five-Band Reference Table (human / BiStander / HBA)",
      proofsTitle: "Verified Mainnet-480 Contracts & Settled Receipts",
      classes: {
        human: "Verified Human (World ID)",
        bistander: "Guest / BiStander (500 ceiling)",
        hba: "Sponsored HBA (A5 mandate)",
        standalone: "Standalone Bot (250 ceiling)"
      },
      pstiFormula: "PSTI Check: payoff_breach(w,k) < forfeit(w) = at_risk_river + stake_forfeit + trust_devaluation",
      passBadge: "STRICTLY UNPROFITABLE TO BREACH (PSTI HOLDS)",
      cappedBadge: "CLAMPED AT CLASS / BAND CEILING",
      revokedBadge: "RT-H5 REVOKED — AGENT LEG DROPPED TO 0 USDC",
      effectiveCapLabel: "Effective Cap",
      allowedEscrowLabel: "Allowed Escrow",
      breachVsForfeitLabel: "Breach Payoff vs Total Forfeit",
      tiers: [
        { id: "t1", name: "Tier 1 · Split Dinner", share: "24.00 USDC / seat", rule: "4-of-4 confirm, $0.00 (0 bps) fee, per-seat claimSettlement(), 72h refundExpired()" },
        { id: "t2", name: "Tier 2 · Circle Pot", share: "200.00 USDC round", rule: "Recurring circle, $0.00 (0 bps) fee, 1h safety window, B2 Human / 100 BiStander" },
        { id: "t3", name: "Tier 3 · Co-Signer Escrow", share: "1,500 USDC max", rule: "Human co-signers + 1h safety hold, $0.00 (0 bps) fee, B3 Human / 300 BiStander / 150 HBA" },
        { id: "t4", name: "Tier 4 · Milestone", share: "5,000–15,000 USDC", rule: "Per-seat claimSettlement(), B4–B5 Verified Human, open-book Chain-480 receipt" }
      ]
    },
    es: {
      code: "ES",
      title: "TandaBill V3 Insignia",
      subtitle: "Cero custodia, tarifa $0.00 (0 bps) MVP, cobro directo por asiento con claimSettlement() y auto-rescate refundExpired() a las 72h en World Chain 480.",
      tiersTitle: "Escala del Acuerdo y Regla de Cobro",
      claimLaw: "Cada asiento reclama su parte directamente con claimSettlement(). Sin retiro del anfitrión. Tras 72h sin confirmación completa, refundExpired() devuelve el 100%.",
      simTitle: "Simulador TandaHBS v0.3 y Ataques PSTI",
      simLead: "Verifica la composición estructural de límites y la Desigualdad de Confianza de Suma Positiva (payoff_breach < forfeit) en las 5 bandas y 3 clases.",
      lblBand: "Banda de Confianza",
      lblClass: "Clase de Participante",
      lblAmount: "Monto Propuesto (USDC)",
      lblMandate: "Límite de Mandato HBA (USDC)",
      lblTxCount: "Ráfagas en Ventana 24h (n)",
      lblRevoke: "Simular Revocación RT-H5 del Patrocinador",
      attackPresetsLabel: "Vectores de Ataque Pre-registrados (Harley §4)",
      bandsTitle: "Tabla de Cinco Bandas (Humano / BiStander / HBA)",
      proofsTitle: "Contratos Verificados Mainnet-480 y Recibos Liquidados",
      classes: {
        human: "Humano Verificado (World ID)",
        bistander: "Invitado / BiStander (tope 500)",
        hba: "Agente Patrocinado HBA (mandato A5)",
        standalone: "Bot Independiente (tope 250)"
      },
      pstiFormula: "Comprobación PSTI: payoff_breach(w,k) < forfeit(w) = at_risk_river + stake_forfeit + trust_devaluation",
      passBadge: "BRECHA ESTRICTAMENTE NO RENTABLE (PSTI CUMPLE)",
      cappedBadge: "LIMITADO AL TOPE DE CLASE / BANDA",
      revokedBadge: "RT-H5 REVOCADO — AGENTE BAJA A 0 USDC",
      effectiveCapLabel: "Límite Efectivo",
      allowedEscrowLabel: "Custodia Permitida",
      breachVsForfeitLabel: "Pago de Brecha vs Pérdida Total",
      tiers: [
        { id: "t1", name: "Nivel 1 · Cena", share: "24.00 USDC / asiento", rule: "4-de-4 confirman, tarifa $0.00 (0 bps), claimSettlement(), salida 72h" },
        { id: "t2", name: "Nivel 2 · Círculo", share: "200.00 USDC ronda", rule: "Ronda recurrente, tarifa $0.00 (0 bps), espera 1h, B2 Humano / 100 BiStander" },
        { id: "t3", name: "Nivel 3 · Co-firmantes", share: "1,500 USDC máx.", rule: "Co-firmantes humanos + espera 1h, tarifa $0.00 (0 bps), B3 1,500 / 300 / 150" },
        { id: "t4", name: "Nivel 4 · Hitos", share: "5,000–15,000 USDC", rule: "claimSettlement() por asiento, B4–B5 Humano Verificado, recibo público Chain 480" }
      ]
    },
    pt: {
      code: "PT",
      title: "TandaBill V3 Flagship",
      subtitle: "Custódia zero, taxa de protocolo $0.00 (0 bps) MVP, saque direto por assento com claimSettlement() e auto-resgate refundExpired() em 72h na World Chain 480.",
      tiersTitle: "Escala do Acordo e Regra de Saque",
      claimLaw: "Cada participante saca sua parte diretamente via claimSettlement(). Sem saque pelo anfitrião. Após 72h sem confirmação total, refundExpired() devolve 100%.",
      simTitle: "Simulador TandaHBS v0.3 e Ataques PSTI",
      simLead: "Teste a composição estrutural de limites e a Desigualdade de Confiança de Soma Positiva (payoff_breach < forfeit) nas 5 faixas e 3 classes.",
      lblBand: "Faixa de Confiança",
      lblClass: "Classe de Participante",
      lblAmount: "Valor Proposto da Conta (USDC)",
      lblMandate: "Limite do Mandato HBA (USDC)",
      lblTxCount: "Rajadas na Janela de 24h (n)",
      lblRevoke: "Simular Revogação RT-H5 do Patrocinador",
      attackPresetsLabel: "Vetores de Ataque Pré-registrados (Harley §4)",
      bandsTitle: "Tabela das Cinco Faixas (Humano / BiStander / HBA)",
      proofsTitle: "Contratos Verificados Mainnet-480 e Recibos Liquidados",
      classes: {
        human: "Humano Verificado (World ID)",
        bistander: "Convidado / BiStander (teto 500)",
        hba: "Agente Patrocinado HBA (mandato A5)",
        standalone: "Bot Autônomo (teto 250)"
      },
      pstiFormula: "Verificação PSTI: payoff_breach(w,k) < forfeit(w) = at_risk_river + stake_forfeit + trust_devaluation",
      passBadge: "VIOLAÇÃO ESTRITAMENTE NÃO LUCRATIVA (PSTI VÁLIDA)",
      cappedBadge: "LIMITADO AO TETO DA CLASSE / FAIXA",
      revokedBadge: "RT-H5 REVOGADO — AGENTE VAI A 0 USDC",
      effectiveCapLabel: "Limite Efetivo",
      allowedEscrowLabel: "Custódia Permitida",
      breachVsForfeitLabel: "Ganho da Violação vs Perda Total",
      tiers: [
        { id: "t1", name: "Nível 1 · Jantar", share: "24.00 USDC / assento", rule: "4-de-4 confirmam, taxa $0.00 (0 bps), claimSettlement(), resgate 72h" },
        { id: "t2", name: "Nível 2 · Roda", share: "200.00 USDC rodada", rule: "Roda recorrente, taxa $0.00 (0 bps), trava 1h, B2 Humano / 100 BiStander" },
        { id: "t3", name: "Nível 3 · Co-assinatura", share: "1,500 USDC máx.", rule: "Co-assinantes humanos + trava 1h, taxa $0.00 (0 bps), B3 1,500 / 300 / 150" },
        { id: "t4", name: "Nível 4 · Marcos", share: "5,000–15,000 USDC", rule: "claimSettlement() por assento, B4–B5 Humano Verificado, recibo público Chain 480" }
      ]
    },
    id: {
      code: "ID",
      title: "TandaBill V3 Utama",
      subtitle: "Tanpa kustodi, biaya protokol $0.00 (0 bps) MVP, klaim per kursi melalui claimSettlement(), dan penarikan mandiri refundExpired() 72 jam di World Chain 480.",
      tiersTitle: "Skala Kesepakatan & Aturan Klaim",
      claimLaw: "Setiap kursi mengklaim bagiannya langsung lewat claimSettlement(). Tanpa tarikan host. Lewat 72 jam tanpa konfirmasi penuh, refundExpired() mengembalikan 100% deposit.",
      simTitle: "Simulator TandaHBS v0.3 & Serangan PSTI",
      simLead: "Uji komposisi batas struktural dan Ketidaksetaraan Kepercayaan Jumlah Positif (payoff_breach < forfeit) di lima pita dan tiga kelas peserta.",
      lblBand: "Pita Kepercayaan",
      lblClass: "Kelas Peserta",
      lblAmount: "Usulan Total Tagihan (USDC)",
      lblMandate: "Batas Mandat Sponsor HBA (USDC)",
      lblTxCount: "Jumlah Transaksi 24 Jam (n)",
      lblRevoke: "Simulasi Pencabutan Mandat RT-H5 Sponsor",
      attackPresetsLabel: "Vektor Serangan Red-Team Terdaftar (Harley §4)",
      bandsTitle: "Tabel Referensi Lima Pita (Manusia / BiStander / HBA)",
      proofsTitle: "Kontrak Terverifikasi Mainnet-480 & Bukti Lunas",
      classes: {
        human: "Manusia Terverifikasi (World ID)",
        bistander: "Tamu / BiStander (batas 500)",
        hba: "HBA Bersponsor (mandat A5)",
        standalone: "Bot Mandiri (batas 250)"
      },
      pstiFormula: "Pemeriksaan PSTI: payoff_breach(w,k) < forfeit(w) = at_risk_river + stake_forfeit + trust_devaluation",
      passBadge: "PELANGGARAN TIDAK MENGUNTUNGKAN (PSTI TERBUKTI)",
      cappedBadge: "DIBATASI PADA LANGIT-LANGIT KELAS / PITA",
      revokedBadge: "RT-H5 DICABUT — KAKI AGEN TURUN KE 0 USDC",
      effectiveCapLabel: "Batas Efektif",
      allowedEscrowLabel: "Escrow Diizinkan",
      breachVsForfeitLabel: "Hasil Pelanggaran vs Total Sitaan",
      tiers: [
        { id: "t1", name: "Tingkat 1 · Patungan", share: "24.00 USDC / kursi", rule: "Konfirmasi 4-dari-4, biaya $0.00 (0 bps), claimSettlement(), 72 jam" },
        { id: "t2", name: "Tingkat 2 · Arisan", share: "200.00 USDC putaran", rule: "Putaran berulang, biaya $0.00 (0 bps), jeda 1 jam, B2 Manusia / 100 BiStander" },
        { id: "t3", name: "Tingkat 3 · Co-Signer", share: "1,500 USDC maks", rule: "Co-signer manusia + jeda aman 1 jam, biaya $0.00 (0 bps), B3 1,500 / 300 / 150" },
        { id: "t4", name: "Tingkat 4 · Tonggak", share: "5,000–15,000 USDC", rule: "claimSettlement() per kursi, B4–B5 Manusia Terverifikasi, bukti publik Chain 480" }
      ]
    }
  }
};
