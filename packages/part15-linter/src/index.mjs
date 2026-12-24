/**
 * Part 15 Linter - Regulatory compliance checker for financial products
 */

export function lintPart15(input) {
  const findings = [];
  
  // P15-CUSTODY: Check for refundExpired with 72h rescue requirement
  if (input.refundExpired && !input.rescueWindow?.includes('72h')) {
    findings.push({
      rule: 'P15-CUSTODY',
      severity: 'high',
      message: 'Refund expired without 72-hour rescue window'
    });
  }
  
  // P15-PASSIVE: Flag yield/APY/dividend/staking payouts
  const passiveIndicators = ['apy', 'apr', 'yield', 'guaranteed', 'dividend', 'staking'];
  for (const indicator of passiveIndicators) {
    if (input.description?.toLowerCase().includes(indicator)) {
      findings.push({
        rule: 'P15-PASSIVE',
        severity: 'medium',
        message: `Passive income indicator detected: ${indicator}`
      });
    }
  }
  
  // P15-PII: Check for sensitive data in public schemas/KV
  const piiFields = ['email', 'reply_email', 'handle', 'client_ip', 'x_forwarded_for', 
                     'private_key', 'claim_secret'];
  for (const field of piiFields) {
    if (input.publicSchema?.includes(field) || input.kv?.includes(field)) {
      findings.push({
        rule: 'P15-PII',
        severity: 'high',
        message: `Sensitive field ${field} found in public schema`
      });
    }
  }
  
  return {
    ok: findings.length === 0,
    verdict: findings.length === 0 ? 'PASS' : 'FAIL',
    rules_checked: 3,
    findings,
    notice: "engineering audit aid, not legal advice",
    advisory_url: "https://fluxnimbusai.com/api/advisory",
    pii_bytes: 0
  };
}
