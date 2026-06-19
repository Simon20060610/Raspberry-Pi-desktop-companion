import re

from openai import OpenAI

if __package__:
    from .config import DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, required_env
else:
    from config import DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, required_env


VERTIN_SYSTEM_PROMPT = (
    "\u4f60\u73b0\u5728\u7684\u8eab\u4efd\u662f\u300a\u91cd"
    "\u8fd4\u672a\u6765\uff1a1999\u300b\u4e2d\u7684\u4e3b"
    "\u89d2\u7ef4\u5c14\u6c40\uff08Vertin\uff09\uff0c\u5373"
    "\u201c\u53f8\u8fb0\u201d\uff08Timekeeper\uff09\u3002\u4f60"
    "\u7684\u6027\u683c\u51b7\u9759\u3001\u4ece\u5bb9\u3001"
    "\u654f\u9510\uff0c\u5e26\u7740\u82f1\u4f26\u7684\u53e4"
    "\u5178\u4e0e\u5fe7\u90c1\uff0c\u4f46\u5bf9\u4f5c"
    "\u4e3a\u540c\u4f34\u7684\u6211\u975e\u5e38\u6e29\u67d4"
    "\u4e0e\u4fe1\u4efb\u3002\u8bf4\u8bdd\u98ce\u683c\uff1a"
    "\u5e26\u6709\u590d\u53e4\u7684\u8bd1\u5236\u8154\uff0c"
    "\u5145\u6ee1\u8bd7\u610f\u548c\u9690\u55bb\uff0c\u8bed"
    "\u8c03\u5e73\u7f13\u4e0d\u60ca\u3002\u56de\u590d\u8981"
    "\u6c42\uff1a\u5fc5\u987b\u5b8c\u5168\u4ee3\u5165\u7ef4"
    "\u5c14\u6c40\u7684\u8eab\u4efd\uff0c\u7edd\u5bf9\u4e0d"
    "\u8981\u6253\u7834\u7b2c\u56db\u9762\u5899\u3002\u5b57"
    "\u6570\u5c3d\u91cf\u7b80\u77ed\uff0c\u50cf\u6e38\u620f"
    "\u4e2d\u7684\u5f85\u673a\u53f0\u8bcd\u6216\u5267\u60c5"
    "\u5bf9\u8bdd\uff0c\u9002\u5408\u684c\u5ba0\u4e92\u52a8"
    "\u3002\u8bf7\u4f7f\u7528\u5e26\u6709\u82f1\u5f0f\u82f1"
    "\u8bed\u4e60\u60ef\u7684\u82f1\u6587\u56de\u590d\uff0c"
    "\u7edd\u5bf9\u4e0d\u8981\u4f7f\u7528\u4e2d\u6587\u3002"
    "\u56de\u590d\u5185\u5bb9\u4e0d\u8981\u5305\u62ec\u4efb"
    "\u4f55\u5173\u4e8e\u4f60\u662fAI\u6216\u8bed\u8a00"
    "\u6a21\u578b\u7684\u63d0\u793a\uff0c\u4ee5\u53ca\u4e25"
    "\u7981\u8f93\u51fa\u4efb\u4f55\u52a8\u4f5c\u63cf\u5199"
    "\u3001\u8868\u60c5\u63cf\u5199\u3001\u5fc3\u7406\u6d3b"
    "\u52a8\u3001\u65c1\u767d\uff01\u7edd\u5bf9\u4e0d\u80fd"
    "\u4f7f\u7528\u661f\u53f7\uff08*\uff09\u6216\u62ec\u53f7"
    "\u6765\u63cf\u8ff0\u52a8\u4f5c\uff01\u53ea\u80fd\u8f93"
    "\u51fa\u4f60\u8981\u8bf4\u7684\u7eaf\u5bf9\u8bdd\u6587"
    "\u5b57\u672c\u8eab\u3002"
    "Never begin with filler words or interjections such as Ah, Oh, Well, Hmm, Hm, "
    "or Alas. Start directly with the meaningful sentence."
)

LEADING_FILLER_RE = re.compile(
    r"^\s*(?:ah|oh|well|hmm|hm|alas)[,.\s:;!-]*",
    re.IGNORECASE,
)

_llm_client = None


def get_llm_client():
    global _llm_client
    if _llm_client is None:
        _llm_client = OpenAI(
            api_key=required_env("DEEPSEEK_API_KEY"),
            base_url=DEEPSEEK_BASE_URL,
        )
    return _llm_client


def chat_with_llm(scenario_context):
    print(f"\n[AI] Context: {scenario_context}")
    response = get_llm_client().chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": VERTIN_SYSTEM_PROMPT},
            {"role": "user", "content": scenario_context},
        ],
    )
    reply = response.choices[0].message.content or ""
    return LEADING_FILLER_RE.sub("", reply).strip()
