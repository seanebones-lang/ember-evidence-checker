# Evidence report — sample/sample-tool

## [DISAGREES] llms_txt
- Claim: Every tool named in llms.txt appears in the docs
- Checked against: llms.txt vs docs
- Source A: "alpha_search, beta_write"
- Source B: "missing from docs: beta_write"

## [AGREES] server_card
- Claim: Server card name and version match the docs
- Checked against: server card vs docs
- Source A: "sample/sample-tool 1.2.0"

## [DISAGREES] live_tools
- Claim: Every live tool is documented
- Checked against: tools endpoint vs docs
- Source A: "alpha_search, gamma_hidden"
- Source B: "exposed but undocumented: gamma_hidden"

## [DISAGREES] registry_agreement
- Claim: Registry name/version agree with the server card
- Checked against: registry vs server card
- Source A: "registry: sample/sample-tool 1.1.0"
- Source B: "card: sample/sample-tool 1.2.0"

## [DISAGREES] pricing
- Claim: Price figures agree across published surfaces
- Checked against: homepage / llms.txt / registry
- Source A: "homepage: $49; llms_txt: $59"

## [AGREES] badge_claims
- Claim: Badge/verification claims link to live evidence
- Checked against: homepage + evidence links
- Source A: "https://fixture.invalid/trust.html"

## [AGREES] link_liveness
- Claim: Every evidence link resolves
- Checked against: docs + linked pages
- Source A: "1 links checked, all live"

## [DISAGREES] version_consistency
- Claim: Version agrees across surfaces
- Checked against: card / registry / readme
- Source A: "server card: 1.2.0; registry: 1.1.0; readme: 1.2.0"

## [AGREES] identity
- Claim: Publisher identity agrees across surfaces
- Checked against: server card vs registry
- Source A: "publisher: sample"

## [AGREES] freshness
- Claim: Tool claims to be actively maintained
- Checked against: homepage / readme
- Source A: "latest date found: 2026-11-01 (claim reported as found; age judged by the reader)"
