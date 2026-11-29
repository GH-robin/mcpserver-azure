# mcpserver-azure

A remote **MCP server** (sentiment analysis) deployed on **Azure Container Apps** and called from two different MCP hosts: **Claude.ai** (custom connector) and a **custom smolagents agent** running on Azure with a Microsoft Foundry model. Both hosts return identical results, which shows the point of MCP: build a tool once and use it from any client.

Built entirely in the browser (GitHub Codespaces + Azure portal), based on the Hugging Face MCP Course, Unit 2. AWS version: [mcpserver-aws](https://github.com/GH-robin/mcpserver-aws).

## Architecture

```mermaid
flowchart LR
    U[User] --> H1[Claude.ai<br/>custom connector]
    U -- Entra ID sign-in --> H2[mcp-client<br/>Container App<br/>smolagents + Gradio]
    H1 -- Streamable HTTP --> S[mcp-sentiment<br/>Container App<br/>Gradio + TextBlob]
    H2 -- Streamable HTTP --> S
    H2 -- OpenAI-compatible /openai/v1/ --> L[Microsoft Foundry<br/>gpt-4.1-mini]
    D[Codespaces] -- docker push --> R[Azure Container Registry]
    R --> S & H2
```

| Component | Implementation |
|---|---|
| MCP server | Gradio `mcp_server=True` exposing `sentiment_analysis(text)` → `{polarity, subjectivity, assessment}` (TextBlob, English only) |
| Host 1 | Claude.ai custom connector (Streamable HTTP, tool calls approved per use) |
| Host 2 | smolagents `CodeAgent` + `MCPClient`, Gradio chat UI, protected by Container Apps built-in auth (Microsoft Entra ID) |
| LLM | `gpt-4.1-mini` on Foundry (Global Standard, pay per token) via the OpenAI-compatible v1 endpoint |
| Hosting | Container Apps (Consumption), **min 0 / max 1** replicas |

## Results

| Input | polarity | subjectivity | assessment |
|---|---|---|---|
| I really enjoyed this MCP course, it was super helpful! | 0.46 | 0.68 | positive |
| This course was boring and confusing. | −0.65 | 0.70 | negative |
| The course has five units. | 0.0 | 0.0 | neutral |

Claude.ai, the custom agent, and the original Hugging Face Space all return the same values.

## Design decisions

- **Max replicas = 1**: Gradio keeps MCP sessions, and the client keeps conversation history (`reset=False`), in memory.
- **Scale to zero**: almost no cost when idle. The trade-off is a cold start, so wake the server before connecting.
- **No secrets in code or images**: the Foundry key is a Container Apps secret referenced as an environment variable. URLs and model names also come from environment variables.
- **Reproducible dev environment**: the devcontainer is pinned to `python:3.12-bookworm` (the unpinned image moved to Debian trixie and broke the features).
- **Model choice**: `gpt-4.1-mini` serverless. The Hugging Face–hosted `gpt-oss-120b` in the Foundry catalog runs on managed GPU compute and would be billed per VM.

## The hard bug: Claude.ai could not connect

1. Claude.ai strips the trailing `/` from the connector URL.
2. Gradio answers with a `307` redirect to `/gradio_api/mcp/`.
3. Behind the Container Apps TLS-terminating proxy, Gradio built the `Location` header as **`http://`**, and the HTTPS-only ingress then failed the request.

The cause was isolated with `curl -i -X POST` against both URL forms. The fix was one environment variable, **`FORWARDED_ALLOW_IPS=*`**, so that Gradio trusts `X-Forwarded-Proto`. It now ships in the Dockerfile.

## Run it

```bash
# server
docker build -t <acr>.azurecr.io/mcp-sentiment:v1 ./server && docker push <acr>.azurecr.io/mcp-sentiment:v1
# client (needs MCP_SERVER_URL, FOUNDRY_ENDPOINT, FOUNDRY_MODEL, FOUNDRY_API_KEY)
docker build -t <acr>.azurecr.io/mcp-client:v1 ./client && docker push <acr>.azurecr.io/mcp-client:v1
```

Create two Container Apps with ingress on port 7860 and scale 0–1. Add the Foundry key as a secret, then enable Entra ID authentication on `mcp-client`. For Claude.ai, add a custom connector pointing to `https://<server-fqdn>/gradio_api/mcp/`.

**Possible improvements:** use managed identity for ACR pull and Foundry instead of the ACR admin user and an API key, and add authentication to the MCP server itself.
