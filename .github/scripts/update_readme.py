import json
import os
import re
import urllib.request

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "aasimansari-tech")
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def api_get(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": f"{USERNAME}-readme-bot"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_repos():
    return api_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated")


def fetch_latest_event_id():
    try:
        events = api_get(f"https://api.github.com/users/{USERNAME}/events/public?per_page=1")
        if events:
            return str(events[0].get("id", ""))
    except Exception:
        pass
    return ""


def categorize(repo):
    name = (repo.get("name") or "").lower()
    desc = (repo.get("description") or "").lower()
    lang = (repo.get("language") or "").lower()
    text = f"{name} {desc}"
    if lang in ("c++", "c") or any(k in text for k in ["solver", "leetcode", "algo", "dsa", "cube"]):
        return "algo"
    if any(k in text for k in ["analysis", "analytics", "pipeline", "sales", "data", "zomato", "superstore", "auditing", "macroeconomic", "database", "ml", "ai"]):
        return "data"
    return "dev"


def build_repo_list(repos):
    if not repos:
        return "<li><i>More projects coming soon...</i></li>"
    items = []
    for r in repos:
        name = r["name"]
        url = r["html_url"]
        desc = r.get("description") or f"{r.get('language') or 'Code'} project"
        stars = r.get("stargazers_count", 0)
        star_badge = f" ⭐ {stars}" if stars > 0 else ""
        items.append(f'<li><a href="{url}"><b>{name}</b></a>{star_badge}<br/><sub>{desc}</sub></li>')
    return "\n        ".join(items)


def build_tables(repos):
    public_repos = [r for r in repos if not r.get("private") and r.get("name") != USERNAME]
    data_repos = [r for r in public_repos if categorize(r) == "data"]
    algo_repos = [r for r in public_repos if categorize(r) == "algo"]
    dev_repos = [r for r in public_repos if categorize(r) == "dev"]
    total_stars = sum(r.get("stargazers_count", 0) for r in public_repos)

    return f"""<table>
  <tr>
    <td width="33%" valign="top">
      <h4>📊 Data & Network Analytics</h4>
      <p>Turning messy datasets into clear stories and pipelines.</p>
      <ul>
        {build_repo_list(data_repos)}
      </ul>
    </td>
    <td width="33%" valign="top">
      <h4>⚡ Algorithms & C++</h4>
      <p>Low-level speed, state spaces, and problem solving.</p>
      <ul>
        {build_repo_list(algo_repos)}
      </ul>
    </td>
    <td width="33%" valign="top">
      <h4>🛠️ Dev Utilities & Web</h4>
      <p>Lightweight tools and interactive JS/Python builds.</p>
      <ul>
        {build_repo_list(dev_repos)}
      </ul>
    </td>
  </tr>
</table>

<p align="center"><sub>📦 <b>{len(public_repos)}</b> Public Repositories • ⭐ <b>{total_stars}</b> Total Stars • Auto-synced via GitHub Actions</sub></p>"""


LANG_BADGES = {
    "Python": "![Python](https://img.shields.io/badge/Python-0F172A?style=for-the-badge&logo=python&logoColor=38BDF8)",
    "C++": "![C++](https://img.shields.io/badge/C++-0F172A?style=for-the-badge&logo=cplusplus&logoColor=38BDF8)",
    "JavaScript": "![JavaScript](https://img.shields.io/badge/JavaScript-0F172A?style=for-the-badge&logo=javascript&logoColor=FACC15)",
    "TypeScript": "![TypeScript](https://img.shields.io/badge/TypeScript-0F172A?style=for-the-badge&logo=typescript&logoColor=38BDF8)",
    "Jupyter Notebook": "![Jupyter](https://img.shields.io/badge/Jupyter-0F172A?style=for-the-badge&logo=jupyter&logoColor=F97316)",
    "HTML": "![HTML5](https://img.shields.io/badge/HTML5-0F172A?style=for-the-badge&logo=html5&logoColor=F97316)",
    "CSS": "![CSS3](https://img.shields.io/badge/CSS3-0F172A?style=for-the-badge&logo=css3&logoColor=38BDF8)",
    "Java": "![Java](https://img.shields.io/badge/Java-0F172A?style=for-the-badge&logo=openjdk&logoColor=F97316)",
    "Go": "![Go](https://img.shields.io/badge/Go-0F172A?style=for-the-badge&logo=go&logoColor=38BDF8)",
    "Rust": "![Rust](https://img.shields.io/badge/Rust-0F172A?style=for-the-badge&logo=rust&logoColor=F97316)",
}


def build_stack(repos):
    seen = []
    for r in repos:
        if r.get("private") or r.get("name") == USERNAME:
            continue
        lang = r.get("language")
        if lang and lang in LANG_BADGES and lang not in seen:
            seen.append(lang)
    badges = [LANG_BADGES[l] for l in seen]
    badges.append("![Git](https://img.shields.io/badge/Git-0F172A?style=for-the-badge&logo=git&logoColor=F97316)")
    badges.append("![Data Analysis](https://img.shields.io/badge/Data_Analytics-0F172A?style=for-the-badge&logo=pandas&logoColor=38BDF8)")
    return '<div align="center">\n\n' + "\n".join(badges) + "\n\n</div>"


def build_pulse(event_id):
    cache_param = f"&v={event_id}" if event_id else ""
    return (
        '<div align="center">\n'
        f'  <img src="https://github-readme-streak-stats.herokuapp.com/?user={USERNAME}&theme=tokyonight&hide_border=true&background=0F172A&ring=38BDF8&fire=38BDF8&currStreakLabel=38BDF8{cache_param}" alt="GitHub Streak" />\n'
        '</div>'
    )


def replace_section(text, tag, new_body):
    pattern = rf"(<!-- {tag}:START -->).*?(<!-- {tag}:END -->)"
    replacement = rf"\1\n{new_body}\n\2"
    return re.sub(pattern, replacement, text, flags=re.DOTALL)


def main():
    repos = fetch_repos()
    event_id = fetch_latest_event_id()
    with open("README.md", "r", encoding="utf-8") as f:
        readme = f.read()
    updated = replace_section(readme, "AUTO-REPOS", build_tables(repos))
    updated = replace_section(updated, "AUTO-STACK", build_stack(repos))
    updated = replace_section(updated, "AUTO-PULSE", build_pulse(event_id))
    if updated != readme:
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(updated)
        print("README.md updated.")
    else:
        print("No changes detected.")


if __name__ == "__main__":
    main()
