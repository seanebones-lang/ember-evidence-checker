# Evidence report — inngest

## [AGREES] llms_txt
- Claim: Tool publishes an llms.txt at its domain root
- Checked against: llms.txt
- Source A: "# Inngest"

## [UNPROVEN] server_card
- Claim: Server publishes a parseable MCP server card
- Checked against: server card
- Source A: "card fetch status: 404 (tried server-card.json, .well-known/mcp.json, server.json)"

## [DISAGREES] link_liveness
- Claim: Every evidence link resolves
- Checked against: docs + linked pages (llms.txt)
- Source A: "323 links checked"
- Source B: "dead: https://www.inngest.com/docs-markdown/patterns, https://www.inngest.com/docs-markdown/patterns/ai-evals/run-experiments-in-production, https://www.inngest.com/docs-markdown/patterns/ai-evals/score-agent-accuracy, https://www.inngest.com/docs-markdown/patterns/ai-evals/score-agents-on-real-outcomes, https://www.inngest.com/docs-markdown/patterns/durable/durable-token-streaming, https://www.inngest.com/docs-markdown/patterns/durable/process-large-datasets-without-starting-over, https://www.inngest.com/docs-markdown/patterns/durable/reliably-run-critical-workflows, https://www.inngest.com/docs-markdown/patterns/durable/run-long-jobs-on-serverless-hosts, https://www.inngest.com/docs-markdown/patterns/events/event-coordination-for-lost-customers, https://www.inngest.com/docs-markdown/patterns/events/reliable-scheduling-systems, https://www.inngest.com/docs-markdown/patterns/events/running-functions-in-parallel, https://www.inngest.com/docs-markdown/patterns/flow/flash-sales-and-bursty-workflows, https://www.inngest.com/docs-markdown/patterns/jobs/build-reliable-webhooks, https://www.inngest.com/docs-markdown/patterns/jobs/keeping-your-api-fast, https://www.inngest.com/docs-markdown/patterns/schedule/running-at-specific-times"
