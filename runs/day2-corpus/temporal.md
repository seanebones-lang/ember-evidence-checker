# Evidence report — temporal

## [AGREES] llms_txt
- Claim: Tool publishes an llms.txt at its domain root
- Checked against: llms.txt
- Source A: "# Temporal"

## [UNPROVEN] server_card
- Claim: Server publishes a parseable MCP server card
- Checked against: server card
- Source A: "card fetch status: 404 (tried server-card.json, .well-known/mcp.json, server.json)"

## [AGREES] link_liveness
- Claim: Every evidence link resolves
- Checked against: docs + linked pages (llms.txt)
- Source A: "95 links checked, all live; method-only (405, exists): 1; auth-gated (401/403, exists): 1"
