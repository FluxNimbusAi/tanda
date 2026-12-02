# M4.5 Call 3/5 vision audit (qwen4-max, stateless, JSONL-logged)
# images: proofs 0397305188..., profile c346cacd64..., shell 9262eef9c1...

**FIX-FIRST**

1. **Chain identity copy contradicts World Chain USDC mission.**  
   Surface: Explorer hero + snapshot copy, proofs@390x844 and shell@1280x900; anchors `proofs/ExplorerHero` / `LedgerSnapshotIntro`.  
   Copy says **“Live Sepolia (4801) state”** and **“World Chain Sepolia”**, while the product mission is **World Chain USDC**. `4801` is not World Chain mainnet (`480`) or World Chain Sepolia (`4801` only if intentionally testnet, but then “USDC” / real ledger claims must be qualified). A first-time user can read this as live World Chain USDC receipts when the UI names Sepolia/testnet. Fix by explicitly labeling network + asset environment everywhere: e.g. “World Chain Sepolia testnet · test USDC” or switch to actual World Chain mainnet data/copy.

2. **Explorer counts contradict each other on the same screen.**  
   Surface: stat pills vs snapshot heading, proofs@390x844 and shell@1280x900; anchors `ExplorerStatsPills` / `LedgerSnapshotHeader`.  
   Pills say **“bills on ledger: 33”**, **“settlements: 8”**; snapshot says **“14 bills · 6 settlements.”** The body tries to explain bounded cached tags, but the headline still presents both as ledger truth. This is misleading unless labels distinguish scope/source/time: e.g. “indexed bills: 33” vs “cached snapshot: 14 bills,” with timestamp and selector bounds adjacent to both.

3. **Desktop shell fails “no visible scrollbar chrome.”**  
   Surface: shell@1280x900 right edge; anchor `DesktopShell` / scroll container CSS.  
   A visible vertical scrollbar track/thumb appears at the right of the centered content area. Acceptance criterion 4 explicitly requires no visible scrollbar chrome at 1280. Hide native scrollbar chrome while preserving scrollability, or move overflow to an invisible/custom affordance.

4. **Profile “Open in World App” is not visually secondary enough.**  
   Surface: profile@390x844 signed-out card; anchors `LoginWithWalletButton` / `OpenInWorldAppButton`.  
   “Login with Wallet” is a filled dark pill, but “Open in World App ↗” is a full-width outlined button immediately below and visually competes as a primary CTA. Criterion 3 requires it visually SECONDARY to login. Reduce width/emphasis, make it text/link style, or place below explanatory copy with lower contrast.

5. **Bill cards are only partially compliant; settlement nesting cannot be accepted from provided proof.**  
   Surface: shell@1280x900 lower bill card crop; anchor `BillCard` / `SettlementList`.  
   Visible card leads with **“0.02 USDC”** + **“executed”** pill and small hex receipt ref, satisfying the first part of criterion 2. But the screenshot cuts off before proving settlements are nested under the parent bill; it only shows **“1 settlement”** and a clipped next row. Need a full card proof showing child settlement rows inside/under the parent, not a separate peer card/list.
