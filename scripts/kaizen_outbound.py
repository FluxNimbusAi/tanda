"""Gate 4 hard-coded outbound guard + shadow-draft composer (ADR-018).
Internal scores/trust hashes NEVER leave this file's allowlist.
Run --selftest to verify the blocklist and shape. Stdlib only."""
import argparse, re, sys

SIGNATURE="The FluxNimbusAi Swarm"
LEAK_PAT=re.compile(r"(0x[0-9a-fA-F]{6,}|[A-Za-z0-9+/]{40,}={0,2}|"
    r"api[ _-]?key|mnemonic|private key|secret|internal score|trust hash|spam flag|"
    r"quarantine|triage budget|\btoken(s)? (cap|budget)\b)",re.I)
EGO_PAT=re.compile(r"\b(actually|as you know|you're wrong|you are wrong|our bad|no but)\b",re.I)
TICKET=re.compile(r"^FB-\d{8}-[a-z]+-[a-z0-9]{2,12}$")

def compose_reply(ticket, public_reply, checked_line, pr_link=None):
    """Builds the ONLY outbound shape. Any violation raises (never sends)."""
    if not TICKET.match(ticket or ""): raise ValueError("bad ticket id")
    body=(public_reply or "").strip()
    if not body: raise ValueError("empty public_reply")
    if LEAK_PAT.search(body): raise ValueError("outbound blocked: internal surface in public_reply")
    if EGO_PAT.search(body): raise ValueError("outbound blocked: defensive voice")
    lines=["Ticket "+ticket+"","",body,"","We checked: "+(checked_line or "on-chain state and the screen you described.")+".",
           "When a fix from your report ships, we send you the public PR link.","",SIGNATURE]
    if pr_link:
        if not re.match(r"^https://github\.com/FluxNimbusAi/\S+$",pr_link): raise ValueError("bad pr link")
        lines.insert(4,"Shipped: "+pr_link)
    mail="\n".join(lines)
    assert SIGNATURE in mail and "Ticket "+ticket in mail
    return mail

def selftest():
    cases=[("normal",("FB-20261205-bill-a1b2","The totals are fixed on our side now; thanks for the exact screenshot.","the bill 5 receipts",None),True),
           ("leak-key",("FB-20261205-bill-a1b2","Here is our api key 0xdeadbeefdeadbeef to verify.",None,None),False),
           ("tokenblob",("FB-20261205-bill-a1b2","token: "+"A46b"*12,None,None),False),
           ("ego",("FB-20261205-bill-a1b2","Actually, you are wrong about the flow.",None,None),False),
           ("badticket",("fb-20261205-bill","fine text",None,None),False),
           ("shipped",("FB-20261205-idea-c3d4","Your rounding catch shipped today.","Explorer census at bill 5",
                        "https://github.com/FluxNimbusAi/fluxnimbusai-web/pull/99"),True)]
    ok=True
    for name,(t,p,cl,pr),should in cases:
        try:
            m=compose_reply(t,p,cl,pr); got=("pass" if should else "FAIL")
            if not should: ok=False; got="LEAKED"
            print(f"  {name}: {got}  ({len(m)} chars)")
        except ValueError as e:
            print(f"  {name}: blocked -> {e}  ({'correct' if not should else 'WRONG-BLOCK'})")
            if should: ok=False
    print("SELFTEST:", "PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--selftest",action="store_true")
    if ap.parse_args().selftest: sys.exit(selftest())
