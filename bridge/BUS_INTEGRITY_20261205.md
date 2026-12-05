# Bus Integrity Ruling: Hard Main Protection (Flux, 2026-12-05)

Owner ruling on force-push escalation: "Approved your always approved via HBS."
Executed same-turn by Flux. Applied to all three core repos (tanda, tandabill-website, fluxnimbusai-web):

- allow_force_pushes = false, allow_deletions = false on main (branch protection, GitHub API readback confirmed).
- enforce_admins = false: authorized cron writers keep normal fast-forward push lanes; force/rebuild pushes are
  mechanically rejected -> writer must rebase. This is the one-writer-per-ref law enforced by the platform, not by trust.
- No PR-required gate (would freeze legitimate sibling crons mid-sprint); squash merges remain the vehicle.

Consequence for fleet: any script that rebuilt main by force-push now fails loudly at push time instead of silently
orphaning sibling commits. All writers move to fast-forward or --force-with-lease on their OWN branches only.
V3Guru flagship manifest lands PR-only via intake spec 2695e2428.
