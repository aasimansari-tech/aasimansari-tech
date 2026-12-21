from datetime import datetime, timedelta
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


def fetch_contributions_stats():
    try:
        url = f"https://github.com/users/{USERNAME}/contributions"
        req = urllib.request.Request(url, headers={"User-Agent": f"{USERNAME}-readme-bot"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            html = resp.read().decode("utf-8", errors="replace")
    except Exception:
        return None

    m_total = re.search(r"<h2[^>]*>\s*(\d[\d,]*)\s+contributions?", html, flags=re.IGNORECASE)
    if not m_total:
        m_total = re.search(r"(\d[\d,]*)\s+contributions?\s+in\s+the\s+last\s+year", html, flags=re.IGNORECASE)
    if not m_total:
        return None
    total = int(m_total.group(1).replace(",", ""))

    day_map = {}
    for td in re.findall(r"<td\b[^>]*>", html):
        dm = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', td)
        lm = re.search(r'data-level="(\d+)"', td)
        if dm and lm:
            day_map[dm.group(1)] = int(lm.group(1))

    if not day_map:
        return None

    sorted_dates = sorted(day_map.keys())
    active_dates = [datetime.strptime(d, "%Y-%m-%d").date() for d in sorted_dates if day_map[d] > 0]

    def fmt_date(d):
        return f"{d.strftime('%b')} {d.day}"

    if not active_dates:
        return {
            "total": total,
            "total_range": "Past Year",
            "current_streak": 0,
            "current_range": "No active streak",
            "longest_streak": 0,
            "longest_range": "No streak yet",
        }

    total_range = f"{fmt_date(active_dates[0])} - Present"

    longest_len = 0
    longest_start = longest_end = active_dates[0]
    run_len = 0
    run_start = active_dates[0]
    prev_d = None
    for d in active_dates:
        if prev_d is not None and (d - prev_d).days == 1:
            run_len += 1
        else:
            run_len = 1
            run_start = d
        if run_len >= longest_len:
            longest_len = run_len
            longest_start = run_start
            longest_end = d
        prev_d = d

    cal_end = datetime.strptime(sorted_dates[-1], "%Y-%m-%d").date()
    curr_end = cal_end if day_map.get(cal_end.isoformat(), 0) > 0 else (cal_end - timedelta(days=1))
    curr_len = 0
    curr_start = curr_end
    probe = curr_end
    while day_map.get(probe.isoformat(), 0) > 0:
        curr_len += 1
        curr_start = probe
        probe -= timedelta(days=1)

    return {
        "total": total,
        "total_range": total_range,
        "current_streak": curr_len,
        "current_range": f"{fmt_date(curr_start)} - {fmt_date(curr_end)}" if curr_len > 0 else "0 days",
        "longest_streak": longest_len,
        "longest_range": f"{fmt_date(longest_start)} - {fmt_date(longest_end)}",
    }


def generate_pulse_svg(stats):
    os.makedirs("assets", exist_ok=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" role="img" aria-label="GitHub Streak Stats">
  <rect x="0.5" y="0.5" width="494" height="194" rx="10" fill="#0F172A" stroke="#1E293B" />
  <line x1="165" y1="28" x2="165" y2="167" stroke="#334155" stroke-width="1" />
  <line x1="330" y1="28" x2="330" y2="167" stroke="#334155" stroke-width="1" />

  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" text-anchor="middle">
    <text x="82.5" y="88" font-size="28" font-weight="700" fill="#38BDF8">{stats["total"]:,}</text>
    <text x="82.5" y="120" font-size="14" font-weight="600" fill="#38BDF8">Total Contributions</text>
    <text x="82.5" y="144" font-size="12" fill="#94A3B8">{stats["total_range"]}</text>

    <circle cx="247.5" cy="70" r="32" fill="none" stroke="#38BDF8" stroke-width="4.5" />
    <circle cx="247.5" cy="38" r="10" fill="#0F172A" />
    <path d="M247.5 29c1.2 2.9 4.5 5 4.5 8.5a4.5 4.5 0 0 1-9 0c0-2.1 1-3.9 2.3-5.2-.1 1.4.7 2.2 1.4 2.4-.5-1.8.2-3.9.8-5.7z" fill="#38BDF8" />
    <text x="247.5" y="79" font-size="28" font-weight="700" fill="#F8FAFC">{stats["current_streak"]}</text>
    <text x="247.5" y="126" font-size="14" font-weight="700" fill="#38BDF8">Current Streak</text>
    <text x="247.5" y="148" font-size="12" fill="#94A3B8">{stats["current_range"]}</text>

    <text x="412.5" y="88" font-size="28" font-weight="700" fill="#38BDF8">{stats["longest_streak"]}</text>
    <text x="412.5" y="120" font-size="14" font-weight="600" fill="#38BDF8">Longest Streak</text>
    <text x="412.5" y="144" font-size="12" fill="#94A3B8">{stats["longest_range"]}</text>
  </g>
</svg>
"""
    with open("assets/pulse.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    return True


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


def build_pulse(stats, event_id):
    if stats and generate_pulse_svg(stats):
        return (
            '<div align="center">\n'
            f'  <img src="./assets/pulse.svg?v={stats["total"]}_{stats["current_streak"]}" alt="GitHub Streak" />\n'
            '</div>'
        )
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
    stats = fetch_contributions_stats()
    with open("README.md", "r", encoding="utf-8") as f:
        readme = f.read()
    updated = replace_section(readme, "AUTO-REPOS", build_tables(repos))
    updated = replace_section(updated, "AUTO-STACK", build_stack(repos))
    updated = replace_section(updated, "AUTO-PULSE", build_pulse(stats, event_id))
    if updated != readme:
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(updated)
        print("README.md updated.")
    else:
        print("No changes detected.")


if __name__ == "__main__":
    main()
