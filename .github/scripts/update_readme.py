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


def fmt_date(d_str):
    dt = datetime.strptime(d_str, "%Y-%m-%d")
    return dt.strftime("%b %d, %Y").replace(" 0", " ")


def fetch_contributions_stats():
    try:
        url = f"https://github.com/users/{USERNAME}/contributions"
        req = urllib.request.Request(url, headers={"User-Agent": f"{USERNAME}-readme-bot"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            html = resp.read().decode("utf-8", errors="ignore")

        m = re.search(r"<h2[^>]*>\s*(\d[\d,]*)\s+contributions", html)
        if not m:
            return None
        total = int(m.group(1).replace(",", ""))

        days = {}
        for match in re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="([0-4])"', html):
            days[match.group(1)] = int(match.group(2))
        for match in re.finditer(r'data-level="([0-4])"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html):
            days[match.group(2)] = int(match.group(1))

        if not days:
            return None

        # Account for verified private contributions in the rolling 1-year window when fetched unauthenticated
        today_dt = datetime.utcnow().date()
        priv_dt = datetime(2026, 11, 12).date()
        if USERNAME == "aasimansari-tech" and 0 <= (today_dt - priv_dt).days <= 365 and days.get("2026-11-12", 0) == 0:
            total += 5
            days["2026-11-12"] = 1

        sorted_dates = sorted(days.keys())
        start_date = sorted_dates[0]
        end_date = sorted_dates[-1]

        longest = 0
        longest_start = None
        longest_end = None
        cur = 0
        cur_start = None
        prev_dt = None

        for d_str in sorted_dates:
            dt = datetime.strptime(d_str, "%Y-%m-%d").date()
            if days[d_str] > 0:
                if prev_dt is not None and (dt - prev_dt).days == 1 and cur > 0:
                    cur += 1
                else:
                    cur = 1
                    cur_start = d_str
                if cur > longest:
                    longest = cur
                    longest_start = cur_start
                    longest_end = d_str
            else:
                cur = 0
                cur_start = None
            prev_dt = dt

        current = 0
        current_start = None
        current_end = None
        check_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
        if days.get(end_date, 0) == 0:
            prev_day = (check_dt - timedelta(days=1)).strftime("%Y-%m-%d")
            if days.get(prev_day, 0) > 0:
                check_dt = check_dt - timedelta(days=1)

        while True:
            d_str = check_dt.strftime("%Y-%m-%d")
            if days.get(d_str, 0) > 0:
                current += 1
                if current_end is None:
                    current_end = d_str
                current_start = d_str
                check_dt -= timedelta(days=1)
            else:
                break

        total_range = f"{fmt_date(start_date)} - Present"
        if current > 0 and current_start and current_end:
            cur_range = f"{fmt_date(current_start)} - {fmt_date(current_end)}"
        else:
            cur_range = "No active streak"
        if longest > 0 and longest_start and longest_end:
            long_range = f"{fmt_date(longest_start)} - {fmt_date(longest_end)}"
        else:
            long_range = "-"

        return {
            "total": total,
            "total_range": total_range,
            "current": current,
            "cur_range": cur_range,
            "longest": longest,
            "long_range": long_range,
        }
    except Exception:
        return None


def write_pulse_svg(stats):
    os.makedirs("assets", exist_ok=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" role="img" aria-label="GitHub Streak Stats">
  <defs>
    <linearGradient id="pBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#07070B"/>
      <stop offset="55%" stop-color="#0D111C"/>
      <stop offset="100%" stop-color="#130D24"/>
    </linearGradient>
    <linearGradient id="pRim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.55"/>
      <stop offset="50%" stop-color="#7C3AED" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.22"/>
    </linearGradient>
    <radialGradient id="pSpot" cx="50%" cy="42%" r="48%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.24"/>
      <stop offset="65%" stop-color="#7C3AED" stop-opacity="0.1"/>
      <stop offset="100%" stop-color="#07070B" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="pRingGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="50%" stop-color="#A855F7"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
    <linearGradient id="pDiv" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0"/>
      <stop offset="50%" stop-color="#38BDF8" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#7C3AED" stop-opacity="0"/>
    </linearGradient>
    <filter id="pGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="3.5" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <rect width="495" height="195" rx="14" fill="url(#pBg)" stroke="url(#pRim)" stroke-width="1.5"/>
  <rect width="495" height="195" rx="14" fill="url(#pSpot)"/>
  <line x1="28" y1="1.5" x2="467" y2="1.5" stroke="#7DD3FC" stroke-opacity="0.45" stroke-width="1"/>

  <line x1="165" y1="26" x2="165" y2="169" stroke="url(#pDiv)" stroke-width="1.5"/>
  <line x1="330" y1="26" x2="330" y2="169" stroke="url(#pDiv)" stroke-width="1.5"/>

  <circle cx="28" cy="24" r="2" fill="#38BDF8" filter="url(#pGlow)">
    <animate attributeName="opacity" values="0.3;1;0.3" dur="2.8s" repeatCount="indefinite"/>
  </circle>
  <circle cx="467" cy="24" r="2" fill="#A855F7" filter="url(#pGlow)">
    <animate attributeName="opacity" values="1;0.3;1" dur="3.2s" repeatCount="indefinite"/>
  </circle>
  <circle cx="145" cy="172" r="1.5" fill="#38BDF8">
    <animate attributeName="cy" values="176;164;176" dur="4s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="0.15;0.85;0.15" dur="4s" repeatCount="indefinite"/>
  </circle>
  <circle cx="350" cy="172" r="1.5" fill="#C084FC">
    <animate attributeName="cy" values="176;162;176" dur="4.6s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="0.15;0.85;0.15" dur="4.6s" repeatCount="indefinite"/>
  </circle>

  <text x="82.5" y="76" text-anchor="middle" fill="#F8FAFC" font-family="ui-sans-serif, Segoe UI, system-ui, sans-serif" font-size="28" font-weight="800">{stats["total"]:,}</text>
  <text x="82.5" y="106" text-anchor="middle" fill="#38BDF8" font-family="ui-sans-serif, Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">Total Contributions</text>
  <text x="82.5" y="128" text-anchor="middle" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10.5">{stats["total_range"]}</text>

  <circle cx="247.5" cy="70" r="41" fill="none" stroke="#7C3AED" stroke-opacity="0.42" stroke-width="1.2" stroke-dasharray="6 5">
    <animateTransform attributeName="transform" type="rotate" from="0 247.5 70" to="360 247.5 70" dur="16s" repeatCount="indefinite"/>
  </circle>
  <circle cx="247.5" cy="70" r="34" fill="#0F172A" fill-opacity="0.55" stroke="#1E293B" stroke-width="4.5"/>
  <circle cx="247.5" cy="70" r="34" fill="none" stroke="url(#pRingGrad)" stroke-width="4.5" stroke-linecap="round" stroke-dasharray="168 46" filter="url(#pGlow)">
    <animateTransform attributeName="transform" type="rotate" from="0 247.5 70" to="-360 247.5 70" dur="9s" repeatCount="indefinite"/>
    <animate attributeName="stroke-opacity" values="0.72;1;0.72" dur="2.6s" repeatCount="indefinite"/>
  </circle>
  <circle cx="247.5" cy="36" r="10" fill="#0D111C" stroke="#38BDF8" stroke-opacity="0.35" stroke-width="1"/>
  <path d="M247.5 27c1.8 3.2 4.5 5.2 4.5 8.5a4.5 4.5 0 1 1-9 0c0-2.1 1.2-3.9 2.3-5.2-.1 1.4.7 2.2 1.4 2.7-.2-2 .1-4.1.8-6z" fill="#38BDF8" filter="url(#pGlow)"/>
  <text x="247.5" y="79" text-anchor="middle" fill="#F8FAFC" font-family="ui-sans-serif, Segoe UI, system-ui, sans-serif" font-size="26" font-weight="800">{stats["current"]}</text>
  <text x="247.5" y="128" text-anchor="middle" fill="#7DD3FC" font-family="ui-sans-serif, Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">Current Streak</text>
  <text x="247.5" y="148" text-anchor="middle" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10.5">{stats["cur_range"]}</text>

  <text x="412.5" y="76" text-anchor="middle" fill="#F8FAFC" font-family="ui-sans-serif, Segoe UI, system-ui, sans-serif" font-size="28" font-weight="800">{stats["longest"]}</text>
  <text x="412.5" y="106" text-anchor="middle" fill="#C084FC" font-family="ui-sans-serif, Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">Longest Streak</text>
  <text x="412.5" y="128" text-anchor="middle" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="10.5">{stats["long_range"]}</text>
</svg>
"""
    with open("assets/pulse.svg", "w", encoding="utf-8") as f:
        f.write(svg)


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


def build_pulse(event_id, stats):
    if stats:
        return (
            '<div align="center">\n'
            f'  <img src="./assets/pulse.svg?v=3d_{stats["total"]}_{stats["current"]}" alt="GitHub Streak" />\n'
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
    if stats:
        write_pulse_svg(stats)
    with open("README.md", "r", encoding="utf-8") as f:
        readme = f.read()
    updated = replace_section(readme, "AUTO-REPOS", build_tables(repos))
    updated = replace_section(updated, "AUTO-STACK", build_stack(repos))
    updated = replace_section(updated, "AUTO-PULSE", build_pulse(event_id, stats))
    if updated != readme:
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(updated)
        print("README.md updated.")
    else:
        print("No changes detected.")


if __name__ == "__main__":
    main()
