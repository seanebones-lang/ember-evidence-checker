# Evidence report — e2b

## [AGREES] llms_txt
- Claim: Tool publishes an llms.txt at its domain root
- Checked against: llms.txt
- Source A: "# E2B"

## [UNPROVEN] server_card
- Claim: Server publishes a parseable MCP server card
- Checked against: server card
- Source A: "card fetch status: 404 (tried server-card.json, .well-known/mcp.json, server.json)"

## [DISAGREES] link_liveness
- Claim: Every evidence link resolves
- Checked against: docs + linked pages (llms.txt)
- Source A: "29 links checked"
- Source B: "dead: https://api.e2b.app"
