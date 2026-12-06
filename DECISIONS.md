# Open decisions

Updated 2026-12-06. The same items are on the decision docket (card ids in brackets); answer on either. Recommendations are Claude's, not decisions. Answered items are recorded in the decisions tables of `AI_USE.md` (round 17 holds the round-16 cards).

## F1. Stakeholder [r16-stakeholder]

The rubric needs a named user. Options: (a) a credit analyst at a fixed-income investor lending to AI infrastructure builders (rec: the label is a bankruptcy, and lenders carry that loss when capex outruns internal cash); (b) an equity analyst sizing exposure to the build-out; (c) a financial-stability analyst at a regulator watching the build-out's debt. `docs/framing.md` uses (a) until this is answered.

## L3. Team name and roles [r17-team]

Members recorded: Jean, Tedo, Giovanni, Eleonora. Still needed: the team name (for `TeamName_Capstone_Final_Package.pdf`) and each member's role, for the contribution statements.

## D1. Construction in progress for the AI-era hyperscalers and chip firms [r17-cip-dims]

`cip` is filled for 32 of 179 AI-era firm-years. Meta, Microsoft, Amazon, Equinix, Digital Realty, CoreWeave and the chip firms report construction in progress only as a dimensional XBRL fact, which the companyfacts API leaves out. Options: (a) leave `cip` as it is and keep it out of the model (rec: the model's features do not use it, and `ppe_gross` already includes it in both eras); (b) read the dimensional facts from each 10-K's XBRL instance, about 40 more downloads.
