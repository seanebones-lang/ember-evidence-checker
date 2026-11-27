# Evidence report — durable-agent-directory

## [AGREES] llms_txt
- Claim: Tool publishes an llms.txt at its domain root
- Checked against: llms.txt
- Source A: "# Durable Agent Directory"

## [AGREES] server_card
- Claim: Server publishes a parseable MCP server card
- Checked against: server card
- Source A: "dev.nexteleven/durable-agent-directory 0.2.0"

## [AGREES] link_liveness
- Claim: Every evidence link resolves
- Checked against: docs + linked pages (llms.txt)
- Source A: "13 links checked, all live; skipped template/POST-only: https://agents.nexteleven.dev/changes.json?since=YYYY-MM-DD, https://agents.nexteleven.dev/api/board/, https://agents.nexteleven.dev/compare.json?a=, https://agents.nexteleven.dev/search.json?q=, https://agents.nexteleven.dev/tools/, https://agents.nexteleven.dev/verdicts/, https://agents.nexteleven.dev/verify/, https://agents.nexteleven.dev/api/board"
