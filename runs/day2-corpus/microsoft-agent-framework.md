# Evidence report — microsoft-agent-framework

## [UNPROVEN] llms_txt
- Claim: Tool publishes an llms.txt at its domain root
- Checked against: llms.txt
- Source A: "llms.txt fetch status: 404"

## [UNPROVEN] server_card
- Claim: Server publishes a parseable MCP server card
- Checked against: server card
- Source A: "card fetch status: 404 (tried server-card.json, .well-known/mcp.json, server.json)"

## [DISAGREES] link_liveness
- Claim: Every evidence link resolves
- Checked against: docs + linked pages (directory listing record)
- Source A: "3 links checked"
- Source B: "dead: https://github.com/microsoft/agent-framework"
