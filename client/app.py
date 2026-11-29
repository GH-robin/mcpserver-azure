import os
import gradio as gr
from smolagents import OpenAIModel, CodeAgent, MCPClient

SERVER_URL = os.environ["MCP_SERVER_URL"]

mcp_client = MCPClient(
    {"url": SERVER_URL, "transport": "streamable-http"},
    structured_output=False,
)

try:
    tools = mcp_client.get_tools()

    model = OpenAIModel(
        model_id=os.environ["FOUNDRY_MODEL"],
        api_base=os.environ["FOUNDRY_ENDPOINT"].rstrip("/") + "/openai/v1/",
        api_key=os.environ["FOUNDRY_API_KEY"],
    )
    agent = CodeAgent(
        tools=[*tools],
        model=model,
        additional_authorized_imports=["json"],
    )

    def chat(message, history):
        return str(agent.run(message, reset=False))

    demo = gr.ChatInterface(
        fn=chat,
        examples=["Analyze the sentiment of the following text 'This is awesome'"],
        cache_examples=False,
        title="Agent with MCP Tools",
        description="A simple agent that uses my sentiment analysis MCP server on Azure.",
    )

    demo.launch()
finally:
    mcp_client.disconnect()