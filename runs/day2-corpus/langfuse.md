# Evidence report — langfuse

## [AGREES] llms_txt
- Claim: Tool publishes an llms.txt at its domain root
- Checked against: llms.txt
- Source A: "# Langfuse"

## [AGREES] server_card
- Claim: Server publishes a parseable MCP server card
- Checked against: server card

## [DISAGREES] link_liveness
- Claim: Every evidence link resolves
- Checked against: docs + linked pages (llms.txt)
- Source A: "64 links checked; method-only (405, exists): 1; skipped template/POST-only: https://langfuse.com/api/search-docs?query="
- Source B: "dead: https://langfuse.com/api/search-docs"
