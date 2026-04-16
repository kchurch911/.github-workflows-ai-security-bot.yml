import os
import re
import requests
import openai

# 환경 변수
openai.api_key = os.getenv("OPENAI_API_KEY")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
REPO = os.getenv("GITHUB_REPOSITORY")

# 1. 민감정보 패턴 정의
PATTERNS = {
    "API Key": r"(api_key|apikey|API_KEY|token|secret)[\s=:\"]+[\w-]{16,}",
    "Password": r"(password|passwd|pwd)[\s=:\"]+.+",
}

def scan_repository():
    alerts = []
    for root, _, files in os.walk("."):
        for f in files:
            path = os.path.join(root, f)
            if ".git" in path or "ai_security_bot.py" in path:
                continue

            try:
                content = open(path, "r", errors="ignore").read()
            except:
                continue

            for name, pattern in PATTERNS.items():
                if re.search(pattern, content):
                    alerts.append({"type": name, "file": path})
    return alerts

def ask_ai(alerts):
    text = "\n".join([f"- {a['type']} in {a['file']}" for a in alerts])
    prompt = f"""
다음 GitHub 저장소에서 발견된 보안 문제를 분석해줘.

요구사항:
1) 어떤 위험인지 설명
2) 왜 위험한지
3) 어떻게 고쳐야 하는지 (단계별)
4) 초보 개발자도 이해할 수 있게 한국어로 설명

발견된 항목:
{text}
"""

    resp = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )
    return resp["choices"][0]["message"]["content"]

def create_issue(title, body):
    url = f"https://api.github.com/repos/{REPO}/issues"
    headers = {"Authorization": f"token {GITHUB_TOKEN}"}
    data = {"title": title, "body": body}
    r = requests.post(url, json=data, headers=headers)
    print("Issue status:", r.status_code, r.text)

def main():
    alerts = scan_repository()

    if not alerts:
        print("No security issues found.")
        return

    ai_report = ask_ai(alerts)
    create_issue("🚨 AI Security Alert Detected", ai_report)

if __name__ == "__main__":
    main()
