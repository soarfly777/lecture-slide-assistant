import os
from dotenv import load_dotenv

load_dotenv()


def ping_gemini() -> None:
    from google import genai

    model = os.getenv("GEMINI_MODEL") or "gemini-2.5-flash"
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    res = client.models.generate_content(
        model=model, contents="「OK」とだけ返してください。"
    )
    print(f"[Gemini] model={model} reply={res.text.strip()}")


def ping_tavily() -> None:
    from tavily import TavilyClient

    client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    res = client.search("git branch official documentation", max_results=1)
    for r in res.get("results", []):
        print(f"[Tavily] {r['title']} {r['url']}")


if __name__ == "__main__":
    for fn in (ping_gemini, ping_tavily):
        try:
            fn()
        except Exception as e:
            print(f"[ERROR] {fn.__name__}: {type(e).__name__}: {e}")
            