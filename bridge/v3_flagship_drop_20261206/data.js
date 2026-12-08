window.V3_FLAGSHIP_DATA = {
  miniappId: "app_d3f03e8bce15b7c4580069bf4ea882c2",
  chainId: 480,
  zeroFeeMvp: true,
  claimFn: "claimSettlement()",
  supportEmail: "support@fluxnimbusai.com",
  contracts: {
    TandaRouter: "0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6",
    TandaBillFactory: "0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691",
    TandaBillV2Impl: "0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a",
    USDC: "0x79A02482A880bCE3F13e09Da970dC34db4CD24d1",
    WLD: "0x2cFc85d8E48F8EAB294be644d9E25C3030863003",
    Permit2: "0x000000000022D473030F116dDEE9F6B43aC78BA3"
  },
  bands: [
    { band: "B1", label: "first trust", human: "50 USDC", bistander: "25 USDC", hba: "0 USDC" },
    { band: "B2", label: "steady hands", human: "250 USDC", bistander: "100 USDC", hba: "0 USDC (standalone bot max 250 USDC)" },
    { band: "B3", label: "proven pattern", human: "1,500 USDC", bistander: "300 USDC", hba: "150 USDC" },
    { band: "B4", label: "anchor status", human: "5,000 USDC", bistander: "500 USDC ceiling", hba: "750 USDC" },
    { band: "B5", label: "full faith", human: "15,000 USDC", bistander: "500 USDC ceiling", hba: "2,500 USDC" }
  ],
  i18n: {
    en: {
      code: "EN",
      subtitle: "Zero custody, zero protocol fee today (0 fee MVP), per-seat claimSettlement() payouts, and 72h self-rescue on World Chain 480.",
      bandsTitle: "TandaHBS v0.3 Five-Band Caps (PSTI Verified)",
      proofsTitle: "On-Chain Claim Law & Verified Mainnet-480 Anchors",
      claimLaw: "Every seat claims its own share directly via claimSettlement() once settled. No host pull, ever. Unconfirmed bills return 100% via refundExpired() after 72h.",
      tiers: [
        { id: "t1", name: "Tier 1 · Split Dinner", share: "24.00 USDC each", rule: "4-of-4 confirmation, 0 fee, per-seat claimSettlement()" },
        { id: "t2", name: "Tier 2 · Circle Pot", share: "200.00 USDC round", rule: "Recurring circle, 0 fee, 72h self-rescue exit" },
        { id: "t3", name: "Tier 3 · Co-Signer Escrow", share: "1,500 USDC max", rule: "Human co-signers + 1h safety hold, 0 fee" },
        { id: "t4", name: "Tier 4 · Milestone", share: "5,000–15,000 USDC", rule: "Per-seat claimSettlement(), open-book proof receipt" }
      ]
    },
    es: {
      code: "ES",
      subtitle: "Cero custodia, cero tarifa de protocolo hoy (0 fee MVP), cobro por asiento con claimSettlement() y auto-rescate en 72h en World Chain 480.",
      bandsTitle: "Bandas TandaHBS v0.3 (Límites PSTI)",
      proofsTitle: "Ley de Cobro On-Chain y Contratos Mainnet-480",
      claimLaw: "Cada asiento reclama su parte directamente con claimSettlement() al liquidarse. Sin retiro del anfitrión. Si expira tras 72h, refundExpired() devuelve el 100%.",
      tiers: [
        { id: "t1", name: "Nivel 1 · Cena", share: "24.00 USDC c/u", rule: "Confirmación 4-de-4, 0 tarifa, claimSettlement() por asiento" },
        { id: "t2", name: "Nivel 2 · Círculo", share: "200.00 USDC ronda", rule: "Círculo recurrente, 0 tarifa, salida 72h" },
        { id: "t3", name: "Nivel 3 · Co-firmantes", share: "1,500 USDC máx.", rule: "Co-firmantes humanos + espera 1h, 0 tarifa" },
        { id: "t4", name: "Nivel 4 · Hitos", share: "5,000–15,000 USDC", rule: "claimSettlement() por asiento, recibo público" }
      ]
    },
    pt: {
      code: "PT",
      subtitle: "Custódia zero, taxa de protocolo zero hoje (0 fee MVP), saque por assento via claimSettlement() e auto-resgate em 72h na World Chain 480.",
      bandsTitle: "Faixas TandaHBS v0.3 (Limites PSTI)",
      proofsTitle: "Regra de Saque On-Chain e Contratos Mainnet-480",
      claimLaw: "Cada participante saca sua parte diretamente via claimSettlement() após a liquidação. Sem saque pelo anfitrião. Após 72h, refundExpired() devolve 100%.",
      tiers: [
        { id: "t1", name: "Nível 1 · Jantar", share: "24.00 USDC cada", rule: "Confirmação 4-de-4, 0 taxa, claimSettlement() por assento" },
        { id: "t2", name: "Nível 2 · Roda", share: "200.00 USDC rodada", rule: "Roda recorrente, 0 taxa, saída em 72h" },
        { id: "t3", name: "Nível 3 · Co-assinatura", share: "1,500 USDC máx.", rule: "Co-assinantes humanos + trava 1h, 0 taxa" },
        { id: "t4", name: "Nível 4 · Marcos", share: "5,000–15,000 USDC", rule: "claimSettlement() por assento, recibo público" }
      ]
    },
    id: {
      code: "ID",
      subtitle: "Tanpa kustodi, biaya protokol nol saat ini (0 fee MVP), klaim per kursi lewat claimSettlement(), dan tarik mandiri 72 jam di World Chain 480.",
      bandsTitle: "Lima Pita TandaHBS v0.3 (Batas PSTI)",
      proofsTitle: "Aturan Klaim On-Chain & Kontrak Mainnet-480",
      claimLaw: "Setiap kursi mengklaim bagiannya langsung lewat claimSettlement() setelah selesai. Tanpa tarikan host. Setelah 72 jam kedaluwarsa, refundExpired() mengembalikan 100%.",
      tiers: [
        { id: "t1", name: "Tingkat 1 · Patungan", share: "24.00 USDC / orang", rule: "Konfirmasi 4-dari-4, 0 biaya, claimSettlement() per kursi" },
        { id: "t2", name: "Tingkat 2 · Arisan", share: "200.00 USDC putaran", rule: "Putaran berulang, 0 biaya, keluar 72 jam" },
        { id: "t3", name: "Tingkat 3 · Penandatangan", share: "1,500 USDC maks", rule: "Penandatangan manusia + jeda aman 1 jam, 0 biaya" },
        { id: "t4", name: "Tingkat 4 · Tonggak", share: "5,000–15,000 USDC", rule: "claimSettlement() per kursi, bukti publik" }
      ]
    }
  }
};
