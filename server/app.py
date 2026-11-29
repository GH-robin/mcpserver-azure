import json
import gradio as gr
from textblob import TextBlob

def sentiment_analysis(text: str) -> str:
    """
    Analyze the sentiment of the given text.
    Args:
        text (str): The text to analyze
    Returns:
        str: A JSON string with polarity, subjectivity, and assessment
    """

    s = TextBlob(text).sentiment
    if s.polarity > 0:
        assessment = "positive"
    elif s.polarity < 0:
        assessment = "negative"
    else:
        assessment = "neutral"
    return json.dumps({

        "polarity": round(s.polarity, 2),
        "subjectivity": round(s.subjectivity, 2),
        "assessment": assessment,
    })

demo = gr.Interface(
    fn=sentiment_analysis,
    inputs=gr.Textbox(placeholder="Enter text to analyze..."),
    outputs=gr.Textbox(),
    title="Text Sentiment Analysis",
    description="Analyze the sentiment of text using TextBlob",
)

if __name__ == "__main__":
    demo.launch(mcp_server=True)
