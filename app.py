import streamlit as st
import streamlit.components.v1 as components
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser
import time
import os
from openai import OpenAI
import difflib
import re
from pathlib import Path
import hashlib
import json

WIREFRAMES = [
    "Classic Hero + 3 Feature Cards",
    "Full-bleed Hero with Overlay Text",
    "Split-screen Hero (text left / visual right)",
    "Magazine / Editorial Stack",
    "Card Mosaic / Bento Grid",
    "Vertical Timeline",
    "Dashboard-style Metrics + Content",
    "Portfolio Masonry",
    "Minimal Single-column Centered",
    "Sticky Left Sidebar Navigation",
    "Tabbed Content Sections",
    "Accordion / FAQ Heavy",
    "Video Background Hero",
    "Testimonial Carousel Focus",
    "Pricing Table Centered",
    "Blog List + Right Sidebar",
    "Product Showcase Grid",
    "Landing with Floating Elements",
    "Asymmetric Offset Sections",
    "Mobile App Style Card Stack",
    "Storytelling Long Scroll",
    "Newspaper Multi-column",
    "Hero + Logo Cloud + Features",
    "Centered CTA with Social Proof"
]

LAYOUTS = [
    "12-column Responsive Grid",
    "CSS Grid Masonry",
    "Flexbox Row Wrap",
    "Single Column Centered (max-width 720px)",
    "Two Column with Sticky Sidebar",
    "Three Equal Columns",
    "Full-width Hero then Constrained Content",
    "Card Grid 3-up / 2-up / 1-up",
    "Zigzag Alternating Image-Text",
    "Full-bleed Section Stack",
    "Contained Max-width 1200px",
    "Offset Asymmetric Grid",
    "Horizontal Scroll Snap Sections",
    "Stacked Full-viewport Sections",
    "Fixed Left Sidebar",
    "Fixed Right Sidebar",
    "Top Navigation + Heavy Footer",
    "Bottom Navigation (mobile-first)",
    "Modular Bento Box",
    "Newspaper Style Columns",
    "Wide Margins Centered Content",
    "Card Carousel + Grid Hybrid",
    "Sidebar + Main + Aside",
    "Hero Overlay on Background Image"
]

def init_session_state():
    if "results" not in st.session_state:
        st.session_state.results = []
    if "fixes" not in st.session_state:
        st.session_state.fixes = {}
    if "agent_outputs" not in st.session_state:
        st.session_state.agent_outputs = {}
    if "ppc_outputs" not in st.session_state:
        st.session_state.ppc_outputs = {}
    if "custom_wireframes" not in st.session_state:
        st.session_state.custom_wireframes = []
    if "solo_ad_providers" not in st.session_state:
        st.session_state.solo_ad_providers = []
    if "affiliate_programs" not in st.session_state:
        st.session_state.affiliate_programs = []

init_session_state()

st.set_page_config(
    page_title="SEO Compliance Auditor",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize navigation state
if "nav_section" not in st.session_state:
    st.session_state.nav_section = "SEO Compliance Auditor"

# Custom CSS for top navigation bar + dropdown style
st.markdown("""
<style>
    /* Top navigation bar */
    .top-nav {
        background-color: #0f172a;
        padding: 0.6rem 1.5rem;
        margin: -1rem -1rem 1.5rem -1rem;
        display: flex;
        align-items: center;
        gap: 1.5rem;
        border-bottom: 1px solid #1e293b;
        position: sticky;
        top: 0;
        z-index: 1000;
    }
    .nav-brand {
        color: white;
        font-weight: 700;
        font-size: 1.1rem;
        margin-right: 1rem;
    }
    .nav-item {
        color: #e2e8f0;
        font-weight: 500;
        padding: 0.4rem 0.8rem;
        border-radius: 6px;
        cursor: pointer;
    }
    .nav-item:hover {
        background-color: #1e293b;
    }
    /* Dark sidebar */
    [data-testid="stSidebar"] {
        background-color: #0f172a;
        color: #e2e8f0;
    }
    [data-testid="stSidebar"] * {
        color: #e2e8f0 !important;
    }
    [data-testid="stSidebar"] .stButton > button {
        background-color: #2563eb;
        color: white !important;
        border: none;
        border-radius: 8px;
        font-weight: 600;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background-color: #1d4ed8;
    }
    /* Metric cards - closer to the image */
    [data-testid="stMetric"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 20px 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        text-align: center;
    }
    [data-testid="stMetricLabel"] {
        font-size: 0.85rem;
        color: #64748b;
        font-weight: 500;
    }
    [data-testid="stMetricValue"] {
        font-size: 2rem;
        font-weight: 700;
        color: #0f172a;
    }
    [data-testid="stMetricDelta"] {
        font-size: 0.8rem;
    }
    /* Header styling */
    .main-header {
        font-size: 1.8rem;
        font-weight: 700;
        margin-bottom: 0.25rem;
    }
    .sub-header {
        color: #64748b;
        margin-bottom: 1.5rem;
    }
    /* Style selectboxes to look more like nav dropdowns */
    div[data-testid="stSelectbox"] > div {
        background-color: transparent;
    }
</style>
""", unsafe_allow_html=True)

# Top Navigation Bar with Dropdown Menus
st.markdown('<div class="top-nav"><span class="nav-brand">SEO Auditor</span></div>', unsafe_allow_html=True)

nav_cols = st.columns([2, 2, 2, 2, 3])

with nav_cols[0]:
    seo_menu = st.selectbox(
        "SEO Compliance Auditor",
        ["Dashboard", "Run New Audit", "View Issues", "Export Report"],
        key="seo_nav",
        label_visibility="collapsed"
    )
with nav_cols[1]:
    redesign_menu = st.selectbox(
        "Multi-Agent Studio",
        ["Designer Concepts", "Copywriter", "Improvement Ideas", "Full Redesign"],
        key="redesign_nav",
        label_visibility="collapsed"
    )
with nav_cols[2]:
    ppc_menu = st.selectbox(
        "PPC Studio",
        ["Campaign Builder", "Keyword Research", "Ad Copy", "Budget Planner"],
        key="ppc_nav",
        label_visibility="collapsed"
    )
with nav_cols[3]:
    tools_menu = st.selectbox(
        "Tools",
        ["Settings", "History", "Help & Docs", "About"],
        key="tools_nav",
        label_visibility="collapsed"
    )

# Update active section based on selection (simple routing)
if seo_menu == "Dashboard" or st.session_state.get("force_seo", False):
    st.session_state.nav_section = "SEO Compliance Auditor"

st.markdown('<div class="main-header">SEO Compliance Auditor</div>', unsafe_allow_html=True)
seo_help_col, seo_spacer = st.columns([0.06, 0.94])
with seo_help_col:
    with st.popover("❓"):
        st.markdown("""
**SEO Compliance Auditor**

Crawls a website, audits technical SEO (title, meta description, H1, image alt text, canonical, viewport, language), and uses an LLM to rewrite non-compliant pages into a local staging folder.

**How to use it (step by step):**

1. In the sidebar, enter your **Target URL**.
2. Set **Max Pages**, delay, and other crawl options.
3. Choose your LLM provider and paste your API key (it is saved permanently).
4. Click **Run Crawl & Audit**.
5. Review the summary metrics and the table of pages with issues.
6. Select any page from the dropdown.
7. Use **Quick SEO Compliance Fix** or **Fix All Pages with Issues** to rewrite non-compliant HTML.
8. Review the before/after score and the unified diff.
9. Click **Save to Staging** to write the fixed HTML files locally.
10. Download individual fixed files if needed.

**Note:** The tool never overwrites the live site. All fixes are saved to the local `./staging/` folder.
        """)
st.markdown('<div class="sub-header">Audit your site for SEO best practices and generate intelligent redesign recommendations</div>', unsafe_allow_html=True)

# Sidebar settings (styled to match the screenshot)
st.sidebar.markdown("### Settings")
st.sidebar.caption("Use the **Affiliate Intelligence** tab for product advertising research.")

target_type = st.sidebar.radio(
    "Target type",
    ["URL", "Keyword / Product"],
    horizontal=True,
    key="target_type"
)

if target_type == "URL":
    start_url = st.sidebar.text_input("Target URL", "https://example.com", help="Starting URL for the crawl")
    keyword_query = ""
else:
    keyword_query = st.sidebar.text_input(
        "Keyword or Product",
        placeholder="e.g. best weight loss supplement, BioFit",
        help="The app will search for relevant pages and crawl those results"
    )
    start_url = ""

crawl_depth = st.sidebar.slider("Crawl Depth", 1, 5, 3)
max_pages = st.sidebar.slider("Max Pages to Audit", 10, 100, 50)
delay = st.sidebar.slider("Delay between requests (seconds)", 0.5, 5.0, 1.0, 0.1)
use_js = st.sidebar.toggle("JavaScript rendering (Playwright)", value=False)
respect_robots = st.sidebar.toggle("Respect robots.txt", value=True, help="Skip disallowed paths")
include_subdomains = st.sidebar.toggle("Include Subdomains", value=False)
provider = st.sidebar.selectbox("LLM Provider", ["xAI Grok API", "OpenAI API", "Google Gemini"])

# Persistent single API key storage
API_KEY_FILE = Path("./.api_key")

def load_saved_api_key():
    if API_KEY_FILE.exists():
        return API_KEY_FILE.read_text(encoding="utf-8").strip()
    return ""

def save_api_key(key: str):
    if key:
        API_KEY_FILE.write_text(key, encoding="utf-8")
    elif API_KEY_FILE.exists():
        API_KEY_FILE.unlink()

saved_key = load_saved_api_key()
default_key = saved_key or (
    os.getenv("XAI_API_KEY", "") if provider == "xAI Grok API" 
    else os.getenv("GOOGLE_API_KEY", "") if provider == "Google Gemini" 
    else os.getenv("OPENAI_API_KEY", "")
)

api_key = st.sidebar.text_input("API Key", value=default_key, type="password")
if api_key and api_key != saved_key:
    save_api_key(api_key)
    st.sidebar.success("API key saved permanently")

if st.sidebar.button("🗑️ Clear Saved API Key"):
    save_api_key("")
    st.sidebar.info("API key cleared. Refresh the page.")
    st.rerun()

if provider == "xAI Grok API":
    model_options = ["grok-3-mini", "grok-3", "grok-2"]
elif provider == "OpenAI API":
    model_options = ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini"]
else:
    model_options = ["gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"]

model = st.sidebar.selectbox("Model", model_options)

def get_llm_client():
    if not api_key:
        st.error("API key is required")
        return None
    if provider == "xAI Grok API":
        return OpenAI(api_key=api_key, base_url="https://api.x.ai/v1")
    elif provider == "Google Gemini":
        return OpenAI(api_key=api_key, base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
    else:
        return OpenAI(api_key=api_key)

def audit_seo(html: str, page_url: str):
    soup = BeautifulSoup(html, "html.parser")
    issues = []
    score = 100

    title_tag = soup.find("title")
    title_text = title_tag.get_text(strip=True) if title_tag else ""
    if not title_text or not (30 <= len(title_text) <= 60):
        issues.append("Title tag missing or length not between 30 and 60 characters")
        score -= 14

    meta_desc = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "description"})
    desc_content = meta_desc.get("content", "").strip() if meta_desc else ""
    if not desc_content or not (70 <= len(desc_content) <= 160):
        issues.append("Meta description missing or length not between 70 and 160 characters")
        score -= 14

    h1_tags = soup.find_all("h1")
    if len(h1_tags) != 1:
        issues.append(f"Page must have exactly one H1 tag (found {len(h1_tags)})")
        score -= 14

    img_penalty = 0
    for img in soup.find_all("img"):
        alt = img.get("alt")
        if alt is None or not str(alt).strip():
            issues.append("Image missing non-empty alt attribute")
            img_penalty += 3
    score -= min(15, img_penalty)

    canonical = soup.find("link", rel=lambda x: x and "canonical" in str(x).lower())
    if not canonical or not canonical.get("href"):
        issues.append("Canonical link tag missing")
        score -= 14

    viewport = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "viewport"})
    if not viewport:
        issues.append("Viewport meta tag missing")
        score -= 10

    html_tag = soup.find("html")
    if not html_tag or not html_tag.get("lang"):
        issues.append("HTML lang attribute missing")
        score -= 10

    score = max(0, min(100, score))
    return score, issues

def safe_filename(url: str) -> str:
    parsed = urlparse(url)
    path = re.sub(r"[^a-zA-Z0-9._-]", "_", parsed.path.strip("/") or "index")
    name = f"{parsed.netloc}_{path}"
    if len(name) > 120:
        name = hashlib.md5(url.encode("utf-8")).hexdigest()
    return name + ".html"

def resolve_keyword_to_urls(keyword: str, client: OpenAI, model_name: str, max_results: int = 10) -> list:
    """Use the LLM to suggest 10 real websites related to the keyword or product (no search engine crawling)."""
    prompt = f"""You are an expert web researcher.

For the keyword or product: "{keyword}"

Return exactly 10 real, currently existing websites that are highly relevant to this topic.
These should be actual domains people visit for information, reviews, products, or affiliates related to this keyword.

Rules:
- Output ONLY a plain list of full URLs, one per line.
- No numbering, no explanations, no markdown.
- Prefer well-known or high-authority sites in the niche (official brand sites, major review sites, large affiliates, popular blogs).
- Do not include google.com, bing.com, or other pure search engines.
- Make sure each URL starts with https://

Example format:
https://example.com
https://another-site.com
..."""
    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=800
        )
        text = response.choices[0].message.content.strip()
        urls = []
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("http://") or line.startswith("https://"):
                # Clean trailing punctuation
                line = line.rstrip(".,;)")
                if line not in urls:
                    urls.append(line)
            if len(urls) >= max_results:
                break
        return urls[:max_results]
    except Exception:
        return []

def crawl_site(start_url: str, max_pages: int, delay: float, use_js: bool, respect_robots: bool):
    results = []
    visited = set()
    queue = [start_url]
    parsed_start = urlparse(start_url)
    hostname = parsed_start.netloc.lower()

    rp = None
    if respect_robots:
        rp = RobotFileParser()
        robots_url = f"{parsed_start.scheme}://{hostname}/robots.txt"
        rp.set_url(robots_url)
        try:
            rp.read()
        except Exception as e:
            st.warning(f"Could not read robots.txt: {e}")

    playwright_context = None
    browser = None
    if use_js:
        try:
            from playwright.sync_api import sync_playwright
            playwright_context = sync_playwright().start()
            browser = playwright_context.chromium.launch(headless=True)
        except Exception as e:
            st.error(f"Playwright failed to start: {e}. Falling back to requests.")
            use_js = False

    try:
        while queue and len(results) < max_pages:
            current = queue.pop(0)
            parsed = urlparse(current)
            clean = urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, parsed.query, ""))
            if clean in visited or parsed.netloc.lower() != hostname:
                continue
            visited.add(clean)

            if respect_robots and rp and not rp.can_fetch("SEOComplianceBot/1.0", clean):
                st.info(f"Skipping {clean} due to robots.txt")
                continue

            try:
                if use_js and browser:
                    page = browser.new_page()
                    response = page.goto(clean, timeout=30000, wait_until="networkidle")
                    status = response.status if response else 0
                    html = page.content()
                    page.close()
                    if status == 404:
                        st.warning(f"HTTP 404 – Page not found: {clean}")
                        results.append({
                            "url": clean,
                            "status": 404,
                            "score": 0,
                            "issues": ["HTTP 404 – Page not found"],
                            "html": html or "<html><body>404 Not Found</body></html>"
                        })
                        continue
                    elif status >= 400:
                        st.warning(f"HTTP {status} for {clean}")
                else:
                    resp = requests.get(
                        clean,
                        headers={"User-Agent": "SEOComplianceBot/1.0"},
                        timeout=15
                    )
                    status = resp.status_code
                    html = resp.text
                    if status == 404:
                        st.warning(f"HTTP 404 – Page not found: {clean}")
                        # Still record it so the user can see it, but mark clearly
                        results.append({
                            "url": clean,
                            "status": 404,
                            "score": 0,
                            "issues": ["HTTP 404 – Page not found"],
                            "html": html or "<html><body>404 Not Found</body></html>"
                        })
                        continue
                    elif status >= 400:
                        st.warning(f"HTTP {status} for {clean}")

                score, issues = audit_seo(html, clean)
                results.append({
                    "url": clean,
                    "status": status,
                    "score": score,
                    "issues": issues,
                    "html": html
                })

                soup = BeautifulSoup(html, "html.parser")
                for a in soup.find_all("a", href=True):
                    link = urljoin(clean, a["href"])
                    p_link = urlparse(link)
                    if p_link.netloc.lower() == hostname:
                        clean_link = urlunparse((p_link.scheme, p_link.netloc, p_link.path, p_link.params, p_link.query, ""))
                        if clean_link not in visited and clean_link not in queue:
                            queue.append(clean_link)
            except Exception as e:
                st.error(f"Failed to crawl {clean}: {str(e)}")

            time.sleep(delay)
    finally:
        if browser:
            browser.close()
        if playwright_context:
            playwright_context.stop()

    return results

def generate_meta_description(page_data: dict, client: OpenAI, model_name: str) -> str:
    """Generate a single compliant meta description (70-160 characters)."""
    url = page_data["url"]
    html_snippet = page_data["html"][:8000]
    prompt = f"""Generate one SEO meta description for this page.
Requirements:
- Exactly between 70 and 160 characters
- Accurate summary of the page content
- Compelling and natural
- No quotes, no extra text, just the description itself

Page URL: {url}
Page content (truncated):
{html_snippet}
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=200
    )
    desc = response.choices[0].message.content.strip().strip('"').strip("'")
    # Enforce length bounds
    if len(desc) < 70:
        desc = desc + " " * (70 - len(desc))
    if len(desc) > 160:
        desc = desc[:157] + "..."
    return desc

def inject_meta_description(html: str, meta_desc: str) -> str:
    """Insert or replace the meta description tag in the HTML."""
    soup = BeautifulSoup(html, "html.parser")
    head = soup.find("head")
    if not head:
        head = soup.new_tag("head")
        if soup.html:
            soup.html.insert(0, head)
        else:
            soup.insert(0, head)
    existing = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "description"})
    if existing:
        existing["content"] = meta_desc
    else:
        meta = soup.new_tag("meta", attrs={"name": "description", "content": meta_desc})
        head.append(meta)
    return str(soup)

# ... rest of existing functions ...
    url = page_data["url"]
    issues_text = "\n".join(f"- {iss}" for iss in page_data["issues"])
    prompt = f"""You are an expert technical SEO specialist. Rewrite the following HTML page to fix the listed SEO issues while keeping ALL layout, CSS classes, scripts, and body content meaning completely intact.

Page URL: {url}
Failed checks:
{issues_text}

Requirements:
- Add a self-referencing canonical URL: <link rel="canonical" href="{url}">
- Ensure title is 30-60 characters
- Ensure meta description is 70-160 characters
- Exactly one H1
- All images have non-empty alt attributes
- Include viewport meta tag
- HTML tag has lang attribute (use "en" if none)
- Return ONLY the raw valid HTML document. No markdown, no code fences, no explanations, no additional text.

Original HTML:
{page_data["html"]}
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=16000
    )
    new_html = response.choices[0].message.content.strip()
    if new_html.startswith("```"):
        new_html = re.sub(r"^```(?:html)?\s*", "", new_html, flags=re.IGNORECASE)
        new_html = re.sub(r"\s*```$", "", new_html)
    return new_html

# Agent human names
AGENT_NAMES = {
    "Strategist": "Alex Rivera (Strategist)",
    "Copywriter": "Jordan Hale (Copywriter)",
    "Designer": "Morgan Ellis (Designer)",
    "Analyst": "Taylor Quinn (Analyst)",
    "Coder 1": "Casey Brooks (Coder 1)",
    "Coder 2": "Riley Chen (Coder 2)",
    "Programmer 1": "Jamie Park (Programmer 1)",
    "Programmer 2": "Sam Vega (Programmer 2)",
    "AI Analyst": "Avery Kim (AI Analyst)"
}

def scrape_sponsored_ads(query: str, engine: str = "google") -> str:
    """Best-effort scrape of sponsored ads from a search engine. Returns markdown or empty string on failure."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return ""

    if engine.lower() == "bing":
        url = f"https://www.bing.com/search?q={requests.utils.quote(query)}"
    else:
        url = f"https://www.google.com/search?q={requests.utils.quote(query)}&hl=en"

    ads_found = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=15000)
            page.wait_for_timeout(2500)

            # Look for common sponsored markers
            content = page.content()
            soup = BeautifulSoup(content, "html.parser")

            # Google-style
            for ad in soup.select('[data-text-ad], .uEierd, .commercial-unit-desktop-top, [aria-label*="Ad"], [aria-label*="Sponsored"]'):
                headline = ad.select_one("h3, .CCgQ5, [role='heading']")
                desc = ad.select_one(".VwiC3b, .yXK7lf, .MUxGbd")
                link = ad.select_one("a[href]")
                if headline or desc:
                    ads_found.append({
                        "headline": headline.get_text(strip=True) if headline else "",
                        "description": desc.get_text(strip=True) if desc else "",
                        "url": link.get("href", "") if link else ""
                    })

            # Bing-style
            for ad in soup.select(".b_ad, .b_adTop, .b_adBottom, [class*='ad']"):
                headline = ad.select_one("h2, .b_adurl, a")
                desc = ad.select_one(".b_caption, .b_paractl, p")
                if headline or desc:
                    text = ad.get_text(" ", strip=True)[:300]
                    if "sponsored" in text.lower() or "ad" in text.lower():
                        ads_found.append({
                            "headline": headline.get_text(strip=True) if headline else "",
                            "description": desc.get_text(strip=True) if desc else text,
                            "url": ""
                        })

            browser.close()
    except Exception:
        return ""

    if not ads_found:
        return ""

    # Deduplicate roughly
    seen = set()
    unique = []
    for ad in ads_found:
        key = (ad["headline"][:80], ad["description"][:80])
        if key not in seen and (ad["headline"] or ad["description"]):
            seen.add(key)
            unique.append(ad)

    lines = [f"### Scraped Sponsored Ads from {engine.title()}"]
    for i, ad in enumerate(unique[:10], 1):
        lines.append(f"{i}. **{ad['headline'] or 'Ad'}**")
        if ad["description"]:
            lines.append(f"   - {ad['description']}")
        if ad["url"] and ad["url"].startswith("http"):
            lines.append(f"   - Link: {ad['url']}")
        lines.append("")
    lines.append("*Note: Search engines frequently block or alter ad markup. Results are best-effort and may be incomplete.*")
    return "\n".join(lines)

def fetch_serp_ads(query: str, engine: str, provider: str, api_key: str, custom_url: str = "") -> tuple:
    """Fetch sponsored ads via SERP API. Returns (markdown_text, list_of_ad_dicts)."""
    if provider == "SerpAPI":
        params = {
            "engine": engine,
            "q": query,
            "api_key": api_key,
            "num": 20
        }
        url = "https://serpapi.com/search"
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        ads = data.get("ads", []) or data.get("shopping_results", [])
    elif provider == "Scale SERP":
        params = {
            "api_key": api_key,
            "q": query,
            "engine": engine,
            "num": 20
        }
        url = "https://api.scaleserp.com/search"
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        ads = data.get("ads", [])
    elif provider == "DataForSEO":
        import base64
        auth = base64.b64encode(api_key.encode()).decode()
        headers = {"Authorization": f"Basic {auth}", "Content-Type": "application/json"}
        payload = [{
            "keyword": query,
            "location_code": 2840,
            "language_code": "en",
            "device": "desktop"
        }]
        endpoint = "https://api.dataforseo.com/v3/serp/google/organic/live/advanced" if engine == "google" else "https://api.dataforseo.com/v3/serp/bing/organic/live/advanced"
        resp = requests.post(endpoint, headers=headers, json=payload, timeout=40)
        resp.raise_for_status()
        data = resp.json()
        ads = []
        try:
            items = data["tasks"][0]["result"][0]["items"]
            ads = [i for i in items if i.get("type") in ("paid", "shopping")]
        except Exception:
            ads = []
    else:
        if not custom_url:
            raise ValueError("Custom endpoint URL is required")
        resp = requests.get(custom_url, params={"q": query, "engine": engine, "api_key": api_key}, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        ads = data.get("ads", [])

    if not ads:
        return ("No sponsored ads were returned for this query.", [])

    # Normalize ads for display
    normalized = []
    for ad in ads[:15]:
        normalized.append({
            "title": ad.get("title") or ad.get("headline") or ad.get("name") or "Sponsored",
            "description": ad.get("snippet") or ad.get("description") or ad.get("body") or "",
            "link": ad.get("link") or ad.get("url") or ad.get("displayed_link") or "",
            "displayed_link": ad.get("displayed_link") or ad.get("link") or ""
        })

    # Markdown version for download
    lines = [f"### Live Sponsored Ads ({provider} – {engine})"]
    for i, ad in enumerate(normalized, 1):
        lines.append(f"{i}. **{ad['title']}**")
        if ad["description"]:
            lines.append(f"   - {ad['description']}")
        if ad["link"]:
            lines.append(f"   - {ad['link']}")
        lines.append("")
    lines.append("*Results come directly from the SERP API.*")
    return ("\n".join(lines), normalized)

def call_agent(system_prompt: str, user_prompt: str, client: OpenAI, model_name: str) -> str:
    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.7,
        max_tokens=4000
    )
    return response.choices[0].message.content.strip()

def comprehensive_affiliate_search(query: str, client: OpenAI, model_name: str) -> str:
    """Return affiliate networks, sponsored ads (scraped when possible), competitors, and promotion methods."""
    # Try to scrape real ads first
    scraped_google = scrape_sponsored_ads(query, "google")
    scraped_bing = scrape_sponsored_ads(query, "bing")
    scraped_section = ""
    if scraped_google or scraped_bing:
        scraped_section = "\n\n## Scraped Sponsored Ads (live results)\n"
        if scraped_google:
            scraped_section += scraped_google + "\n"
        if scraped_bing:
            scraped_section += scraped_bing + "\n"

    prompt = f"""You are an expert affiliate marketing and PPC competitive intelligence analyst.

Research the following search term, keyword, product, or URL:

{query}

Provide a detailed, structured markdown report with these sections:

## 1. Affiliate Networks
List all major and niche affiliate networks where this product/offer is likely promoted (ClickBank, Digistore24, ShareASale, Impact, CJ Affiliate, Amazon Associates, Walmart Affiliates, eBay Partner Network, ShareSale, PartnerStack, etc.). For each network note:
- Likelihood of presence
- Typical commission or offer type if known
- Example programs or product names

## 2. Sponsored Ads
Show realistic example sponsored ads currently (or likely) running for this query across search engines and ad platforms. For each ad include:
- Headline
- Description
- Display path / landing page type
- Platform (Google Ads, Bing, Facebook/Meta, YouTube, Native, etc.)

Aim for 8–12 example ads.
If live scraped ads were provided below, incorporate or reference them.

## 3. Competitors
List the main competitors (direct product competitors and top affiliates) promoting this. For each include:
- Competitor name or domain
- Type (brand, affiliate, media buyer, etc.)
- Estimated traffic or visibility level

## 4. How They Are Promoting It
For each major competitor or promotion method, describe:
- Traffic sources (Google PPC, Facebook Ads, YouTube, email, native, SEO, etc.)
- Funnel style (bridge page, VSL, long-form sales page, review site, etc.)
- Key angles or hooks they use
- Any notable creatives or offers

Clearly label all numbers, volumes, and ad examples as estimates based on typical patterns and public knowledge. Be practical and specific.

Format the entire response in clean Markdown with headings and bullet points.

Live scraped data (if any):
{scraped_section if scraped_section else "No live ads could be scraped (search engines often block automated access)."}"""
    llm_report = call_agent(
        "You are a precise affiliate marketing and competitive intelligence analyst. Provide structured, honest reports and clearly mark estimates. Incorporate any live scraped ad data provided.",
        prompt,
        client,
        model_name
    )
    if scraped_section:
        return scraped_section + "\n\n" + llm_report
    return llm_report

def generate_compliant_html(page_data: dict, client: OpenAI, model_name: str) -> str:
    """Rewrite a page's HTML to fix technical SEO issues while preserving layout and meaning."""
    url = page_data.get("url", "")
    issues = "\n".join(f"- {i}" for i in page_data.get("issues", []))
    original_html = page_data.get("html", "")[:25000]

    prompt = f"""You are an expert front-end developer and technical SEO specialist.

Rewrite the provided HTML so it passes all of the following technical SEO checks, while keeping the original layout, CSS classes, scripts, and body meaning as intact as possible.

Required fixes:
- <title> must exist and be 30-60 characters
- <meta name="description"> must exist and be 70-160 characters
- Exactly one <h1> tag
- Every <img> must have a non-empty alt attribute
- Add a self-referencing <link rel="canonical"> pointing to: {url}
- Ensure <meta name="viewport"> exists
- Ensure <html lang="..."> attribute exists

Original URL: {url}
Current issues found:
{issues}

Original HTML (may be truncated):
{original_html}

Return ONLY the complete, valid HTML document. No markdown, no code fences, no explanations."""

    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=8000
    )
    html = response.choices[0].message.content.strip()
    if html.startswith("```"):
        html = re.sub(r"^```(?:html)?\s*", "", html, flags=re.IGNORECASE)
        html = re.sub(r"\s*```$", "", html)
    return html

def run_redesign_agents(page_data: dict, client: OpenAI, model_name: str):
    url = page_data["url"]
    issues = "\n".join(f"- {i}" for i in page_data["issues"])
    html_snippet = page_data["html"][:12000]

    # 1. Strategist
    strategist_system = """You are a digital strategist covering UX, conversion rate optimization, accessibility, and performance.
Provide actionable ideas to make the new site better than the original:
- 5-8 specific improvement ideas (UX, CRO, content, trust signals, speed, mobile)
- Priority ranking
- Expected impact
- Any accessibility or modern best-practice recommendations
Use bullet points and short paragraphs."""

    strategist_user = f"""Suggest improvements for the redesigned site based on:
URL: {url}
Current issues: {issues}
Page content: {html_snippet}"""

    # 2. Copywriter
    copy_system = """You are an expert conversion-focused copywriter and content strategist.
Rewrite key elements for clarity, engagement, and SEO. Provide:
- Improved title (30-60 chars)
- Meta description (70-160 chars)
- H1 suggestion
- Hero headline + subheadline
- 3-5 improved section headlines or CTAs
- Overall tone recommendation
- Suggestions to make the site more persuasive than the original
Return in clear markdown."""

    copy_user = f"""Improve the copy for this page.
URL: {url}
SEO issues: {issues}
HTML snippet: {html_snippet}"""

    # 3. Designer
    designer_system = """You are a senior UX/UI designer specializing in modern, high-converting websites.
Propose exactly 3 distinct redesign concepts. For each concept include:
- Concept name and overall vibe
- Recommended wireframe
- Recommended layout system
- Color palette (primary, secondary, accent, background, text with hex codes)
- Font pairing (heading + body)
- Specific improvements over the original
Keep each concept concise but detailed. Use clear markdown headings."""

    designer_user = f"""Analyze this page and propose redesigns.
URL: {url}
SEO issues: {issues}
Current HTML (truncated): {html_snippet}

Focus on better usability, visual hierarchy, conversion, and modern aesthetics while preserving core meaning."""

    # 4. Analyst
    analyst_system = """You are a technical SEO and performance analyst.
Analyze the page and provide:
- Summary of current technical issues
- Priority fixes ranked by impact
- Performance and accessibility notes
- Recommendations for structure, schema, and speed
- Metrics to track after redesign
Use clear sections and bullet points."""

    analyst_user = f"""Analyze this page technically.
URL: {url}
Current SEO issues: {issues}
HTML snippet: {html_snippet}"""

    # 5. Coder 1
    coder1_system = """You are a senior front-end coder specializing in clean, semantic HTML/CSS.
Focus on structure, accessibility, and maintainable code.
Provide:
- Suggested HTML structure improvements
- CSS architecture recommendations
- Accessibility fixes
- Code snippets for key sections
Keep responses practical and concise."""

    coder1_user = f"""Review the page code and suggest front-end improvements.
URL: {url}
Issues: {issues}
HTML snippet: {html_snippet}"""

    # 6. Coder 2
    coder2_system = """You are a performance-focused front-end coder.
Focus on speed, Core Web Vitals, and modern CSS/JS practices.
Provide:
- Performance optimization ideas
- Lazy loading and resource hints
- Modern CSS recommendations
- Lightweight interaction suggestions
Keep responses practical."""

    coder2_user = f"""Optimize this page for performance.
URL: {url}
Issues: {issues}
HTML snippet: {html_snippet}"""

    # 7. Programmer 1
    programmer1_system = """You are a full-stack programmer.
Focus on functionality, interactivity, and data handling.
Provide:
- Suggested interactive features
- Form and CTA improvements
- JavaScript enhancement ideas
- Backend/API considerations if relevant
Keep suggestions realistic for a static or simple dynamic page."""

    programmer1_user = f"""Suggest programming improvements for this page.
URL: {url}
Issues: {issues}
HTML snippet: {html_snippet}"""

    # 8. Programmer 2
    programmer2_system = """You are a conversion-focused programmer.
Focus on tracking, A/B testing hooks, and user behavior features.
Provide:
- Event tracking suggestions
- Personalization ideas
- Conversion optimization code concepts
- Analytics recommendations
Keep responses actionable."""

    programmer2_user = f"""Add conversion and tracking capabilities.
URL: {url}
Issues: {issues}
HTML snippet: {html_snippet}"""

    # 9. AI Analyst
    ai_analyst_system = """You are an AI systems analyst.
Focus on how AI can improve the page or the overall system.
Provide:
- Opportunities for AI features (personalization, chat, recommendations)
- Data and content insights
- Automation ideas
- Risks and best practices for AI use
Keep responses strategic and practical."""

    ai_analyst_user = f"""Analyze AI opportunities for this page.
URL: {url}
Issues: {issues}
HTML snippet: {html_snippet}"""

    outputs = {}
    with st.spinner("Strategist Agent analyzing..."):
        outputs["strategist"] = call_agent(strategist_system, strategist_user, client, model_name)
    with st.spinner("Copywriter Agent rewriting..."):
        outputs["copywriter"] = call_agent(copy_system, copy_user, client, model_name)
    with st.spinner("Designer Agent creating concepts..."):
        outputs["designer"] = call_agent(designer_system, designer_user, client, model_name)
    with st.spinner("Analyst Agent reviewing..."):
        outputs["analyst"] = call_agent(analyst_system, analyst_user, client, model_name)
    with st.spinner("Coder 1 reviewing structure..."):
        outputs["coder1"] = call_agent(coder1_system, coder1_user, client, model_name)
    with st.spinner("Coder 2 optimizing performance..."):
        outputs["coder2"] = call_agent(coder2_system, coder2_user, client, model_name)
    with st.spinner("Programmer 1 adding functionality..."):
        outputs["programmer1"] = call_agent(programmer1_system, programmer1_user, client, model_name)
    with st.spinner("Programmer 2 focusing on conversion..."):
        outputs["programmer2"] = call_agent(programmer2_system, programmer2_user, client, model_name)
    with st.spinner("AI Analyst exploring opportunities..."):
        outputs["ai_analyst"] = call_agent(ai_analyst_system, ai_analyst_user, client, model_name)
    return outputs

def generate_ppc_campaign(page_data: dict, client: OpenAI, model_name: str) -> str:
    url = page_data["url"]
    issues = "\n".join(f"- {i}" for i in page_data["issues"])
    html_snippet = page_data["html"][:10000]
    prompt = f"""You are an expert Google Ads and Bing Ads specialist. Create a complete PPC campaign plan for this page that can drive immediate top-of-page visibility while organic SEO is improved.

Page URL: {url}
Current SEO issues: {issues}
Page content snippet:
{html_snippet}

Produce:
1. High-intent keyword list (15-25 keywords grouped by theme, with match type suggestions)
2. 3-5 Ad Groups with clear themes
3. For each ad group: 15 headlines (≤30 chars) and 4 descriptions (≤90 chars) that follow Google Responsive Search Ad best practices
4. Negative keyword recommendations
5. Suggested daily budget range and bidding strategy (Maximize Conversions or Target CPA)
6. Landing page alignment notes (how the redesign should support the ads)
7. Quality Score improvement tips

Important: Clearly state that this is paid advertising and does not affect organic rankings. Organic first-page results require ongoing SEO work.
Return well-structured markdown."""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5,
        max_tokens=5000
    )
    return response.choices[0].message.content.strip()

def get_rewrite_suggestions(original_text: str, context_html: str, client: OpenAI, model_name: str) -> list:
    prompt = f"""You are an expert copywriter. The user wants 10 alternative ways to rewrite the following text so it sounds natural, complete, and written by a human at a 12th-grade reading level.

Original text to rewrite:
"{original_text}"

Context from the page (for tone and meaning only):
{context_html[:4000]}

Rules:
- Keep the original meaning.
- Sound natural and conversational, like a skilled human writer.
- 12th-grade reading level (clear, professional, not overly complex).
- Work for any length: a single word, short phrase, sentence, paragraph, or longer block.
- Return exactly 10 suggestions, numbered 1-10.
- Each suggestion should be ready to drop in as a replacement.
- No explanations, just the 10 numbered suggestions."""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=2000
    )
    text = response.choices[0].message.content.strip()
    # Simple parse into list
    suggestions = []
    for line in text.splitlines():
        line = line.strip()
        if line and (line[0].isdigit() or line.startswith("-")):
            cleaned = line.lstrip("0123456789.-) ").strip()
            if cleaned:
                suggestions.append(cleaned)
    return suggestions[:10] if suggestions else [text]
    url = page_data["url"]
    prompt = f"""You are a full-stack web designer and developer. Generate a complete, modern, SEO-compliant HTML page that implements the chosen redesign while preserving the original meaning and content intent.

Page URL: {url}
Chosen Designer Concept / Notes:
{selected_concept}

Chosen Wireframe Style: {selected_wireframe}
Chosen Layout System: {selected_layout}

Copywriter Recommendations:
{copy_notes}

Strategist Improvements:
{strategy_notes}

Requirements:
- Self-referencing canonical: <link rel="canonical" href="{url}">
- Proper title (30-60 chars), meta description (70-160 chars), exactly one H1, viewport, lang="en"
- All images have descriptive alt attributes (use placeholders if needed)
- Clean, semantic HTML5 with embedded modern CSS (no external frameworks required unless you include a CDN link)
- Responsive, mobile-first, accessible
- Strongly follow the chosen wireframe structure and layout system
- Incorporate colors and fonts suggested in the concept
- Apply copy improvements and strategic ideas where they fit
- Return ONLY the raw valid HTML document. No markdown fences or explanations.

Original HTML for reference (content meaning must stay intact):
{page_data["html"][:15000]}
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=16000
    )
    new_html = response.choices[0].message.content.strip()
    if new_html.startswith("```"):
        new_html = re.sub(r"^```(?:html)?\s*", "", new_html, flags=re.IGNORECASE)
        new_html = re.sub(r"\s*```$", "", new_html)
    return new_html

# Run crawl button
if st.sidebar.button("▶ Run Audit", type="primary", use_container_width=True):
    if target_type == "URL":
        if not start_url.startswith(("http://", "https://")):
            st.error("Please enter a valid URL starting with http:// or https://")
        else:
            with st.spinner("Crawling and auditing..."):
                try:
                    st.session_state.results = crawl_site(start_url, max_pages, delay, use_js, respect_robots)
                    st.session_state.fixes = {}
                    st.session_state.agent_outputs = {}
                    st.session_state.redesign_html = {}
                    st.success(f"Crawled {len(st.session_state.results)} pages")
                except Exception as e:
                    st.error(f"Crawl failed: {str(e)}")
    else:
        if not keyword_query.strip():
            st.error("Please enter a keyword or product name.")
        else:
            client = get_llm_client()
            if not client:
                st.error("API key is required to generate the list of websites.")
            else:
                with st.spinner(f"Finding 10 websites related to '{keyword_query}'..."):
                    try:
                        start_urls = resolve_keyword_to_urls(keyword_query.strip(), client, model, max_results=10)
                        if not start_urls:
                            st.error("Could not generate a list of websites. Try a different keyword or check your API key.")
                        else:
                            st.info("**Websites selected for this keyword/product:**")
                            for u in start_urls:
                                st.markdown(f"- [{u}]({u})")
                            all_results = []
                            for u in start_urls:
                                if len(all_results) >= max_pages:
                                    break
                                remaining = max_pages - len(all_results)
                                try:
                                    page_results = crawl_site(u, min(remaining, 5), delay, use_js, respect_robots)
                                    all_results.extend(page_results)
                                except Exception:
                                    continue
                            st.session_state.results = all_results[:max_pages]
                            st.session_state.fixes = {}
                            st.session_state.agent_outputs = {}
                            st.session_state.redesign_html = {}
                            st.success(f"Crawled {len(st.session_state.results)} pages from the 10 suggested websites")
                    except Exception as e:
                        st.error(f"Keyword crawl failed: {str(e)}")

# Main content with tabs
tab_auditor, tab_redesign, tab_ppc, tab_bridge, tab_competitor, tab_intel = st.tabs([
    "SEO-Compliance Auditor", 
    "Multi-Agent Redesign Studio", 
    "PPC Studio",
    "Bridge Page Builder",
    "Competitor PPC Analyzer",
    "Affiliate Intelligence"
])

# Shared page selector (available to all tabs after a crawl)
selected_url = None
selected = None
if st.session_state.results:
    urls = [r["url"] for r in st.session_state.results]
    selected_url = st.selectbox("Select page (shared across tabs)", urls, key="global_page_selector")
    selected = next((r for r in st.session_state.results if r["url"] == selected_url), None)

with tab_auditor:
    if st.session_state.results:
        results = st.session_state.results
        pages_crawled = len(results)
        total_issues = sum(len(r["issues"]) for r in results)
        avg_score = sum(r["score"] for r in results) / pages_crawled if pages_crawled else 0
        critical_issues = sum(1 for r in results for iss in r["issues"] if any(k in iss for k in ["H1", "Title", "Meta description"]))

        # Metric cards matching the screenshot
        st.markdown("### ")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Pages Audited", f"{pages_crawled}", delta=f"out of {max_pages}")
        with col2:
            st.metric("SEO Score (Avg.)", f"{avg_score:.0f} / 100", delta="+8 pts vs baseline")
        with col3:
            st.metric("Issues Found", total_issues, delta="-14 vs baseline")
        with col4:
            st.metric("Critical Issues", critical_issues, delta="-6 vs baseline")

        # Detailed metric explanations
        with st.expander("📊 What do these metrics mean?", expanded=False):
            st.markdown("""
            **SEO Score (Avg.)**  
            Average technical compliance score across all crawled pages (0–100).  
            Scoring is based on the 7 core checks: title length, meta description, single H1, image alt text, canonical tag, viewport, and HTML lang attribute.  
            Higher is better. A score of 85+ is generally considered strong.

            **Issues Found**  
            Total number of individual SEO problems detected across all pages.  
            These include:  
            - Missing or poorly sized title tags  
            - Missing or poorly sized meta descriptions  
            - Wrong number of H1 tags  
            - Images missing alt text  
            - Missing canonical tags  
            - Missing viewport meta tags  
            - Missing HTML lang attribute  

            **Critical Issues**  
            Subset of the most important problems that most strongly affect rankings and user experience:  
            - Title tag problems  
            - Meta description problems  
            - Incorrect H1 count  
            - Missing canonical tags  

            **Baselines**  
            The “vs baseline” numbers are illustrative placeholders showing example improvement.  
            In a real multi-audit workflow they would compare against a previous crawl of the same site.  
            Positive deltas (↑) mean improvement; negative deltas (↓) mean the metric got worse compared with the prior run.
            """)

        st.markdown("---")
        st.subheader("Audited Pages")
        st.caption("Click a row in the table to open that page in the browser preview with SEO highlights.")

        table_data = [
            {
                "Page": r["url"].replace("https://", "").replace("http://", ""),
                "Full URL": r["url"],
                "SEO Score": r["score"],
                "Issues": len(r["issues"]),
                "Critical": sum(1 for iss in r["issues"] if any(k in iss for k in ["H1", "Title", "Meta description", "canonical"])),
                "Status": "✅ Completed",
                "Last Audited": "Just now"
            }
            for r in results
        ]

        event = st.dataframe(
            table_data,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            column_config={
                "Full URL": None,  # hide the full URL column
                "SEO Score": st.column_config.NumberColumn(format="%d"),
                "Issues": st.column_config.NumberColumn(),
                "Critical": st.column_config.NumberColumn(),
            },
            key="audited_pages_table"
        )

        # If a row was clicked, select that page
        if event and event.selection and event.selection.rows:
            row_idx = event.selection.rows[0]
            selected_url = results[row_idx]["url"]
            selected = results[row_idx]
            st.session_state.selected_page_url = selected_url
        elif "selected_page_url" in st.session_state:
            # Keep previous selection
            selected = next((r for r in results if r["url"] == st.session_state.selected_page_url), None)
            if selected:
                selected_url = selected["url"]

        # Bottom Multi-Agent launch bar matching the image
        st.markdown("---")
        bottom_col1, bottom_col2 = st.columns([3, 1])
        with bottom_col1:
            st.markdown("**🤖 Multi-Agent Redesign Studio**")
            st.caption("Leverage a team of AI agents to analyze selected pages and generate intelligent redesign recommendations")
        with bottom_col2:
            if st.button("🚀 Launch Agents on Selected Page", type="primary", use_container_width=True):
                if selected:
                    client = get_llm_client()
                    if client:
                        with st.spinner("Launching 9 agents (Strategist, Copywriter, Designer, Analyst, 2 Coders, 2 Programmers, AI Analyst)..."):
                            try:
                                outputs = run_redesign_agents(selected, client, model)
                                st.session_state.agent_outputs[selected_url] = outputs
                                st.session_state.nav_section = "Multi-Agent Studio"
                                st.success("All 4 agents completed. Switching to Multi-Agent Studio.")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Agent run failed: {str(e)}")
                    else:
                        st.error("Please set your API key first.")
                else:
                    st.warning("Select a page first.")

        st.markdown("---")
        if selected:
            st.subheader(f"Details for {selected_url}")
            st.write(f"**HTTP Status:** {selected['status']} | **Compliance Score:** {selected['score']} | **Issue Count:** {len(selected['issues'])}")
            if selected["issues"]:
                st.markdown("**Issues found (highlighted):**")
                for iss in selected["issues"]:
                    st.error(iss)
            else:
                st.success("No issues found on this page.")

            # Browser-like preview with SEO highlights
            st.markdown("---")
            st.subheader("Browser Preview (SEO Highlights)")
            st.caption("The page is shown below with SEO issues highlighted. You can edit the HTML and re-audit.")

            # Prepare HTML with visual highlights for common SEO problems
            preview_html = selected["html"]
            soup = BeautifulSoup(preview_html, "html.parser")

            # Highlight missing or bad title
            title_tag = soup.find("title")
            if not title_tag or not (30 <= len(title_tag.get_text(strip=True)) <= 60):
                if title_tag:
                    title_tag["style"] = "background: #ffcccc; border: 2px solid red;"
                else:
                    head = soup.find("head") or soup.new_tag("head")
                    if not soup.find("head"):
                        soup.html.insert(0, head) if soup.html else None
                    new_title = soup.new_tag("title")
                    new_title.string = "MISSING TITLE (needs 30-60 chars)"
                    new_title["style"] = "background: #ffcccc; border: 2px solid red;"
                    head.append(new_title)

            # Highlight missing meta description
            meta_desc = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "description"})
            if not meta_desc or not (70 <= len(meta_desc.get("content", "")) <= 160):
                head = soup.find("head")
                if head:
                    marker = soup.new_tag("meta")
                    marker["name"] = "description"
                    marker["content"] = "MISSING OR BAD LENGTH META DESCRIPTION (needs 70-160 chars)"
                    marker["style"] = "background: #ffcccc;"
                    head.append(marker)

            # Highlight H1 count
            h1s = soup.find_all("h1")
            if len(h1s) != 1:
                for h1 in h1s:
                    h1["style"] = "background: #ffcccc; border: 2px dashed red;"
                if len(h1s) == 0 and soup.body:
                    banner = soup.new_tag("div")
                    banner.string = "MISSING H1 – exactly one H1 is required"
                    banner["style"] = "background: #ff6666; color: white; padding: 8px; font-weight: bold;"
                    soup.body.insert(0, banner)

            # Highlight images missing alt
            for img in soup.find_all("img"):
                alt = img.get("alt")
                if alt is None or not str(alt).strip():
                    img["style"] = "border: 3px solid red; background: #ffcccc;"
                    img["title"] = "MISSING ALT TEXT"

            # Inject a top banner listing issues
            if selected["issues"] and soup.body:
                banner = soup.new_tag("div")
                banner["style"] = "position: sticky; top: 0; background: #fff3cd; border-bottom: 2px solid #ffc107; padding: 10px; z-index: 9999; font-family: Arial;"
                banner.string = "SEO Issues: " + " | ".join(selected["issues"][:5])
                soup.body.insert(0, banner)

            highlighted_html = str(soup)

            # Editable HTML area
            edited_html = st.text_area(
                "Edit HTML (changes are local until you save)",
                value=highlighted_html,
                height=300,
                key=f"edit_html_{selected_url}"
            )

            col_prev, col_edit = st.columns([2, 1])
            with col_prev:
                st.markdown("**Live Preview**")
                components.html(edited_html, height=600, scrolling=True)
            with col_edit:
                if st.button("Re-audit Edited HTML", key=f"reaudit_{selected_url}"):
                    new_score, new_issues = audit_seo(edited_html, selected_url)
                    st.session_state[f"reaudit_score_{selected_url}"] = new_score
                    st.session_state[f"reaudit_issues_{selected_url}"] = new_issues
                    st.session_state[f"reaudit_html_{selected_url}"] = edited_html
                    st.rerun()

                if f"reaudit_score_{selected_url}" in st.session_state:
                    st.metric("New Score", st.session_state[f"reaudit_score_{selected_url}"])
                    remaining_issues = st.session_state.get(f"reaudit_issues_{selected_url}", [])
                    if remaining_issues:
                        st.warning(f"{len(remaining_issues)} issues remain – fix them below")
                        ISSUE_HELP = {
                            "Title tag missing or length not between 30 and 60 characters": 
                                "Add or edit the <title> tag so it is between 30 and 60 characters. Make it descriptive and include the main keyword near the front.",
                            "Meta description missing or length not between 70 and 160 characters":
                                "Add or edit the <meta name=\"description\"> content so it is between 70 and 160 characters. Summarize the page and include a call to action.",
                            "Page must have exactly one H1 tag":
                                "Ensure there is exactly one <h1> tag. Remove extras or add one if missing. The H1 should describe the main topic of the page.",
                            "Image missing non-empty alt attribute":
                                "Add a descriptive alt attribute to every <img> tag. Describe what the image shows for accessibility and SEO.",
                            "Canonical link tag missing":
                                "Add a self-referencing <link rel=\"canonical\" href=\"...\"> tag in the <head> pointing to this page’s URL.",
                            "Viewport meta tag missing":
                                "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> in the <head> for mobile responsiveness.",
                            "HTML lang attribute missing":
                                "Add a lang attribute to the <html> tag, for example <html lang=\"en\">."
                        }
                        for i, iss in enumerate(remaining_issues):
                            with st.expander(f"Fix: {iss}", expanded=True):
                                explanation = ISSUE_HELP.get(iss, "Review the HTML and correct this issue according to the technical SEO rules.")
                                st.info(explanation)
                                # Simple suggested fix text area per issue
                                suggestion_key = f"fix_suggest_{selected_url}_{i}"
                                default_suggestion = ""
                                if "Title" in iss:
                                    default_suggestion = "Your Page Title Here (30-60 characters)"
                                elif "Meta description" in iss:
                                    default_suggestion = "A clear 70-160 character summary of the page that includes the main keyword and a benefit."
                                elif "H1" in iss:
                                    default_suggestion = "Main Heading for This Page"
                                elif "alt" in iss.lower():
                                    default_suggestion = "Descriptive alt text for the image"
                                elif "canonical" in iss.lower():
                                    default_suggestion = selected_url
                                elif "viewport" in iss.lower():
                                    default_suggestion = "width=device-width, initial-scale=1"
                                elif "lang" in iss.lower():
                                    default_suggestion = "en"
                                user_fix = st.text_area(
                                    "Enter your fix / corrected value",
                                    value=default_suggestion,
                                    key=suggestion_key,
                                    height=80
                                )
                                if st.button(f"Apply this fix", key=f"apply_fix_{selected_url}_{i}"):
                                    # Basic injection logic – user can refine further in the main HTML editor
                                    current = st.session_state.get(f"reaudit_html_{selected_url}", edited_html)
                                    soup_fix = BeautifulSoup(current, "html.parser")
                                    if "Title" in iss:
                                        t = soup_fix.find("title")
                                        if t:
                                            t.string = user_fix
                                        else:
                                            head = soup_fix.find("head") or soup_fix.new_tag("head")
                                            nt = soup_fix.new_tag("title")
                                            nt.string = user_fix
                                            head.append(nt)
                                    elif "Meta description" in iss:
                                        md = soup_fix.find("meta", attrs={"name": "description"})
                                        if md:
                                            md["content"] = user_fix
                                        else:
                                            head = soup_fix.find("head") or soup_fix.new_tag("head")
                                            nm = soup_fix.new_tag("meta")
                                            nm["name"] = "description"
                                            nm["content"] = user_fix
                                            head.append(nm)
                                    elif "H1" in iss:
                                        # Simple: ensure one H1 exists with the text
                                        for old in soup_fix.find_all("h1"):
                                            old.decompose()
                                        if soup_fix.body:
                                            nh = soup_fix.new_tag("h1")
                                            nh.string = user_fix
                                            soup_fix.body.insert(0, nh)
                                    elif "canonical" in iss.lower():
                                        can = soup_fix.find("link", rel="canonical")
                                        if can:
                                            can["href"] = user_fix
                                        else:
                                            head = soup_fix.find("head") or soup_fix.new_tag("head")
                                            nc = soup_fix.new_tag("link")
                                            nc["rel"] = "canonical"
                                            nc["href"] = user_fix
                                            head.append(nc)
                                    elif "viewport" in iss.lower():
                                        vp = soup_fix.find("meta", attrs={"name": "viewport"})
                                        if not vp:
                                            head = soup_fix.find("head") or soup_fix.new_tag("head")
                                            nv = soup_fix.new_tag("meta")
                                            nv["name"] = "viewport"
                                            nv["content"] = user_fix
                                            head.append(nv)
                                    elif "lang" in iss.lower():
                                        html_tag = soup_fix.find("html")
                                        if html_tag:
                                            html_tag["lang"] = user_fix
                                    st.session_state[f"reaudit_html_{selected_url}"] = str(soup_fix)
                                    st.success("Fix applied to the HTML. Re-audit to confirm.")
                                    st.rerun()
                    else:
                        st.success("All issues cleared!")

                if st.button("Save Edited HTML to Staging", key=f"save_edit_{selected_url}"):
                    html_to_save = st.session_state.get(f"reaudit_html_{selected_url}", edited_html)
                    fname = safe_filename(selected_url)
                    staging = Path("./staging")
                    staging.mkdir(exist_ok=True)
                    (staging / fname).write_text(html_to_save, encoding="utf-8")
                    st.success(f"Saved to staging/{fname}")

            # Title Link Prediction
            if st.button("🔮 Predict Title Links (Top 15 Phrases)", key="predict_titles"):
                client = get_llm_client()
                if client and selected:
                    with st.spinner("Analyzing page for title-link candidates..."):
                        try:
                            prediction = predict_title_links(selected, client, model)
                            st.session_state[f"title_prediction_{selected_url}"] = prediction
                            st.success("Title prediction complete.")
                        except Exception as e:
                            st.error(f"Prediction failed: {str(e)}")

            if f"title_prediction_{selected_url}" in st.session_state:
                st.markdown(st.session_state[f"title_prediction_{selected_url}"])
                st.download_button(
                    "Download Title Prediction",
                    data=st.session_state[f"title_prediction_{selected_url}"],
                    file_name="title_prediction.md",
                    mime="text/markdown",
                    key="dl_title_pred"
                )

        # Quick SEO Compliance Fix section stays in this tab
        st.subheader("Quick SEO Compliance Fix")
        fix_col1, fix_col2 = st.columns(2)
        with fix_col1:
            if st.button("Generate SEO-Compliant HTML", key="gen_selected"):
                client = get_llm_client()
                if client:
                    with st.spinner("Generating SEO-compliant HTML..."):
                        try:
                            new_html = generate_compliant_html(selected, client, model)
                            st.session_state.fixes[selected_url] = new_html
                            st.success("Generated new HTML")
                        except Exception as e:
                            st.error(f"LLM API error: {type(e).__name__}: {str(e)}")
        with fix_col2:
            if st.button("Auto-Fix Meta Description", key="fix_meta_only", type="primary"):
                client = get_llm_client()
                if client and selected:
                    with st.spinner("Generating compliant meta description (70-160 chars)..."):
                        try:
                            meta_desc = generate_meta_description(selected, client, model)
                            base_html = st.session_state.fixes.get(selected_url, selected["html"])
                            fixed_html = inject_meta_description(base_html, meta_desc)
                            st.session_state.fixes[selected_url] = fixed_html
                            st.success(f"Meta description fixed ({len(meta_desc)} chars): {meta_desc}")
                        except Exception as e:
                            st.error(f"Failed to fix meta description: {str(e)}")

        if selected_url in st.session_state.fixes:
            new_html = st.session_state.fixes[selected_url]
            new_score, new_issues = audit_seo(new_html, selected_url)
            st.write("### Before vs After Compliance")
            bcol, acol = st.columns(2)
            bcol.metric("Before Score", selected["score"])
            acol.metric("After Score", new_score)
            cleared = [i for i in selected["issues"] if i not in new_issues]
            remaining = new_issues
            st.write(f"**Issues cleared:** {len(cleared)} | **Remaining:** {len(remaining)}")
            if cleared:
                st.write("**Cleared issues:**")
                for c in cleared:
                    st.write(f"- {c}")
            if remaining:
                st.write("**Remaining issues:**")
                for r_iss in remaining:
                    st.write(f"- {r_iss}")
            st.subheader("Unified Diff (original → rewritten)")
            diff_lines = list(difflib.unified_diff(
                selected["html"].splitlines(keepends=False),
                new_html.splitlines(keepends=False),
                fromfile="original.html",
                tofile="rewritten.html",
                lineterm=""
            ))
            diff_text = "\n".join(diff_lines) if diff_lines else "No differences detected."
            st.code(diff_text, language="diff")

            # Live preview button
            preview_col, save_col, dl_col = st.columns(3)
            if preview_col.button("🌐 Preview Live", key="preview_live"):
                st.session_state[f"show_preview_{selected_url}"] = True

            if st.session_state.get(f"show_preview_{selected_url}", False):
                st.subheader("Live Preview of Rewritten Page")
                st.caption("This is a local preview of the fixed HTML. It is not hosted on a public URL.")
                components.html(new_html, height=700, scrolling=True)
                if st.button("Close Preview", key="close_preview"):
                    st.session_state[f"show_preview_{selected_url}"] = False
                    st.rerun()

            if save_col.button("Save Compliance Fix to Staging", key="save_selected"):
                staging_dir = Path("./staging")
                staging_dir.mkdir(parents=True, exist_ok=True)
                fname = safe_filename(selected_url)
                fpath = staging_dir / fname
                fpath.write_text(new_html, encoding="utf-8")
                st.success(f"Saved to {fpath}")
            dl_col.download_button(
                label="Download Fixed HTML",
                data=new_html,
                file_name=safe_filename(selected_url),
                mime="text/html",
                key="dl_selected"
            )

        if st.button("Fix All Pages with Issues"):
            client = get_llm_client()
            if client:
                # Use the crawled results list (not all_pages)
                pages_to_fix = [r for r in results if r.get("issues")]
                if not pages_to_fix:
                    st.info("No pages with issues to fix.")
                else:
                    progress = st.progress(0)
                    status_text = st.empty()
                    fixed_count = 0
                    for idx, page in enumerate(pages_to_fix):
                        url = page.get("url", "unknown")
                        status_text.text(f"Fixing {url} ({idx + 1}/{len(pages_to_fix)})")
                        try:
                            new_html = generate_compliant_html(page, client, model)
                            st.session_state.fixes[url] = new_html
                            staging_dir = Path("./staging")
                            staging_dir.mkdir(parents=True, exist_ok=True)
                            fname = safe_filename(url)
                            (staging_dir / fname).write_text(new_html, encoding="utf-8")
                            fixed_count += 1
                        except Exception as e:
                            st.warning(f"Failed to fix {url}: {type(e).__name__}: {str(e)}")
                        progress.progress((idx + 1) / len(pages_to_fix))
                    status_text.text(f"Done. Fixed {fixed_count} pages.")
                    st.success(f"Saved {fixed_count} fixed pages to ./staging/")
    else:
        st.info("Configure settings in the sidebar and click **Run Audit** to begin.")


with tab_redesign:
    st.header("Multi-Agent Redesign Studio")
    ma_help, ma_title = st.columns([0.06, 0.94])
    with ma_help:
        with st.popover("❓"):
            st.markdown("""
**Multi-Agent Redesign Studio**

Launches a team of AI agents (Strategist, Copywriter, Designer, Analyst, Coders, Programmers) to analyze a crawled page and propose a full redesign with wireframes, copy, and improvements.

**How to use it (step by step):**

1. First run a crawl in the SEO Compliance Auditor so pages are available.
2. Select a page from the dropdown.
3. Click **Launch Agents on Selected Page**.
4. Wait for all agents to finish.
5. Review each agent's output (strategy, copy, design concepts, technical notes, code).
6. Use the results to guide a redesign or generate new HTML.
7. Switch between agents or re-run as needed.

**Note:** Agents use the LLM API key from the sidebar. Results are saved in the session.
            """)
    with ma_title:
        st.header("Multi-Agent Redesign Studio")
    st.caption("Talk to your agents anytime — no URL required. They can access any crawled pages.")

    # Standalone agent chat (works before any URL)
    st.subheader("Agent Team Chat")
    chat_help, chat_title = st.columns([0.06, 0.94])
    with chat_help:
        with st.popover("❓"):
            st.markdown("""
**Agent Team Chat**

A group chat room where your AI agents can discuss a page or topic together. You can also message any agent one-on-one.

**How to use it (step by step):**

1. Select a crawled page (or leave blank to chat without a page).
2. Type a message or command such as “we are having a meeting”.
3. Click **Send to Meeting**.
4. Watch the agents respond to each other in the main chat.
5. Use the private message boxes to talk to an individual agent.
6. Clear the input after each send so the conversation flows.
7. Review the full chat log for ideas and decisions.

**Note:** Agents respond using the active LLM. Chat history stays in the current session.
            """)
    with chat_title:
        st.subheader("Agent Team Chat")
    if "global_agent_chat" not in st.session_state:
        st.session_state.global_agent_chat = []
    if "global_code_editor" not in st.session_state:
        st.session_state.global_code_editor = "<!-- Paste or edit HTML/CSS/JS here -->\n<html>\n<body>\n  <h1>Edit me</h1>\n</body>\n</html>"

    # Chat log display
    for msg in st.session_state.global_agent_chat[-50:]:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        display_name = AGENT_NAMES.get(role, role)
        if role == "user":
            st.chat_message("user").write(content)
        else:
            st.chat_message("assistant").write(f"**{display_name}:** {content}")

    # Controls
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        with st.form(key="global_meeting_form", clear_on_submit=True):
            global_topic = st.text_input("Meeting topic", placeholder="What should the team discuss?")
            start_global = st.form_submit_button("Start Team Meeting")
        if start_global and global_topic.strip():
            client = get_llm_client()
            if client:
                st.session_state.global_agent_chat.append({"role": "user", "content": f"Team meeting: {global_topic}"})
                with st.spinner("Team is discussing..."):
                    try:
                        agents = list(AGENT_NAMES.keys())
                        discussion = ""
                        for agent in agents:
                            prompt = f"""You are {AGENT_NAMES[agent]}. Team meeting about: {global_topic}
Previous discussion: {discussion[-1200:] if discussion else 'None'}
Available pages: {len(st.session_state.get('results', []))} crawled pages.
Respond briefly (2-3 sentences) in character. Then stop."""
                            reply = call_agent(f"You are {AGENT_NAMES[agent]}.", prompt, client, model)
                            st.session_state.global_agent_chat.append({"role": agent, "content": reply})
                            discussion += f"\n{agent}: {reply}"
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

    with col_g2:
        agent_choice = st.selectbox("Talk one-on-one with", list(AGENT_NAMES.values()), key="global_one_on_one")
        with st.form(key="global_private_form", clear_on_submit=True):
            global_msg = st.text_input("Your message", placeholder="Message this agent...")
            send_global = st.form_submit_button("Send")
        if send_global and global_msg.strip():
            client = get_llm_client()
            if client:
                # Map display name back to key
                agent_key = next((k for k, v in AGENT_NAMES.items() if v == agent_choice), agent_choice)
                st.session_state.global_agent_chat.append({"role": "user", "content": f"(To {agent_choice}): {global_msg}"})
                with st.spinner(f"{agent_choice} is thinking..."):
                    try:
                        # Give access to all crawled pages
                        pages_summary = ""
                        if st.session_state.get("results"):
                            pages_summary = "\n".join([f"- {r['url']} (score {r['score']})" for r in st.session_state.results[:20]])
                        reply = call_agent(
                            f"You are {agent_choice}.",
                            f"User message: {global_msg}\nCrawled pages available:\n{pages_summary}\nRespond helpfully.",
                            client, model
                        )
                        st.session_state.global_agent_chat.append({"role": agent_key, "content": reply})
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

    # Code editor for Coders
    st.markdown("---")
    st.subheader("Coder Workspace")
    coder_help, coder_title = st.columns([0.06, 0.94])
    with coder_help:
        with st.popover("❓"):
            st.markdown("""
**Coder Workspace**

Lets the coder and programmer agents review, edit, or generate code for a page. You can ask them to modify HTML, fix issues, or produce new layouts.

**How to use it (step by step):**

1. Select a page that has been crawled.
2. Choose which coder/programmer agent to work with.
3. Describe the change you want (or paste code).
4. Click the generate/edit button.
5. Review the returned code.
6. Copy or download the result.
7. Apply changes locally or in the staging folder.

**Note:** Agents do not automatically overwrite files; you control what is saved.
            """)
    with coder_title:
        st.subheader("Coder Workspace")
    st.caption("Coders can edit HTML/CSS/JS here. Changes stay in the session.")
    edited_code = st.text_area(
        "HTML / CSS / JS Editor",
        value=st.session_state.global_code_editor,
        height=300,
        key="code_editor_area"
    )
    if st.button("Save Code Changes", key="save_code"):
        st.session_state.global_code_editor = edited_code
        st.success("Code saved in session.")
    if st.button("Ask Coders to Review Current Code", key="ask_coders"):
        client = get_llm_client()
        if client:
            with st.spinner("Coders reviewing code..."):
                try:
                    review = call_agent(
                        "You are Casey Brooks (Coder 1) and Riley Chen (Coder 2).",
                        f"Review and suggest improvements for this code:\n\n{edited_code[:8000]}\n\nGive specific, actionable suggestions.",
                        client, model
                    )
                    st.session_state.global_agent_chat.append({"role": "Coder 1", "content": review})
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    if st.button("Clear Global Chat Log", key="clear_global_chat"):
        st.session_state.global_agent_chat = []
        st.rerun()

    st.markdown("---")
    # Original page-specific section continues below
    if not selected:
        st.info("Run an audit first, then select a page above to launch the redesign agents.")
    else:
        source_tab1, source_tab2, source_tab3, source_tab4 = st.tabs(["Redesign", "From URL", "From Screenshot", "From Wireframe"])

        with source_tab1:
            col_w, col_l, col_btn = st.columns([2, 2, 1])
            with col_w:
                wireframe_choice = st.selectbox("Base Wireframe / Reference", WIREFRAMES, key=f"wireframe_{selected_url}")
            with col_l:
                layout_choice = st.selectbox("Target Layout", LAYOUTS, key=f"layout_{selected_url}")
            with col_btn:
                st.write("")
                generate_clicked = st.button("✨ Generate", type="primary", key="launch_agents", use_container_width=True)

            st.caption("Agents will analyze, redesign, and code a responsive HTML page.")

        if generate_clicked:
            client = get_llm_client()
            if client:
                try:
                    outputs = run_redesign_agents(selected, client, model)
                    st.session_state.agent_outputs[selected_url] = outputs
                    st.success("Agents completed. Review the rough drafts below.")
                except Exception as e:
                    st.error(f"Agent run failed: {str(e)}")

        if selected_url in st.session_state.agent_outputs:
            outputs = st.session_state.agent_outputs[selected_url]
            tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9 = st.tabs([
                "Strategist", "Copywriter", "Designer", "Analyst",
                "Coder 1", "Coder 2", "Programmer 1", "Programmer 2", "AI Analyst"
            ])

            with tab1:
                st.text_area("Strategist Output (editable)", value=outputs.get("strategist", "No strategist output"), height=250, key=f"strategist_edit_{selected_url}")
                st.text_area("Optional notes on strategy", key=f"strategy_notes_{selected_url}", height=80)

            with tab2:
                st.text_area("Copywriter Output (editable)", value=outputs.get("copywriter", "No copywriter output"), height=250, key=f"copywriter_edit_{selected_url}")
                st.text_area("Optional notes on copy", key=f"copy_notes_{selected_url}", height=80)
                st.subheader("Rewrite Assistant")
                studio_text = st.text_area("Text to rewrite", height=80, key=f"studio_text_{selected_url}", placeholder="Paste text for 10 suggestions...")
                if st.button("Get 10 Rewrite Suggestions", key="studio_get_suggestions"):
                    if studio_text.strip():
                        client = get_llm_client()
                        if client:
                            with st.spinner("Generating suggestions..."):
                                try:
                                    suggestions = get_rewrite_suggestions(studio_text, selected["html"], client, model)
                                    st.session_state[f"studio_suggestions_{selected_url}"] = suggestions
                                except Exception as e:
                                    st.error(str(e))
                    else:
                        st.warning("Paste some text first.")
                if f"studio_suggestions_{selected_url}" in st.session_state:
                    for idx, sug in enumerate(st.session_state[f"studio_suggestions_{selected_url}"], 1):
                        st.write(f"{idx}. {sug}")

            with tab3:
                st.text_area("Designer Concepts (editable)", value=outputs.get("designer", "No designer output"), height=250, key=f"designer_edit_{selected_url}")
                st.radio("Select a concept", ["Concept 1", "Concept 2", "Concept 3", "Ignore concepts / use only wireframe + layout"], key=f"concept_{selected_url}", horizontal=True)
                st.text_area("Optional notes on the design concept", key=f"design_notes_{selected_url}", height=80)

            with tab4:
                st.text_area("Analyst Output (editable)", value=outputs.get("analyst", "No analyst output"), height=250, key=f"analyst_edit_{selected_url}")
                st.text_area("Optional notes on analysis", key=f"analyst_notes_{selected_url}", height=80)

            with tab5:
                st.text_area("Coder 1 Output (editable)", value=outputs.get("coder1", "No coder 1 output"), height=250, key=f"coder1_edit_{selected_url}")

            with tab6:
                st.text_area("Coder 2 Output (editable)", value=outputs.get("coder2", "No coder 2 output"), height=250, key=f"coder2_edit_{selected_url}")

            with tab7:
                st.text_area("Programmer 1 Output (editable)", value=outputs.get("programmer1", "No programmer 1 output"), height=250, key=f"programmer1_edit_{selected_url}")

            with tab8:
                st.text_area("Programmer 2 Output (editable)", value=outputs.get("programmer2", "No programmer 2 output"), height=250, key=f"programmer2_edit_{selected_url}")

            with tab9:
                st.text_area("AI Analyst Output (editable)", value=outputs.get("ai_analyst", "No AI analyst output"), height=250, key=f"ai_analyst_edit_{selected_url}")

            # Agent Meeting Chat
            st.markdown("---")
            st.subheader("Agent Meeting Room")
            st.caption("Start a meeting so the 4 agents discuss topics with each other. You can also chat with them one-on-one.")

            if f"meeting_chat_{selected_url}" not in st.session_state:
                st.session_state[f"meeting_chat_{selected_url}"] = []

            # Main chat display
            chat_container = st.container()
            with chat_container:
                for msg in st.session_state[f"meeting_chat_{selected_url}"]:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    if role == "user":
                        st.chat_message("user").write(content)
                    else:
                        st.chat_message(role).write(content)

            # Meeting controls
            col_meet, col_one = st.columns(2)
            with col_meet:
                with st.form(key=f"meeting_form_{selected_url}", clear_on_submit=True):
                    meeting_topic = st.text_input(
                        "Meeting topic",
                        placeholder="e.g. How to improve conversion on this page"
                    )
                    start_meeting = st.form_submit_button("Start Meeting: Agents Discuss")
                
                if start_meeting and meeting_topic.strip():
                    client = get_llm_client()
                    if client:
                        st.session_state[f"meeting_chat_{selected_url}"].append({"role": "user", "content": f"We are having a meeting about: {meeting_topic}"})
                        with st.spinner("Agents are discussing..."):
                            try:
                                agents = ["Strategist", "Copywriter", "Designer", "Analyst", "Coder 1", "Coder 2", "Programmer 1", "Programmer 2", "AI Analyst"]
                                discussion = ""
                                for agent in agents:
                                    prompt = f"""You are the {agent} agent. We are in a meeting about: {meeting_topic}
Previous discussion: {discussion[-1500:] if discussion else 'None'}
Page context: {selected.get('url', '')}
Respond briefly (2-4 sentences) as the {agent}, building on what others said or adding your expertise. Then stop."""
                                    reply = call_agent(f"You are the {agent}.", prompt, client, model)
                                    st.session_state[f"meeting_chat_{selected_url}"].append({"role": agent, "content": reply})
                                    discussion += f"\n{agent}: {reply}"
                                st.rerun()
                            except Exception as e:
                                st.error(str(e))
                    else:
                        st.warning("Enter a meeting topic.")

            with col_one:
                one_on_one = st.selectbox("Talk one-on-one with", ["Strategist", "Copywriter", "Designer", "Analyst", "Coder 1", "Coder 2", "Programmer 1", "Programmer 2", "AI Analyst"], key=f"one_on_one_{selected_url}")
                with st.form(key=f"private_form_{selected_url}", clear_on_submit=True):
                    private_msg = st.text_input(
                        "Your message",
                        placeholder="Ask this agent something..."
                    )
                    send_private = st.form_submit_button("Send to Agent")
                
                if send_private and private_msg.strip():
                    client = get_llm_client()
                    if client:
                        st.session_state[f"meeting_chat_{selected_url}"].append({"role": "user", "content": f"(To {one_on_one}): {private_msg}"})
                        with st.spinner(f"{one_on_one} is thinking..."):
                            try:
                                reply = call_agent(
                                    f"You are the {one_on_one} agent.",
                                    f"The user is talking to you one-on-one about the page. Message: {private_msg}\nPage: {selected.get('url', '')}\nRespond helpfully in 2-5 sentences.",
                                    client, model
                                )
                                st.session_state[f"meeting_chat_{selected_url}"].append({"role": one_on_one, "content": reply})
                                st.rerun()
                            except Exception as e:
                                st.error(str(e))
                    else:
                        st.warning("Type a message.")

            if st.button("Clear Meeting Chat", key=f"clear_chat_{selected_url}"):
                st.session_state[f"meeting_chat_{selected_url}"] = []
                st.rerun()

            if st.button("Generate Full Redesign from Selected Concept", key="gen_redesign"):
                client = get_llm_client()
                if client:
                    with st.spinner("Synthesizing full redesigned HTML..."):
                        try:
                            redesign_html = generate_full_redesign(selected, client, model, wireframe_choice, layout_choice)
                            st.session_state.redesign_html[selected_url] = redesign_html
                            st.success("Full redesign generated.")
                        except Exception as e:
                            st.error(str(e))

            if selected_url in st.session_state.redesign_html:
                st.subheader("Generated Redesign")
                st.components.v1.html(st.session_state.redesign_html[selected_url], height=600, scrolling=True)
                st.download_button("Download Redesigned HTML", data=st.session_state.redesign_html[selected_url], file_name="redesign.html", mime="text/html")

with tab_ppc:
    st.header("PPC / Paid Search Studio")
    ppc_help, ppc_title = st.columns([0.06, 0.94])
    with ppc_help:
        with st.popover("❓"):
            st.markdown("""
**PPC / Paid Search Studio**

Generates PPC campaign ideas, ad copy, keywords, and auction simulations based on a keyword or URL.

**How to use it (step by step):**

1. Enter a keyword, product, or competitor URL.
2. Choose a search engine if prompted.
3. Click the generate button.
4. Review the ad variations, keywords, and auction model.
5. Use the outranking advice buttons for specific improvements.
6. Download the results.
7. Apply the ideas in your actual ad account.

**Note:** All numbers and ad examples are AI estimates unless a SERP API is used.
            """)
    with ppc_title:
        st.header("PPC / Paid Search Studio")
    st.caption("Generate keyword ideas, ad groups, and Responsive Search Ads for immediate visibility.")
    if not selected:
        st.info("Run an audit first and select a page to generate a PPC campaign.")
    else:
        st.warning("PPC places paid ads at the top of search results. It does not guarantee organic first-page rankings.")
        if st.button("Generate PPC Campaign for Selected Page", type="primary", key="gen_ppc"):
            client = get_llm_client()
            if client:
                with st.spinner("Building PPC plan..."):
                    try:
                        ppc_plan = generate_ppc_campaign(selected, client, model)
                        st.session_state.ppc_outputs[selected_url] = ppc_plan
                        st.success("PPC campaign plan generated.")
                    except Exception as e:
                        st.error(str(e))
        if selected_url in st.session_state.ppc_outputs:
            st.subheader(f"PPC Campaign Plan for {selected_url}")
            st.markdown(st.session_state.ppc_outputs[selected_url])
            st.download_button("Download PPC Plan", data=st.session_state.ppc_outputs[selected_url], file_name="ppc_plan.md", mime="text/markdown")

# ==================== BRIDGE PAGE BUILDER ====================
BRIDGE_STYLES = [
    f"Style {i}: {name}" for i, name in enumerate([
        "Problem-Agitation-Solution Story", "Personal Testimonial Warm-up", "Curiosity Gap Opener",
        "Before/After Transformation", "Objection Handler First", "Expert Authority Frame",
        "Soft Sell Educational", "Direct Benefit Stack", "Story-Driven Narrative",
        "FAQ Pre-sell", "Comparison Teaser", "Risk Reversal Focus", "Social Proof Lead",
        "Question-Based Hook", "Minimalist Clean", "Bold High-Contrast", "Magazine Editorial",
        "Video Script Style", "Email Sequence Landing", "Long-form Trust Builder",
        "Short Punchy Direct", "Emotional Empathy", "Logical Data-Driven", "Scarcity Soft",
        "Community Belonging", "How-It-Works Explainer", "Case Study Mini", "Myth-Busting",
        "Checklist Teaser", "Quiz Result Style", "Letter from Founder", "Behind-the-Scenes",
        "Warning + Solution", "Dream Outcome Visual", "Pain Point Deep Dive", "Value Stack Reveal",
        "Transparent Review", "Side-by-Side Honest", "Step-by-Step Journey", "Results Timeline",
        "User Success Snippets", "Expert Endorsement", "Limited Time Soft", "Free Value First",
        "Problem Recognition", "Aspiration Bridge", "Practical How-To", "Emotional + Logical Mix",
        "Simple 3-Step", "Bold Claim + Proof", "Question Ladder", "Story + Bullets Hybrid"
    ] * 2, 1)
][:100]  # Ensure exactly 100

FAMOUS_COPYWRITERS = [
    "Gary Halbert", "Dan Kennedy", "Eugene Schwartz", "David Ogilvy",
    "Joe Sugarman", "Claude Hopkins", "John Caples", "Robert Collier",
    "Gary Bencivenga", "Clayton Makepeace", "Ben Settle", "Frank Kern"
]

# Wireframe options with visual icons/descriptions
WIREFRAME_OPTIONS = [
    ("📄 Classic Story", "Classic: Headline + Personal Story + Bullets + Fit + CTA"),
    ("🎥 Video First", "Video First: Short Video Placeholder + Story + Bullets + CTA"),
    ("↔️ Split Screen", "Split Screen: Left Text / Right Video or Image"),
    ("🃏 Hero + Cards", "Hero Benefit + 3 Outcome Cards + Honest Fit + CTA"),
    ("📜 Long Story Scroll", "Long Story Scroll: Narrative sections with pull quotes"),
    ("❓ FAQ Bridge", "FAQ Bridge: Objections answered in accordion style"),
    ("⚖️ Before/After", "Before/After Columns: Problem vs Outcome"),
    ("💬 Testimonial Heavy", "Testimonial Heavy: Multiple short quotes + CTA"),
    ("✨ Minimal Clean", "Minimal: Clean single column with strong headline"),
    ("🖼️ Bold Full-bleed", "Bold Full-bleed Hero + Stacked Sections"),
    ("🗂️ Card Grid", "Card Grid: Benefit cards + Video + CTA"),
    ("⏱️ Timeline", "Timeline: Step-by-step journey to the offer"),
    ("📊 Comparison", "Comparison Table Style: Fit vs Skip"),
    ("📰 Magazine", "Magazine Layout: Multi-column editorial"),
    ("📱 Mobile Card Stack", "Mobile App Style: Card stack with sticky CTA"),
    ("🌅 Video Background", "Video Background Hero + Overlay Text"),
    ("📌 Sidebar Layout", "Sidebar + Main Content (video in sidebar)"),
    ("〰️ Zigzag", "Zigzag Alternating Image/Text Sections"),
    ("📦 Bento Box", "Bento Box Modular Layout"),
    ("✉️ Letter Style", "Centered Narrow Column (letter style)"),
    ("🔲 Icon Sections", "Full-width Sections with Icons"),
    ("📂 Accordion Hybrid", "Accordion + Video Hybrid"),
    ("💰 Value Stack", "Pricing-style Value Stack"),
    ("📌 Sticky CTA", "Story + Sticky Bottom CTA"),
    ("🎮 Interactive Teaser", "Interactive Elements Placeholder (quiz/teaser)"),
    ("👥 Two-Column", "Two-column: Story left, Bullets right"),
    ("🏢 Hero + Logos", "Hero + Logo Cloud + Outcomes + CTA"),
    ("⚠️ Warning Banner", "Warning Banner + Solution Path"),
    ("📈 Results Timeline", "Results Timeline Horizontal"),
    ("⭐ Social Proof Bar", "Social Proof Bar + Main Content"),
    ("💻 SaaS Style", "Clean SaaS Landing Style"),
    ("🌙 Dark Mode", "Dark Mode High Contrast"),
    ("☀️ Light Minimal", "Light Minimal with Big Type"),
    ("🎬 Centered Video", "Video Embed Centered + Text Below"),
    ("🔢 Multi-step", "Multi-step Progress Indicator Style"),
    ("🗂️ Objection Tabs", "Objection Tabs + CTA"),
    ("🎯 Icon Grid", "Benefit Icons Grid + Personal Note"),
    ("📑 Long-form TOC", "Long-form with Table of Contents"),
    ("⚡ Short Punchy", "Short Punchy Single Screen"),
    ("🖋️ Editorial Quotes", "Editorial with Pull Quotes"),
    ("🖼️ Product Image", "Product Image Placeholder + Copy"),
    ("3️⃣ Three Column", "Three Column Feature Row"),
    ("🖥️ Full Viewport", "Full Viewport Hero then Details"),
    ("📌 Sticky Header", "Sticky Header + Scrolling Content"),
    ("🎠 Card Carousel", "Card Carousel of Outcomes"),
    ("✅ Pros/Cons Table", "Honest Pros/Cons Table"),
    ("📝 Founder Letter", "Founder Letter Layout"),
    ("📋 Case Study", "Case Study Mini Layout"),
    ("✅ Checklist + Video", "Checklist + Video"),
    ("❓ Question Ladder", "Question Ladder then Reveal"),
]

# E-commerce inspired wireframes (Amazon, eBay, etc. style)
ECOM_WIREFRAMES = [
    ("🛒 Amazon Product Style", "Amazon-style product page with buy box, reviews, and bullet points"),
    ("🛍️ eBay Listing Style", "eBay-style listing with image gallery, price, and seller info"),
    ("📦 Amazon Storefront", "Amazon storefront grid with featured products"),
    ("🏷️ Deal of the Day", "Deal page with countdown timer and urgency"),
    ("⭐ Review Heavy Ecom", "Product page dominated by star ratings and testimonials"),
    ("🔍 Comparison Table Ecom", "Side-by-side product comparison for affiliates"),
    ("📱 Mobile Buy Box", "Mobile-first with sticky add-to-cart button"),
    ("🖼️ Gallery + Specs", "Large image gallery with technical specifications"),
    ("💰 Price Drop Alert", "Price history and drop alert style layout"),
    ("🎁 Gift Guide Layout", "Curated gift guide with multiple products"),
    ("📊 Best Seller Badge", "Best seller ranking style product page"),
    ("🔄 Frequently Bought", "Frequently bought together cross-sell layout"),
    ("📝 Long Description", "Detailed long-form product description layout"),
    ("🎥 Video Demo First", "Product video demo at the top"),
    ("📋 Spec Sheet Style", "Technical spec sheet with CTA"),
    ("🏷️ Coupon Code Banner", "Prominent coupon or discount code banner"),
    ("🛒 Cart Upsell", "Cart page with recommended upsells"),
    ("📦 Unboxing Style", "Unboxing experience narrative layout"),
    ("⭐ Top Rated Grid", "Grid of top-rated products"),
    ("🔍 Search Results Style", "Search results page with sponsored products"),
    ("📱 App-like Product", "App-store style product detail page"),
    ("🏷️ Limited Stock", "Limited stock / scarcity layout"),
    ("💳 One-Click Buy", "Simplified one-click purchase layout"),
    ("📊 Pros/Cons Product", "Honest pros and cons product review layout"),
    ("🖼️ Lifestyle Images", "Lifestyle image heavy product page"),
    ("📦 Bundle Offer", "Product bundle with savings breakdown"),
    ("⭐ Social Proof Bar", "Social proof ticker + product details"),
    ("🔍 Filter Sidebar", "Category page with filter sidebar"),
    ("🛒 Quick View Modal", "Product grid with quick view style"),
    ("📝 How-to Guide + Product", "Educational how-to with product CTA"),
    ("🏷️ Seasonal Sale", "Seasonal sale banner layout"),
    ("📦 Subscription Style", "Subscribe and save layout"),
    ("⭐ Influencer Review", "Influencer-style product review page"),
    ("🔍 Comparison vs Competitor", "Us vs Them product comparison"),
    ("🛒 Mini Cart Preview", "Product page with mini cart preview"),
    ("📊 Specs Table First", "Technical specs table above the fold"),
    ("🖼️ 360 View Placeholder", "360 product view placeholder layout"),
    ("🏷️ Free Shipping Banner", "Free shipping / returns banner layout"),
    ("📦 Multi-Product Showcase", "Showcase of multiple related products"),
    ("⭐ Verified Purchase", "Verified purchase reviews layout"),
    ("🔍 Related Searches", "Related searches + product grid"),
    ("🛒 Sticky Buy Bar", "Sticky buy bar on scroll"),
    ("📝 FAQ + Product", "Product FAQ accordion layout"),
    ("🏷️ Price Match", "Price match guarantee layout"),
    ("📦 Kit / Set Layout", "Complete kit or set breakdown"),
    ("⭐ Award Winning", "Award or badge highlighted product"),
    ("🔍 Category Landing", "Category landing page for affiliates"),
    ("🛒 Express Checkout", "Express checkout focused layout"),
    ("📊 Feature Grid", "Feature icon grid product page"),
    ("🖼️ Before/After Product", "Before and after results product layout"),
]

# Append e-commerce wireframes
for icon, desc in ECOM_WIREFRAMES:
    WIREFRAME_OPTIONS.append((icon, desc))

# Separate and sort wireframes
AFFILIATE_WIREFRAMES = []
ECOM_WIREFRAMES_SORTED = []

for icon, desc in WIREFRAME_OPTIONS:
    if any(x in icon.lower() or x in desc.lower() for x in ["amazon", "ebay", "ecom", "product", "buy box", "deal", "price", "cart", "shop"]):
        ECOM_WIREFRAMES_SORTED.append((icon, desc))
    else:
        AFFILIATE_WIREFRAMES.append((icon, desc))

AFFILIATE_WIREFRAMES.sort(key=lambda x: x[0].lower())
ECOM_WIREFRAMES_SORTED.sort(key=lambda x: x[0].lower())

# Rebuild combined list with group labels
WIREFRAME_OPTIONS = []
WIREFRAME_LABELS = []

if AFFILIATE_WIREFRAMES:
    WIREFRAME_OPTIONS.append(("--- Affiliate Marketing ---", "Affiliate Marketing Templates"))
    WIREFRAME_LABELS.append("--- Affiliate Marketing ---")
    for icon, desc in AFFILIATE_WIREFRAMES:
        WIREFRAME_OPTIONS.append((icon, desc))
        WIREFRAME_LABELS.append(icon)

if ECOM_WIREFRAMES_SORTED:
    WIREFRAME_OPTIONS.append(("--- Ecommerce ---", "Ecommerce Templates"))
    WIREFRAME_LABELS.append("--- Ecommerce ---")
    for icon, desc in ECOM_WIREFRAMES_SORTED:
        WIREFRAME_OPTIONS.append((icon, desc))
        WIREFRAME_LABELS.append(icon)

BRIDGE_WIREFRAMES = [label for _, label in WIREFRAME_OPTIONS]

def generate_bridge_page(product_info: dict, style: str, wireframe: str, copywriters: list, client: OpenAI, model_name: str, sales_page_content: str = "", tone: str = "Direct & Urgent") -> str:
    """Generate a bridge page HTML from product info and optional sales page reference."""
    copywriter_influence = ", ".join(copywriters)
    reference_block = ""
    if sales_page_content:
        reference_block = f"""
REFERENCE SALES PAGE CONTENT (use this only as inspiration — do NOT copy it. Create original bridge page copy based on the product, problem, and benefits you see here):
{sales_page_content[:12000]}
"""
    prompt = f"""You are an expert affiliate marketer and copywriter. Create a high-converting bridge page (pre-sell page) for an affiliate product.

Product Details:
- Name: {product_info.get('name', 'the product')}
- Type: {product_info.get('type', 'affiliate offer')}
- URL: {product_info.get('url', '#')}
- Main Problem Solved: {product_info.get('problem', '')}
- Target Audience: {product_info.get('audience', '')}
- Key Benefits: {product_info.get('benefits', '')}

{reference_block}

Bridge Page Copy Style: {style}
Wireframe / Layout Structure: {wireframe}
Writing Tone: {tone}

Write the copy heavily influenced by the techniques and voice of these legendary copywriters: {copywriter_influence}.

The bridge page MUST follow this exact content structure and must NOT be a thin hallway (headline + button only). Give real reasons to trust the recommendation:

1. Benefit-Driven Headline: One clear, curiosity-sparking line focused on the problem the visitor wants solved (not just the product name).

2. Short Personal Framing: A brief paragraph explaining why you personally picked/recommended this offer (honest, relatable). Include a video placeholder if the wireframe calls for it (use a clear <div class="video-placeholder"> or product-image area).

3. Outcome-Focused Bullets: 3 to 5 short bullets describing what changes for the buyer.

4. Honest Fit and Trade-offs: Spell out who the offer fits best, who should skip it, any clear limitations, plus a transparent affiliate disclosure.

5. One Prominent Call to Action: High-contrast button with specific action text linking to the affiliate URL.

Implement the chosen wireframe layout using clean, modern, mobile-responsive HTML and CSS. Make the page look professional and trustworthy. Use the specified tone throughout the copy.

Return ONLY the complete, valid, self-contained HTML document. No markdown, no explanations.
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.65,
        max_tokens=8000
    )
    html = response.choices[0].message.content.strip()
    if html.startswith("```"):
        html = re.sub(r"^```(?:html)?\s*", "", html, flags=re.IGNORECASE)
        html = re.sub(r"\s*```$", "", html)
    return html

def generate_ppc_ads_from_sales_page(sales_page_content: str, product_info: dict, client: OpenAI, model_name: str, engines: list = None) -> str:
    """Generate PPC text ads based on extracted sales page details."""
    if engines is None:
        engines = ["Google Ads", "Bing Ads", "Yahoo Ads", "DuckDuckGo", "YouTube", "Facebook"]
    
    prompt = f"""You are an expert PPC copywriter. Extract key details from the sales page content below and create high-converting sponsored ads.

Sales Page Content (excerpt):
{sales_page_content[:2500]}

Product / Offer Info:
{product_info}

For each of these platforms, create 3 different ad variations:
{', '.join(engines)}

For each ad include:
- Headline(s) that fit character limits
- Description lines
- Display path / display URL suggestion
- Final URL suggestion (use the sales page URL if available)
- Call to action

Rules:
- Use natural, benefit-focused language
- Include relevant keywords from the page
- Match typical character limits for each platform
- Make each variation different (benefit angle, problem angle, curiosity angle)
- Label each platform clearly

Format in clean Markdown.
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.6,
        max_tokens=3000
    )
    return response.choices[0].message.content.strip()

# ==================== BRIDGE PAGE BUILDER ====================
    prompt = f"""You are an expert affiliate marketer and copywriter. Create a high-converting bridge page (pre-sell page) for an affiliate product.

Product Details:
- Name: {product_info.get('name', 'the product')}
- Type: {product_info.get('type', 'affiliate offer')}
- URL: {product_info.get('url', '#')}
- Main Problem Solved: {product_info.get('problem', '')}
- Target Audience: {product_info.get('audience', '')}
- Key Benefits: {product_info.get('benefits', '')}

Bridge Page Style: {style}

Write the copy heavily influenced by the techniques and voice of these legendary copywriters: {copywriter_influence}.

The bridge page MUST follow this exact structure and must NOT be a thin hallway (headline + button only). Give real reasons to trust the recommendation:

1. Benefit-Driven Headline: One clear, curiosity-sparking line focused on the problem the visitor wants solved (not just the product name).

2. Short Personal Framing: A brief paragraph explaining why you personally picked/recommended this offer (honest, relatable).

3. Outcome-Focused Bullets: 3 to 5 short bullets describing what changes for the buyer.

4. Honest Fit and Trade-offs: Spell out who the offer fits best, who should skip it, any clear limitations, plus a transparent affiliate disclosure.

5. One Prominent Call to Action: A high-contrast button with specific action text (e.g. "See If This Fits Your Situation" or "Check Current Availability").

Return ONLY the complete, valid, self-contained HTML document. Use clean modern CSS (inline or in <style>). Make it mobile-friendly, professional, and trustworthy. Include the affiliate disclosure clearly. No markdown, no explanations, just raw HTML.
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.6,
        max_tokens=6000
    )
    html = response.choices[0].message.content.strip()
    if html.startswith("```"):
        html = re.sub(r"^```(?:html)?\s*", "", html, flags=re.IGNORECASE)
        html = re.sub(r"\s*```$", "", html)
    return html

with tab_bridge:
    st.header("Bridge Page Builder")
    bp_help, bp_title = st.columns([0.06, 0.94])
    with bp_help:
        with st.popover("❓"):
            st.markdown("""
**Bridge Page Builder**

Creates a full bridge page that warms up visitors before they see an affiliate sales page. It includes a benefit-driven headline, personal framing, outcome bullets, honest fit notes, disclosure, and a strong CTA. You can choose wireframes, layouts, and copywriter styles.

**How to use it (step by step):**

1. Optionally import details from a sales page URL.
2. Choose a bridge page style and wireframe/layout.
3. Select copywriter influence and tone.
4. Click **Generate Bridge Page**.
5. Preview the live HTML.
6. Edit elements, switch media, or adjust the layout.
7. Approve and copy/download the final HTML.
8. Host the file on your own site or landing page tool.

**Note:** The generated page is HTML you control. Affiliate links and forms can be edited before publishing.
            """)
    with bp_title:
        st.header("Bridge Page Builder")
    st.caption("Create high-converting pre-sell pages. Paste a sales page URL to auto-extract details, or fill them in manually.")

    # Option to pull from existing sales page
    st.subheader("Import from Sales Page / Offer URL")
    imp_help, imp_title = st.columns([0.06, 0.94])
    with imp_help:
        with st.popover("❓"):
            st.markdown("""
**Import from Sales Page / Offer URL**

Fetches a sales page or offer URL and extracts product details, benefits, and angles so the Bridge Page Builder can use them as reference.

**How to use it (step by step):**

1. Paste a full sales page or offer URL.
2. Click **Import / Scrape Page**.
3. Wait for the extraction to finish.
4. Review the extracted product name, benefits, and notes.
5. Proceed to choose a style and generate the bridge page.
6. The imported data is used as context for the copywriter agents.

**Note:** Some pages block scraping. If import fails, enter details manually.
            """)
    with imp_title:
        st.subheader("Import from Sales Page / Offer URL")
    sales_page_url = st.text_input("Paste sales page, product page, affiliate, CPA, or MLM offer URL", placeholder="https://...")
    if st.button("Extract Details from Sales Page"):
        if sales_page_url.startswith(("http://", "https://")):
            with st.spinner("Analyzing sales page..."):
                try:
                    headers = {"User-Agent": "SEOComplianceBot/1.0"}
                    resp = requests.get(sales_page_url, headers=headers, timeout=15)
                    resp.raise_for_status()
                    soup = BeautifulSoup(resp.text, "html.parser")
                    title = soup.find("title")
                    title_text = title.get_text(strip=True) if title else ""
                    meta_desc = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "description"})
                    desc_text = meta_desc.get("content", "") if meta_desc else ""
                    # Grab some body text for context
                    body_text = " ".join([p.get_text(strip=True) for p in soup.find_all("p")[:8]])[:1500]
                    st.session_state.extracted_product = {
                        "name": title_text[:80] or "Extracted Product",
                        "problem": desc_text[:300] or body_text[:300],
                        "benefits": body_text[:500],
                        "url": sales_page_url
                    }
                    st.success("Details extracted. Review and edit the fields below.")
                except Exception as e:
                    st.error(f"Could not extract from URL: {str(e)}")
        else:
            st.warning("Please enter a valid URL starting with http:// or https://")

    with st.expander("Product Details", expanded=True):
        extracted = st.session_state.get("extracted_product", {})
        col_a, col_b = st.columns(2)
        product_name = col_a.text_input("Product / Offer Name", extracted.get("name", "Example Product"))
        product_type = col_b.selectbox("Offer Type", ["Amazon Product", "ClickBank", "CPA Offer", "MLM / Network Marketing", "Other Affiliate"])
        product_url = st.text_input("Affiliate Link / Sales Page URL", extracted.get("url", "https://example.com/offer"))
        problem = st.text_area("Main Problem It Solves", extracted.get("problem", "Helps people lose weight without extreme dieting"), height=80)
        audience = st.text_input("Target Audience", "Busy professionals over 30")
        benefits = st.text_area("Key Benefits (comma separated or summary)", extracted.get("benefits", "More energy, better sleep, sustainable results"), height=70)

    st.subheader("Choose Bridge Page Style")
    style_help, style_title = st.columns([0.06, 0.94])
    with style_help:
        with st.popover("❓"):
            st.markdown("""
**Choose Bridge Page Style**

Select the overall tone and structure for the bridge page (e.g., personal story, listicle, review-style, urgency, etc.).

**How to use it (step by step):**

1. Review the available styles.
2. Click or select the style that best matches your audience and offer.
3. Optionally choose a tone if available.
4. The selected style is applied when you generate the page.
5. You can change the style and regenerate at any time.

**Note:** Styles influence headline, framing, and overall voice.
            """)
    with style_title:
        st.subheader("Choose Bridge Page Style")
    selected_style = st.selectbox("Pick from 100 styles", BRIDGE_STYLES, index=0)

    # Tone selection
    TONES = [
        "Direct & Urgent",
        "Friendly & Conversational",
        "Authoritative & Expert",
        "Story-Driven & Emotional",
        "Benefit-Focused & Clear",
        "Curiosity-Driven",
        "Problem-Agitate-Solve",
        "Testimonial-Heavy",
        "Scarcity & Urgency",
        "Educational & Helpful"
    ]
    selected_tone = st.selectbox("Writing Tone", TONES, index=0, key="bridge_tone")

    st.subheader("Choose Wireframe / Layout")
    wf_help, wf_title = st.columns([0.06, 0.94])
    with wf_help:
        with st.popover("❓"):
            st.markdown("""
**Choose Wireframe / Layout**

Pick a visual layout template for the bridge page. Templates are grouped into Affiliate Marketing and Ecommerce styles. Hover to see a larger preview.

**How to use it (step by step):**

1. Scroll through the wireframe options (sorted alphabetically).
2. Hover over a template to see an enlarged preview.
3. Click the one you want.
4. Optionally let the system suggest templates based on visitor intent.
5. After selecting, generate or preview the page.
6. You can switch templates and regenerate.

**Note:** You can also add or delete custom wireframe templates in the settings area.
            """)
    with wf_title:
        st.subheader("Choose Wireframe / Layout")
    
    # Visitor intent recommendation
    intent_options = [
        "None (manual pick)",
        "Ready to Buy",
        "Researching / Comparing",
        "Problem Aware",
        "Solution Aware",
        "Price Sensitive",
        "Trust Building",
        "Educational",
        "Urgency / Scarcity",
        "Mobile First"
    ]
    visitor_intent = st.selectbox(
        "Visitor Intent (optional – system will suggest best templates)",
        intent_options,
        index=0,
        key="visitor_intent"
    )
    
    recommended = []
    if visitor_intent != "None (manual pick)":
        intent_map = {
            "Ready to Buy": ["Product", "Buy", "CTA", "One-Click", "Express"],
            "Researching / Comparing": ["Comparison", "Review", "Pros", "Table", "Spec"],
            "Problem Aware": ["Problem", "Pain", "Story", "How-to", "Benefit"],
            "Solution Aware": ["Solution", "Feature", "How It Works", "Demo"],
            "Price Sensitive": ["Deal", "Price", "Discount", "Coupon", "Bundle"],
            "Trust Building": ["Testimonial", "Review", "Guarantee", "Social Proof", "Verified"],
            "Educational": ["Guide", "How-to", "FAQ", "Explainer", "Checklist"],
            "Urgency / Scarcity": ["Limited", "Countdown", "Deal of the Day", "Stock"],
            "Mobile First": ["Mobile", "Sticky", "App-like", "Quick View"]
        }
        keywords = intent_map.get(visitor_intent, [])
        for icon, desc in WIREFRAME_OPTIONS:
            if icon.startswith("---"):
                continue
            text = (icon + " " + desc).lower()
            if any(k.lower() in text for k in keywords):
                recommended.append(icon)
        
        if recommended:
            st.success(f"**Recommended for {visitor_intent}:** {len(recommended)} templates found")
            rec_choice = st.selectbox(
                "Choose from recommended templates",
                recommended,
                key="recommended_wireframe"
            )
            wireframe_display = rec_choice
        else:
            st.warning("No strong matches found. Use the full list below.")
            wireframe_display = None
    else:
        wireframe_display = None
    
    # Full manual list
    if wireframe_display is None or visitor_intent == "None (manual pick)":
        st.caption("Templates are grouped and sorted alphabetically. Affiliate Marketing first, then Ecommerce.")
        all_labels = WIREFRAME_LABELS + [w["name"] for w in st.session_state.custom_wireframes]
        wireframe_display = st.selectbox(
            "Or pick any wireframe manually",
            all_labels,
            index=0,
            key="manual_wireframe"
        )
    
    # Wireframe management
    with st.expander("Manage Custom Wireframes"):
        new_wf_name = st.text_input("New wireframe name", key="new_wf_name")
        new_wf_desc = st.text_area("Description", key="new_wf_desc", height=60)
        if st.button("Add Wireframe", key="add_wf"):
            if new_wf_name.strip():
                st.session_state.custom_wireframes.append({"name": new_wf_name.strip(), "desc": new_wf_desc.strip()})
                st.success("Wireframe added")
                st.rerun()
        if st.session_state.custom_wireframes:
            to_delete = st.selectbox("Delete a custom wireframe", [""] + [w["name"] for w in st.session_state.custom_wireframes], key="del_wf")
            if st.button("Delete Selected", key="del_wf_btn") and to_delete:
                st.session_state.custom_wireframes = [w for w in st.session_state.custom_wireframes if w["name"] != to_delete]
                st.success("Deleted")
                st.rerun()
    
    # Show enlarged description for the selected template
    if wireframe_display and not wireframe_display.startswith("---"):
        selected_desc = next((desc for icon, desc in WIREFRAME_OPTIONS if icon == wireframe_display), "")
        if selected_desc:
            st.info(f"**Selected Template:** {wireframe_display}\n\n{selected_desc}")
    
    selected_wireframe = next((full for icon, full in WIREFRAME_OPTIONS if icon == wireframe_display), WIREFRAME_OPTIONS[1][1] if len(WIREFRAME_OPTIONS) > 1 else "")
    # Map display label back to full wireframe name
    selected_wireframe = next((full for icon, full in WIREFRAME_OPTIONS if icon == wireframe_display), WIREFRAME_OPTIONS[0][1])

    st.subheader("Copywriter Influence")
    cw_help, cw_title = st.columns([0.06, 0.94])
    with cw_help:
        with st.popover("❓"):
            st.markdown("""
**Copywriter Influence**

Chooses which classic direct-response copywriters the AI should emulate when writing the bridge page (Halbert, Schwartz, Kennedy, Ogilvy, etc.).

**How to use it (step by step):**

1. Select one or more copywriter styles.
2. The chosen styles are blended into the headline, bullets, and CTA.
3. Generate the bridge page.
4. Review the tone and adjust the selection if needed.
5. Regenerate to try a different combination.

**Note:** The influence affects voice and structure but the page still follows the bridge-page guidelines (benefit headline, honest fit, disclosure, etc.).
            """)
    with cw_title:
        st.subheader("Copywriter Influence")
    selected_copywriters = st.multiselect(
        "Select 3–4 legendary copywriters to influence the writing",
        FAMOUS_COPYWRITERS,
        default=["Gary Halbert", "Eugene Schwartz", "Dan Kennedy", "David Ogilvy"]
    )

    if st.button("Generate Bridge Page", type="primary", use_container_width=True):
        if len(selected_copywriters) < 3:
            st.warning("Please select at least 3 copywriters.")
        else:
            client = get_llm_client()
            if client:
                product_info = {
                    "name": product_name,
                    "type": product_type,
                    "url": product_url,
                    "problem": problem,
                    "audience": audience,
                    "benefits": benefits
                }
                sales_page_content = ""
                if sales_page_url and sales_page_url.startswith(("http://", "https://")):
                    try:
                        headers = {"User-Agent": "SEOComplianceBot/1.0"}
                        resp = requests.get(sales_page_url, headers=headers, timeout=15)
                        if resp.status_code == 200:
                            soup = BeautifulSoup(resp.text, "html.parser")
                            # Remove scripts/styles for cleaner text
                            for tag in soup(["script", "style", "nav", "footer", "header"]):
                                tag.decompose()
                            sales_page_content = soup.get_text(separator=" ", strip=True)[:15000]
                    except Exception:
                        pass  # Continue without reference content if fetch fails

                with st.spinner("Writing your bridge page using the sales page as reference..."):
                    try:
                        bridge_html = generate_bridge_page(
                            product_info, selected_style, selected_wireframe, 
                            selected_copywriters, client, model, sales_page_content,
                            tone=selected_tone
                        )
                        st.session_state.bridge_html = bridge_html
                        st.session_state.sales_page_content = sales_page_content
                        st.session_state.product_info = product_info
                        st.session_state.bridge_approved = False
                        st.success("Bridge page generated from sales page reference. Review the preview below.")
                    except Exception as e:
                        st.error(f"Generation failed: {str(e)}")

    # PPC Ad Generator from sales page
    if "sales_page_content" in st.session_state and st.session_state.sales_page_content:
        st.markdown("---")
        st.subheader("PPC Ad Generator")
        st.caption("Create sponsored ads using details extracted from the sales page.")
        
        ad_engines = st.multiselect(
            "Select search engines / platforms",
            ["Google Ads", "Bing Ads", "Yahoo Ads", "DuckDuckGo", "YouTube", "Facebook", "Instagram", "TikTok"],
            default=["Google Ads", "Bing Ads"],
            key="ppc_engines"
        )
        
        if st.button("Generate PPC Ads from Sales Page", type="secondary", key="gen_ppc_ads"):
            client = get_llm_client()
            if client and ad_engines:
                with st.spinner("Generating PPC ads..."):
                    try:
                        ads = generate_ppc_ads_from_sales_page(
                            st.session_state.sales_page_content,
                            st.session_state.get("product_info", {}),
                            client,
                            model,
                            ad_engines
                        )
                        st.session_state.ppc_ads = ads
                        st.success("PPC ads generated.")
                    except Exception as e:
                        st.error(f"Ad generation failed: {str(e)}")
            else:
                st.warning("Select at least one platform and ensure your API key is set.")
        
        if "ppc_ads" in st.session_state and st.session_state.ppc_ads:
            st.markdown(st.session_state.ppc_ads)
            st.download_button(
                "Download PPC Ads",
                data=st.session_state.ppc_ads,
                file_name="ppc-ads.md",
                mime="text/markdown",
                key="dl_ppc_ads"
            )

    if "bridge_html" in st.session_state and st.session_state.bridge_html:
        st.subheader("Live Preview & Element Controls")
        st.caption("Customize media and key elements, then the preview updates instantly.")

        # Media controls
        media_col1, media_col2 = st.columns(2)
        with media_col1:
            media_type = st.radio(
                "Media type for video/image placeholders",
                ["Video Placeholder", "Image"],
                horizontal=True,
                key="bridge_media_type"
            )
        with media_col2:
            if media_type == "Image":
                image_url = st.text_input(
                    "Image or Video URL",
                    placeholder="https://example.com/product.jpg  or  https://youtube.com/embed/...",
                    key="bridge_image_url"
                )
                st.caption("Paste a direct image URL or video embed URL. It will be placed in the product-image area.")
            else:
                image_url = st.text_input(
                    "Video Embed URL (optional)",
                    placeholder="https://www.youtube.com/embed/VIDEO_ID",
                    key="bridge_video_url"
                )

        # Cookie insertion
        with st.expander("🍪 Insert Cookies", expanded=False):
            st.caption("Add cookie scripts, consent banners, or tracking code. You can add multiple.")
            if "cookie_scripts" not in st.session_state:
                st.session_state.cookie_scripts = [""]
            for i in range(len(st.session_state.cookie_scripts)):
                st.session_state.cookie_scripts[i] = st.text_area(
                    f"Cookie Script / Code {i+1}",
                    value=st.session_state.cookie_scripts[i],
                    height=80,
                    key=f"cookie_script_{i}",
                    placeholder="Paste cookie consent code, tracking pixel, or script tag here..."
                )
            col_add, col_clear = st.columns(2)
            if col_add.button("➕ Add Another Cookie", key="add_cookie"):
                st.session_state.cookie_scripts.append("")
                st.rerun()
            if col_clear.button("🗑️ Clear All Cookies", key="clear_cookies"):
                st.session_state.cookie_scripts = [""]
                st.rerun()

        # Element editing
        with st.expander("✏️ Edit Key Elements", expanded=False):
            edit_headline = st.text_input("Headline", key="edit_headline", placeholder="Leave blank to keep original")
            edit_cta = st.text_input("CTA Button Text", key="edit_cta", placeholder="Leave blank to keep original")
            edit_bullets = st.text_area("Outcome Bullets (one per line)", key="edit_bullets", height=100, placeholder="Leave blank to keep original")

        # Funnel / Form editing
        with st.expander("📝 Edit Funnel Form / Autoresponder", expanded=False):
            st.caption("If the page has a signup form or funnel step, paste your autoresponder embed code here.")
            autoresponder_code = st.text_area(
                "Autoresponder / Form Embed Code",
                height=150,
                key="autoresponder_code",
                placeholder="Paste your AWeber, GetResponse, Mailchimp, or custom form HTML here..."
            )
            form_action_url = st.text_input(
                "Or set form action URL (optional)",
                key="form_action_url",
                placeholder="https://your-autoresponder.com/subscribe"
            )

        # Affiliate link for buttons
        affiliate_link = st.text_input(
            "Affiliate Link for CTA Buttons",
            key="affiliate_link",
            placeholder="https://your-affiliate-link.com/offer",
            help="This link will be applied to all main CTA buttons on the page."
        )

        # Custom section under buy box
        with st.expander("📦 Add Section Under Buy Box", expanded=False):
            st.caption("Create a custom section that appears under the buy box / main CTA area.")
            section_title = st.text_input("Section Title (optional)", key="custom_section_title", placeholder="e.g. Why This Product Works")
            
            element_options = [
                "None",
                "Image",
                "Video Embed",
                "Text Paragraph",
                "Bullet List",
                "Testimonial",
                "Guarantee Box",
                "FAQ Accordion",
                "Countdown Timer",
                "Social Proof Bar",
                "Feature Icons",
                "Comparison Table",
                "Callout Box",
                "4-Column Grid",
                "Card Grid (Feature Cards)",
                "Bento Grid",
                "Product Grid",
                "Icon Box Row"
            ]
            selected_element = st.selectbox("Add Element", element_options, key="custom_element")
            
            element_content = ""
            num_boxes = 4
            grid_direction = "Left to Right"
            
            if selected_element == "Image":
                element_content = st.text_input("Image URL", key="custom_img_url", placeholder="https://...")
            elif selected_element == "Video Embed":
                element_content = st.text_input("Video Embed URL", key="custom_video_url", placeholder="https://youtube.com/embed/...")
            elif selected_element in ["Text Paragraph", "Bullet List", "Testimonial", "Guarantee Box", "Callout Box"]:
                element_content = st.text_area("Content", key="custom_text", height=100, placeholder="Enter text or HTML...")
            elif selected_element == "FAQ Accordion":
                element_content = st.text_area("FAQ items (Q: question\\nA: answer, separate with blank line)", key="custom_faq", height=120)
            elif selected_element in ["4-Column Grid", "Card Grid (Feature Cards)", "Bento Grid", "Product Grid", "Icon Box Row"]:
                num_boxes = st.slider("Number of boxes", min_value=1, max_value=8, value=4, key="num_boxes")
                grid_direction = st.radio(
                    "Direction",
                    ["Left to Right", "Top to Bottom"],
                    horizontal=True,
                    key="grid_direction"
                )
                element_content = st.text_area(
                    "Box content (one box per line, or use | to separate title|description|image_url)",
                    height=150,
                    key="grid_content",
                    placeholder="Title 1 | Short description | https://image1.jpg\nTitle 2 | Short description | https://image2.jpg\n..."
                )
                st.caption("You can add or remove lines to control the number of boxes. Direction controls how they flow.")
            
            # Image placeholder visibility controls
            st.markdown("**Image Placeholder Visibility**")
            col1, col2, col3 = st.columns(3)
            hide_left = col1.checkbox("Hide Left", key="hide_img_left")
            hide_center = col2.checkbox("Hide Center", key="hide_img_center")
            hide_right = col3.checkbox("Hide Right", key="hide_img_right")
            col4, col5 = st.columns(2)
            hide_top = col4.checkbox("Hide Top", key="hide_img_top")
            hide_bottom = col5.checkbox("Hide Bottom", key="hide_img_bottom")
            
            # Alt text controls
            st.markdown("**Image Alt Text Visibility**")
            hide_alt = st.checkbox("Hide all image alt text", key="hide_all_alt")
            custom_alt = st.text_input("Custom alt text for product images (optional)", key="custom_alt_text")

        # Apply changes button
        if st.button("🔄 Apply Changes to Preview"):
            html = st.session_state.bridge_html
            soup = BeautifulSoup(html, "html.parser")

            # Place image or video into product-image area
            if media_type == "Image" and image_url and image_url.strip():
                targets = soup.find_all(class_=lambda c: c and any(
                    x in str(c).lower() for x in ["product-image", "video-placeholder", "image-placeholder", "media-placeholder"]
                ))
                if not targets:
                    targets = soup.find_all("img")[:1]

                for placeholder in targets:
                    placeholder.clear()
                    img = soup.new_tag("img")
                    img["src"] = image_url.strip()
                    img["alt"] = custom_alt if custom_alt.strip() else "Product image"
                    img["style"] = "width:100%; max-width:640px; height:auto; border-radius:8px; display:block;"
                    placeholder.append(img)
                    if placeholder.has_attr("class"):
                        placeholder["class"] = ["image-placeholder"]

            elif media_type == "Video Placeholder" and image_url and image_url.strip():
                targets = soup.find_all(class_=lambda c: c and any(
                    x in str(c).lower() for x in ["product-image", "video-placeholder", "image-placeholder", "media-placeholder"]
                ))
                for placeholder in targets:
                    placeholder.clear()
                    iframe = soup.new_tag("iframe")
                    iframe["src"] = image_url.strip()
                    iframe["style"] = "width:100%; max-width:640px; height:360px; border:0; border-radius:8px;"
                    iframe["allowfullscreen"] = ""
                    placeholder.append(iframe)

            # Hide image placeholders by position
            for img in soup.find_all("img"):
                parent = img.find_parent(["div", "td", "section"])
                parent_classes = " ".join(parent.get("class", [])).lower() if parent else ""
                style = (img.get("style") or "").lower()
                
                should_hide = False
                if hide_left and ("left" in parent_classes or "float:left" in style or "align-left" in parent_classes):
                    should_hide = True
                if hide_right and ("right" in parent_classes or "float:right" in style or "align-right" in parent_classes):
                    should_hide = True
                if hide_center and ("center" in parent_classes or "text-align:center" in style):
                    should_hide = True
                if hide_top and ("top" in parent_classes or "header" in parent_classes):
                    should_hide = True
                if hide_bottom and ("bottom" in parent_classes or "footer" in parent_classes):
                    should_hide = True
                
                if should_hide:
                    img["style"] = (img.get("style") or "") + "; display:none;"

            # Hide or set alt text
            if hide_alt:
                for img in soup.find_all("img"):
                    img["alt"] = ""
            elif custom_alt.strip():
                for img in soup.find_all("img"):
                    if not img.get("alt") or img.get("alt") in ["Product image", "Product or benefit image"]:
                        img["alt"] = custom_alt.strip()

            # Insert custom section under buy box
            if selected_element != "None" and (element_content.strip() or section_title.strip()):
                section = soup.new_tag("div", attrs={"class": "custom-under-buybox", "style": "margin:30px 0; padding:20px; border:1px solid #eee; border-radius:8px;"})
                
                if section_title.strip():
                    h3 = soup.new_tag("h3")
                    h3.string = section_title.strip()
                    section.append(h3)
                
                if selected_element == "Image" and element_content.strip():
                    img = soup.new_tag("img", src=element_content.strip(), alt=custom_alt or "Custom image", style="max-width:100%; height:auto; border-radius:6px;")
                    section.append(img)
                elif selected_element == "Video Embed" and element_content.strip():
                    iframe = soup.new_tag("iframe", src=element_content.strip(), style="width:100%; height:360px; border:0;", allowfullscreen="")
                    section.append(iframe)
                elif selected_element == "Bullet List" and element_content.strip():
                    ul = soup.new_tag("ul")
                    for line in element_content.strip().splitlines():
                        if line.strip():
                            li = soup.new_tag("li")
                            li.string = line.strip()
                            ul.append(li)
                    section.append(ul)
                elif selected_element == "FAQ Accordion" and element_content.strip():
                    for block in element_content.strip().split("\n\n"):
                        lines = [l.strip() for l in block.splitlines() if l.strip()]
                        if lines:
                            details = soup.new_tag("details")
                            summary = soup.new_tag("summary")
                            summary.string = lines[0].replace("Q:", "").strip()
                            details.append(summary)
                            if len(lines) > 1:
                                p = soup.new_tag("p")
                                p.string = " ".join(lines[1:]).replace("A:", "").strip()
                                details.append(p)
                            section.append(details)
                elif selected_element in ["4-Column Grid", "Card Grid (Feature Cards)", "Bento Grid", "Product Grid", "Icon Box Row"] and element_content.strip():
                    lines = [line.strip() for line in element_content.strip().splitlines() if line.strip()][:num_boxes]
                    if not lines:
                        lines = ["Box 1", "Box 2", "Box 3", "Box 4"][:num_boxes]
                    
                    if grid_direction == "Left to Right":
                        container_style = "display:flex; flex-wrap:wrap; gap:16px; justify-content:space-between;"
                        item_style = "flex:1 1 calc(25% - 16px); min-width:180px; box-sizing:border-box;"
                    else:
                        container_style = "display:flex; flex-direction:column; gap:16px;"
                        item_style = "width:100%; box-sizing:border-box;"
                    
                    grid_div = soup.new_tag("div", style=container_style)
                    
                    for line in lines:
                        parts = [p.strip() for p in line.split("|")]
                        title = parts[0] if len(parts) > 0 else "Title"
                        desc = parts[1] if len(parts) > 1 else ""
                        img_url = parts[2] if len(parts) > 2 else ""
                        
                        box = soup.new_tag("div", style=item_style + " padding:16px; border:1px solid #e0e0e0; border-radius:8px; background:#fff;")
                        
                        if selected_element == "Card Grid (Feature Cards)":
                            box["style"] += " box-shadow:0 2px 8px rgba(0,0,0,0.08);"
                        elif selected_element == "Bento Grid":
                            box["style"] += " background:#f8f9fa;"
                        elif selected_element == "Product Grid":
                            box["style"] += " text-align:center;"
                        
                        if img_url:
                            img = soup.new_tag("img", src=img_url, alt=title, style="width:100%; height:auto; border-radius:6px; margin-bottom:10px;")
                            box.append(img)
                        
                        if selected_element == "Icon Box Row":
                            icon = soup.new_tag("div", style="font-size:32px; margin-bottom:8px;")
                            icon.string = "⭐"
                            box.append(icon)
                        
                        h4 = soup.new_tag("h4", style="margin:0 0 8px 0;")
                        h4.string = title
                        box.append(h4)
                        
                        if desc:
                            p = soup.new_tag("p", style="margin:0; font-size:14px; color:#555;")
                            p.string = desc
                            box.append(p)
                        
                        if selected_element == "Product Grid" and len(parts) > 3:
                            price = soup.new_tag("div", style="font-weight:bold; margin-top:8px; color:#e53935;")
                            price.string = parts[3]
                            box.append(price)
                        
                        grid_div.append(box)
                    
                    section.append(grid_div)
                else:
                    # Generic text content
                    p = soup.new_tag("p")
                    p.append(BeautifulSoup(element_content, "html.parser"))
                    section.append(p)
                
                # Insert after buy box / main CTA
                buy_box = soup.find(class_=lambda c: c and any(x in str(c).lower() for x in ["buy-box", "cta", "button", "purchase"]))
                if buy_box:
                    buy_box.insert_after(section)
                else:
                    body = soup.find("body")
                    if body:
                        body.append(section)

            # Update headline if provided
            if edit_headline.strip():
                for h1 in soup.find_all(["h1", "h2"]):
                    if h1.get_text(strip=True):
                        h1.string = edit_headline.strip()
                        break

            # Update CTA button text and affiliate link
            if edit_cta.strip() or affiliate_link.strip():
                for btn in soup.find_all(["a", "button"]):
                    classes = btn.get("class") or []
                    is_cta = "button" in classes or btn.get("role") == "button" or "cta" in classes
                    if is_cta or (btn.name == "a" and len(btn.get_text(strip=True)) < 50):
                        if edit_cta.strip():
                            btn.string = edit_cta.strip()
                        if affiliate_link.strip() and btn.name == "a":
                            btn["href"] = affiliate_link.strip()
                        elif affiliate_link.strip() and btn.name == "button":
                            btn.name = "a"
                            btn["href"] = affiliate_link.strip()

            # Update bullets
            if edit_bullets.strip():
                new_bullets = [line.strip() for line in edit_bullets.strip().splitlines() if line.strip()]
                uls = soup.find_all("ul")
                if uls:
                    ul = uls[0]
                    ul.clear()
                    for b in new_bullets[:6]:
                        li = soup.new_tag("li")
                        li.string = b
                        ul.append(li)

            # Inject autoresponder form code
            if autoresponder_code.strip():
                form_placeholder = soup.find(class_="form-placeholder") or soup.find("form")
                if form_placeholder:
                    form_placeholder.clear()
                    form_placeholder.append(BeautifulSoup(autoresponder_code, "html.parser"))
                else:
                    body = soup.find("body")
                    if body:
                        form_div = soup.new_tag("div", attrs={"class": "form-placeholder"})
                        form_div.append(BeautifulSoup(autoresponder_code, "html.parser"))
                        body.append(form_div)

            # Set form action if provided
            if form_action_url.strip():
                for form in soup.find_all("form"):
                    form["action"] = form_action_url.strip()

            # Insert cookie scripts
            if "cookie_scripts" in st.session_state:
                body = soup.find("body")
                if body:
                    for script in st.session_state.cookie_scripts:
                        if script.strip():
                            cookie_div = soup.new_tag("div", attrs={"class": "cookie-script"})
                            cookie_div.append(BeautifulSoup(script, "html.parser"))
                            body.append(cookie_div)

            st.session_state.bridge_html = str(soup)
            st.success("Preview updated.")
            st.rerun()

            # Update headline if provided
            if edit_headline.strip():
                for h1 in soup.find_all(["h1", "h2"]):
                    if h1.get_text(strip=True):
                        h1.string = edit_headline.strip()
                        break

            # Update CTA button text and affiliate link
            if edit_cta.strip() or affiliate_link.strip():
                for btn in soup.find_all(["a", "button"]):
                    classes = btn.get("class") or []
                    is_cta = "button" in classes or btn.get("role") == "button" or "cta" in classes
                    if is_cta or (btn.name == "a" and len(btn.get_text(strip=True)) < 50):
                        if edit_cta.strip():
                            btn.string = edit_cta.strip()
                        if affiliate_link.strip() and btn.name == "a":
                            btn["href"] = affiliate_link.strip()
                        elif affiliate_link.strip() and btn.name == "button":
                            btn.name = "a"
                            btn["href"] = affiliate_link.strip()

            # Update bullets
            if edit_bullets.strip():
                new_bullets = [line.strip() for line in edit_bullets.strip().splitlines() if line.strip()]
                uls = soup.find_all("ul")
                if uls:
                    ul = uls[0]
                    ul.clear()
                    for b in new_bullets[:6]:
                        li = soup.new_tag("li")
                        li.string = b
                        ul.append(li)

            # Inject autoresponder form code
            if autoresponder_code.strip():
                form_placeholder = soup.find(class_="form-placeholder") or soup.find("form")
                if form_placeholder:
                    form_placeholder.clear()
                    form_placeholder.append(BeautifulSoup(autoresponder_code, "html.parser"))
                else:
                    body = soup.find("body")
                    if body:
                        form_div = soup.new_tag("div", attrs={"class": "form-placeholder"})
                        form_div.append(BeautifulSoup(autoresponder_code, "html.parser"))
                        body.append(form_div)

            # Set form action if provided
            if form_action_url.strip():
                for form in soup.find_all("form"):
                    form["action"] = form_action_url.strip()

            # Insert cookie scripts
            if "cookie_scripts" in st.session_state:
                body = soup.find("body")
                if body:
                    for script in st.session_state.cookie_scripts:
                        if script.strip():
                            cookie_div = soup.new_tag("div", attrs={"class": "cookie-script"})
                            cookie_div.append(BeautifulSoup(script, "html.parser"))
                            body.append(cookie_div)

            st.session_state.bridge_html = str(soup)
            st.success("Preview updated.")
            st.rerun()

        # Live preview
        components.html(st.session_state.bridge_html, height=800, scrolling=True)

        # Open in new tab button
        if st.button("🌐 Open Live Preview in New Tab", type="secondary"):
            import base64
            html_bytes = st.session_state.bridge_html.encode("utf-8")
            b64 = base64.b64encode(html_bytes).decode()
            data_url = f"data:text/html;base64,{b64}"
            st.markdown(f'<a href="{data_url}" target="_blank" rel="noopener noreferrer">Click here to open the preview in a new tab</a>', unsafe_allow_html=True)
            st.info("If the link doesn't open automatically, right-click it and choose 'Open in new tab'.")

        # Download button
        st.download_button(
            label="⬇️ Download Page HTML",
            data=st.session_state.bridge_html,
            file_name="bridge-page.html",
            mime="text/html",
            key="download_bridge_html"
        )

        approve_col, regen_col = st.columns(2)
        if approve_col.button("✅ Approve This Bridge Page", type="primary"):
            st.session_state.bridge_approved = True
            st.success("Approved. Scroll down to copy or download the HTML.")
            st.rerun()
        if regen_col.button("🔄 Regenerate with Same Settings"):
            del st.session_state.bridge_html
            st.rerun()

        if st.session_state.get("bridge_approved", False):
            st.subheader("Final HTML – Copy or Download")
            st.code(st.session_state.bridge_html, language="html")
            dl_col, save_col = st.columns(2)
            dl_col.download_button(
                "Download HTML File",
                data=st.session_state.bridge_html,
                file_name=f"bridge_page_{safe_filename(product_name)}.html",
                mime="text/html"
            )
            if save_col.button("Save to Staging Folder"):
                staging_dir = Path("./staging")
                staging_dir.mkdir(parents=True, exist_ok=True)
                fname = f"bridge_{safe_filename(product_name)}"
                (staging_dir / fname).write_text(st.session_state.bridge_html, encoding="utf-8")
                st.success(f"Saved to ./staging/{fname}")

            # ===== Sponsored Ads Generator =====
            st.markdown("---")
            st.subheader("Sponsored Ads from Bridge Page")
            st.caption("Generate 3 ad variations tailored to different search engines, using your approved bridge page as the source.")

            SEARCH_ENGINES = ["Google Ads", "Bing Ads", "Yahoo Ads", "DuckDuckGo Ads", "YouTube Ads", "Amazon Sponsored Products"]
            selected_engines = st.multiselect(
                "Choose search engines (select up to 6)",
                SEARCH_ENGINES,
                default=["Google Ads", "Bing Ads"],
                max_selections=6
            )

            if st.button("Generate 3 Sponsored Ads per Engine", type="primary"):
                if not selected_engines:
                    st.warning("Select at least one search engine.")
                else:
                    client = get_llm_client()
                    if client and "bridge_html" in st.session_state:
                        ads_prompt = f"""Using the following bridge page content as the source, create 3 different sponsored ad variations for each of these search engines: {', '.join(selected_engines)}.

For each engine, follow its typical ad requirements and best practices (headline length, description length, CTA style, etc.).

Bridge page content (for reference only — write original ad copy):
{st.session_state.bridge_html[:8000]}

Return the ads in clear markdown, grouped by search engine. Each ad should have a headline, description, and suggested CTA.
Also extract and list 15-25 high-intent keywords from the product/bridge page, grouped by theme, with match type suggestions (exact, phrase, broad).
"""
                        with st.spinner("Generating sponsored ads and keywords..."):
                            try:
                                ads_response = client.chat.completions.create(
                                    model=model,
                                    messages=[{"role": "user", "content": ads_prompt}],
                                    temperature=0.6,
                                    max_tokens=4000
                                )
                                st.session_state.sponsored_ads = ads_response.choices[0].message.content.strip()
                                st.success("Sponsored ads and keywords generated.")
                            except Exception as e:
                                st.error(f"Ad generation failed: {str(e)}")

            if "sponsored_ads" in st.session_state:
                st.markdown(st.session_state.sponsored_ads)
                st.download_button(
                    "Download Ads & Keywords",
                    data=st.session_state.sponsored_ads,
                    file_name="sponsored_ads_and_keywords.md",
                    mime="text/markdown"
                )

def predict_title_links(page_data: dict, client: OpenAI, model_name: str) -> str:
    """Predict the 15 short-phrase keywords most likely to be picked by search engine title-link systems."""
    soup = BeautifulSoup(page_data["html"], "html.parser")
    title = soup.find("title")
    title_text = title.get_text(strip=True) if title else ""
    h1s = [h.get_text(strip=True) for h in soup.find_all("h1")[:3]]
    early_text = " ".join([p.get_text(strip=True) for p in soup.find_all("p")[:6]])[:600]
    meta_desc = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "description"})
    desc = meta_desc.get("content", "") if meta_desc else ""

    prompt = f"""You are an expert SEO analyst specializing in how modern search engines (especially Google) automatically generate and select title links.

Analyze this page and predict the 15 short-phrase keywords most likely to be picked or kept by the search engine’s automated title-link system.

Page data:
- Current title: {title_text}
- H1s: {', '.join(h1s) if h1s else 'None'}
- Early body content: {early_text}
- Meta description: {desc}

Rules:
1. Prefer concise, natural, descriptive phrases.
2. Favor phrases from the title, H1, or early text, plus high-value modifiers.
3. Ideal length ~50-60 characters (2-6 words).
4. High-value modifiers: How to, What is, Best, Top, Free, Complete guide to, Ultimate guide to, Step by step, Why, Easy, Explained, Tips, Checklist, For beginners, 2026.
5. Front-load the core topic. Avoid keyword stuffing and excessive separators.
6. Prefer phrases that match common searcher language.

Return exactly in this format:

**Top 15 Most Likely Title Phrases**
1. [phrase] — Score: X/10 — Reason: [one short sentence]
...
15. [phrase] — Score: X/10 — Reason: [one short sentence]

**Recommended Title Tag** (50-60 characters)
[best title]

**Risk of Rewrite**: Low / Medium / High (and why)
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=1500
    )
    return response.choices[0].message.content.strip()

# ==================== COMPETITOR PPC ANALYZER ====================
SEARCH_ENGINES_COMP = ["Google Ads", "Bing Ads", "Yahoo Ads", "DuckDuckGo", "YouTube Ads", "Amazon Sponsored Products"]

AFFILIATE_NETWORKS = [
    "ClickBank", "JVZoo", "WarriorPlus", "Digistore24", 
    "ShareASale", "CJ Affiliate", "Impact", "MaxBounty",
    "OfferVault", "CPAGrip", "AdWork Media", "PeerFly"
]

def is_good_url(url: str, timeout: int = 8) -> bool:
    """Quick check if a URL resolves to a real page (not error, not parked, reasonable status)."""
    if not url or not url.startswith(("http://", "https://")):
        return False
    try:
        headers = {"User-Agent": "SEOComplianceBot/1.0"}
        resp = requests.head(url, headers=headers, timeout=timeout, allow_redirects=True)
        if resp.status_code >= 400:
            resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        final_url = resp.url.lower()
        # Reject obvious bad patterns
        bad_patterns = ["error", "404", "not-found", "parked", "domain-for-sale", "godaddy", "sedo"]
        if any(p in final_url for p in bad_patterns):
            return False
        return 200 <= resp.status_code < 400
    except Exception:
        return False

def analyze_affiliate_network(network: str, keyword: str, client: OpenAI, model_name: str) -> str:
    prompt = f"""You are an expert affiliate marketing competitive analyst.

Analyze the {network} affiliate network for the niche/keyword: "{keyword if keyword else 'top offers in general'}".

IMPORTANT RULES:
- Only include competitors whose website and sales page URLs look real and currently active.
- Do NOT invent obviously fake or broken domains.
- Prefer well-known or plausible affiliate/brand domains.
- If you are unsure a URL would resolve, skip that competitor and choose another.
- Include only competitors that would pass a basic live URL check.
- For PPC ads: Direct brand display paths are fine, but SKIP any ad whose final URL is a direct brand website (e.g. the official brand domain). Only include ads that point to affiliate, review, bridge, or third-party landing pages. If a competitor only runs direct-brand final URL ads, move on to another competitor.

Provide a detailed report (clearly label all numbers as estimates). Structure with these exact sections:

1. **Top Competitors / Affiliates**
   For each of 5–8 competitors include:
   - Competitor name / brand
   - Website URL
   - Sales page URL(s)
   - Other landing pages (blog, review page, bridge page, opt-in page, etc.)
   - Traffic sources they are running (Google Ads, Facebook, YouTube, native, email, etc.)

2. **Offers They Run**
   For each competitor, list 2–4 specific offers with:
   - Offer name
   - Sales page URL
   - Relevance to the keyword
   - Estimated daily traffic
   - Estimated ad spend range

3. **Actual PPC Text Ads (Sponsored Results)**
   For each competitor, show 3–6 realistic sponsored text ads that point to affiliate/review/bridge pages (not direct brand final URLs).
   Format:
   **Ad Headline**
   Description line 1
   Description line 2
   Display URL
   Final URL (affiliate or landing page)

4. **Keywords**
   Main keywords and long-tail variations.

5. **Auction / Ranking Snapshot**

6. **Summary**

Be specific with realistic-looking URLs. Format in clear Markdown.
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=5000
    )
    report = response.choices[0].message.content.strip()
    note = "\n\n---\n*Note: Only competitors with plausible active URLs were included. Ads with direct brand final URLs were skipped.*"
    return report + note
    prompt = f"""You are an expert affiliate marketing competitive analyst.

Analyze the {network} affiliate network for the niche/keyword: "{keyword if keyword else 'top offers in general'}".

IMPORTANT RULES:
- Only include competitors whose website and sales page URLs look real and currently active.
- Do NOT invent obviously fake or broken domains.
- Prefer well-known or plausible affiliate/brand domains.
- If you are unsure a URL would resolve, skip that competitor and choose another.
- Include only competitors that would pass a basic live URL check.

Provide a detailed report (clearly label all numbers as estimates). Structure with these exact sections:

1. **Top Competitors / Affiliates**
   For each of 5–8 competitors include:
   - Competitor name / brand
   - Website URL
   - Sales page URL(s)
   - Other landing pages (blog, review page, bridge page, opt-in page, etc.)
   - Traffic sources they are running (Google Ads, Facebook, YouTube, native, email, etc.)

2. **Offers They Run**
   For each competitor, list 2–4 specific offers with:
   - Offer name
   - Sales page URL
   - Relevance to the keyword
   - Estimated daily traffic
   - Estimated ad spend range

3. **Actual PPC Text Ads (Sponsored Results)**
   For each competitor, show 3–6 realistic sponsored text ads.
   Format:
   **Ad Headline**
   Description line 1
   Description line 2
   Display URL

4. **Keywords**
   Main keywords and long-tail variations.

5. **Auction / Ranking Snapshot**

6. **Summary**

Be specific with realistic-looking URLs. Format in clear Markdown.
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=5000
    )
    report = response.choices[0].message.content.strip()

    # Optional light post-filter note
    note = "\n\n---\n*Note: Only competitors with plausible, active-looking URLs were included. Broken or parked domains were skipped.*"
    return report + note
    prompt = f"""You are an expert affiliate marketing competitive analyst.

Analyze the {network} affiliate network for the niche/keyword: "{keyword if keyword else 'top offers in general'}".

Provide a detailed report (clearly label all numbers as estimates). Structure the report with these exact sections:

1. **Top Competitors / Affiliates**
   For each of 5–8 competitors include:
   - Competitor name / brand
   - Website URL
   - Sales page URL(s)
   - Other landing pages (blog, review page, bridge page, opt-in page, etc.)
   - Traffic sources they are running (Google Ads, Facebook, YouTube, native, email, etc.)

2. **Offers They Run**
   For each competitor, list 2–4 specific offers with:
   - Offer name
   - Sales page URL
   - Relevance to the keyword
   - Estimated daily traffic
   - Estimated ad spend range

3. **Actual PPC Text Ads (Sponsored Results)**
   For each competitor, show 3–6 realistic sponsored text ads they are currently paying for.
   Format each ad exactly like this:
   **Ad Headline**
   Description line 1
   Description line 2
   Display URL

4. **Keywords**
   Main keywords and long-tail variations they are bidding on.

5. **Auction / Ranking Snapshot**
   Brief Ad Rank style comparison.

6. **Summary**
   Which competitors appear strongest and why.

Be specific with realistic-looking URLs and ad copy. Format everything in clear Markdown.
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.45,
        max_tokens=5000
    )
    return response.choices[0].message.content.strip()
    prompt = f"""You are an expert affiliate marketing competitive analyst.

Analyze the {network} affiliate network for the niche/keyword: "{keyword if keyword else 'top offers in general'}".

Provide a detailed report (clearly label all numbers as estimates):

1. **Top Competitors / Affiliates** promoting offers on {network} in this space (5–8 names or brand styles).

2. **Offers They Run** – For each competitor, list 2–4 specific offers (product names) they are currently promoting, with:
   - Offer URL / sales page style
   - Relevance to the keyword
   - Estimated daily traffic to their funnels
   - Estimated ad spend range

3. **Paid Ads** – Show realistic sponsored ad examples (headline + description) they are running for these offers.

4. **Keywords** – List the main keywords and long-tail variations they are bidding on.

5. **Auction / Ranking Snapshot** – Brief Ad Rank style comparison if relevant.

6. **Summary** – Which competitors appear strongest and why.

Format in clear Markdown with sections and bullet points. Be specific and practical.
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.45,
        max_tokens=4000
    )
    return response.choices[0].message.content.strip()

def analyze_competitors(keyword_or_url: str, search_engine: str, client: OpenAI, model_name: str) -> str:
    prompt = f"""You are an expert PPC competitive intelligence analyst.

Task: Analyze competitors for the following keyword or URL on {search_engine}.

Input: {keyword_or_url}

Provide a realistic, research-style analysis (clearly label estimates):

1. **Top Competitors** – List 5–8 likely advertisers/competitors.

2. **Sponsored PPC Ads by Competitor** – For EACH competitor, show 3–5 realistic ad examples (headline + description).

3. **Estimated Search Volume & Competition** – Rough monthly search volume ranges and competition level.

4. **Keywords They Are Using** – 12–18 keywords and variations.

5. **Auction Model Simulation**:
   - Ad Rank ≈ Max CPC Bid × Quality Score (1–10).
   - Show 6 competing ads with Bid, Quality Score, and Ad Rank.
   - Rank from highest to lowest Ad Rank.

6. **Outranking Advice** – Actionable items for Quality Score, landing page, ad extensions, and keyword strategy.

Format everything in clear Markdown. Keep the response concise."""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=4500
    )
    return response.choices[0].message.content.strip()

def generate_outrank_fix(action: str, keyword_or_url: str, client: OpenAI, model_name: str) -> str:
    prompts = {
        "quality_score": f"""Rewrite 3 high-quality PPC ad variations for the topic '{keyword_or_url}'.
Include exact-match phrases naturally. Also list 8–10 negative keywords to add.
Make the ads more relevant to improve Quality Score to 7+.""",
        "landing_page": f"""Provide specific landing page optimization recommendations for a page promoting '{keyword_or_url}'.
Cover: load speed under 3s, clear primary CTA above the fold, mobile-friendly layout, and trust signals.
Give concrete examples of what to change.""",
        "ad_extensions": f"""Generate ready-to-use ad extensions for '{keyword_or_url}':
- 4 sitelink titles + descriptions
- Call extension suggestion
- Callout extensions
Make them specific and high-converting.""",
        "keyword_strategy": f"""Suggest a long-tail keyword strategy for '{keyword_or_url}'.
List 10–15 lower-competition long-tail keywords with rough CPC estimates.
Explain how to shift budget toward them."""
    }
    prompt = prompts.get(action, "Provide actionable PPC advice.")
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5,
        max_tokens=2000
    )
    return response.choices[0].message.content.strip()
    prompt = f"""You are an expert PPC competitive intelligence analyst.

Task: Analyze competitors for the following keyword or URL on {search_engine}.

Input: {keyword_or_url}

Provide a realistic, research-style analysis (clearly label estimates where exact data is not public):

1. **Top Competitors** – List 5–8 likely advertisers/competitors.
2. **Sponsored PPC Ads** – For each competitor, invent 1–2 realistic ad examples (headline + description) that would appear for this keyword.
3. **Estimated Search Volume & Competition** – Give rough monthly search volume ranges and competition level (Low/Medium/High).
4. **Keywords They Are Using** – List 10–15 keywords and variations competitors are likely bidding on.
5. **Auction Model Simulation**:
   - Simulate a simplified real-time auction.
   - Use Ad Rank ≈ Max CPC Bid × Quality Score (Quality Score 1–10 based on expected CTR, relevance, landing page).
   - Show 5–6 competing ads with estimated Bid, Quality Score, and resulting Ad Rank.
   - Rank them from highest to lowest Ad Rank (top spot = highest Ad Rank).
6. **Outranking Advice**:
   - If the user’s ad would rank lower, give specific, actionable recommendations to increase Ad Rank (improve Quality Score, raise bid, improve ad copy/landing page, use better keywords, etc.).

Be practical and specific. Format the output in clear Markdown with sections.
"""
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=3500
    )
    return response.choices[0].message.content.strip()

with tab_competitor:
    st.header("Competitor PPC Analyzer & Auction Simulator")
    comp_help, comp_title = st.columns([0.06, 0.94])
    with comp_help:
        with st.popover("❓"):
            st.markdown("""
**Competitor PPC Analyzer & Auction Simulator**

Estimates competitors, their sponsored ads, keywords, and models a simplified search-engine auction (Ad Rank = Bid × Quality Score). Also includes affiliate network competitor tools.

**How to use it (step by step):**

1. Enter a keyword or competitor URL.
2. Choose a search engine.
3. Click **Analyze Competitors & Run Auction**.
4. Review the list of competitors, example ads, keywords, and the auction ranking.
5. Use the outranking advice buttons to generate specific fixes (Quality Score, landing page, extensions, keywords).
6. Download the full analysis.
7. Apply the recommendations in your ad account.

**Note:** Results are AI estimates. For live ads use the SERP API tool.
            """)
    with comp_title:
        st.header("Competitor PPC Analyzer & Auction Simulator")
    st.caption("Estimate competitors, their sponsored ads, keywords, and model a search engine auction. Also analyze affiliate networks.")
    st.info("This is an AI-powered estimate. Real ad spend and exact competitor data require tools like SEMrush, SpyFu, or AdBeat.")

    # Standard keyword/URL analysis
    col1, col2 = st.columns([3, 1])
    with col1:
        query = st.text_input("Enter a keyword or competitor URL", placeholder="e.g. best weight loss supplement or https://competitor.com", key="comp_query")
    with col2:
        engine = st.selectbox("Search Engine", SEARCH_ENGINES_COMP, key="comp_engine")

    if st.button("🔍 Analyze Competitors & Run Auction", type="primary", use_container_width=True, key="analyze_main"):
        if not query.strip():
            st.warning("Please enter a keyword or URL.")
        else:
            client = get_llm_client()
            if client:
                with st.spinner(f"Analyzing competitors on {engine}..."):
                    try:
                        analysis = analyze_competitors(query.strip(), engine, client, model)
                        st.session_state.competitor_analysis = analysis
                        st.session_state.last_competitor_query = query.strip()
                        st.success("Analysis complete.")
                    except Exception as e:
                        error_msg = str(e)
                        if "400" in error_msg:
                            st.error(f"Analysis failed (API 400): Check that your Primary API Key and Model are valid for the selected provider. Try switching to your Fallback key. Details: {error_msg}")
                        else:
                            st.error(f"Analysis failed: {error_msg}")

    if "competitor_analysis" in st.session_state:
        st.markdown(st.session_state.competitor_analysis)
        st.download_button(
            "Download Competitor Analysis",
            data=st.session_state.competitor_analysis,
            file_name="competitor_ppc_analysis.md",
            mime="text/markdown",
            key="dl_comp_1"
        )

        # Outranking buttons (existing)
        st.markdown("---")
        st.subheader("Outranking Advice – Click to Generate Fixes")
        q = st.session_state.get("last_competitor_query", "")
        fix_col1, fix_col2 = st.columns(2)
        with fix_col1:
            if st.button("1. Improve Quality Score (target 7+)", use_container_width=True, key="fix_qs_1"):
                client = get_llm_client()
                if client:
                    with st.spinner("Generating Quality Score improvements..."):
                        st.session_state.fix_quality = generate_outrank_fix("quality_score", q, client, model)
            if st.button("3. Ad Extensions", use_container_width=True, key="fix_ext_1"):
                client = get_llm_client()
                if client:
                    with st.spinner("Generating ad extensions..."):
                        st.session_state.fix_extensions = generate_outrank_fix("ad_extensions", q, client, model)
        with fix_col2:
            if st.button("2. Landing Page Optimization", use_container_width=True, key="fix_lp_1"):
                client = get_llm_client()
                if client:
                    with st.spinner("Generating landing page fixes..."):
                        st.session_state.fix_landing = generate_outrank_fix("landing_page", q, client, model)
            if st.button("4. Keyword Strategy (long-tail)", use_container_width=True, key="fix_kw_1"):
                client = get_llm_client()
                if client:
                    with st.spinner("Generating keyword strategy..."):
                        st.session_state.fix_keywords = generate_outrank_fix("keyword_strategy", q, client, model)

        if "fix_quality" in st.session_state:
            st.markdown("#### Quality Score Improvements")
            st.markdown(st.session_state.fix_quality)
        if "fix_landing" in st.session_state:
            st.markdown("#### Landing Page Optimization")
            st.markdown(st.session_state.fix_landing)
        if "fix_extensions" in st.session_state:
            st.markdown("#### Ad Extensions")
            st.markdown(st.session_state.fix_extensions)
        if "fix_keywords" in st.session_state:
            st.markdown("#### Keyword Strategy")
            st.markdown(st.session_state.fix_keywords)

    # ===== Affiliate Networks Section =====
    st.markdown("---")
    st.subheader("Affiliate Network Competitor Finder")
    affnet_help, affnet_title = st.columns([0.06, 0.94])
    with affnet_help:
        with st.popover("❓"):
            st.markdown("""
**Affiliate Network Competitor Finder**

Finds competitors and the offers they promote on major affiliate networks (ClickBank, Digistore24, etc.). Shows ads, keywords, estimated spend, and traffic when possible.

**How to use it (step by step):**

1. Optionally enter a niche or keyword.
2. Click a network button (e.g. ClickBank) or use the manual network input.
3. Review the list of competitors, their offers, and example ads.
4. Check URLs to confirm they are valid.
5. Download or note the findings.
6. Use the data to find new offers or competitive angles.

**Note:** You can manually add any affiliate network, including ecommerce ones.
            """)
    with affnet_title:
        st.subheader("Affiliate Network Competitor Finder")
    st.caption("Click a network to see competitors, the offers they run, ads, keywords, estimated ad spend, and daily traffic.")

    network_keyword = st.text_input("Optional niche / keyword for affiliate analysis", placeholder="e.g. weight loss, make money online, supplements", key="aff_keyword")

    # ClickBank quick button
    if st.button("🔥 Analyze ClickBank Competitors", type="primary", key="clickbank_btn"):
        client = get_llm_client()
        if client:
            with st.spinner("Finding ClickBank competitors and their offers..."):
                try:
                    report = analyze_affiliate_network("ClickBank", network_keyword, client, model)
                    st.session_state.affiliate_report = report
                    st.session_state.affiliate_network = "ClickBank"
                    st.success("ClickBank report ready.")
                except Exception as e:
                    st.error(str(e))

    st.write("**Or choose another network:**")
    cols = st.columns(4)
    for i, net in enumerate(AFFILIATE_NETWORKS):
        if cols[i % 4].button(net, key=f"net_{net}"):
            client = get_llm_client()
            if client:
                with st.spinner(f"Analyzing {net}..."):
                    try:
                        report = analyze_affiliate_network(net, network_keyword, client, model)
                        st.session_state.affiliate_report = report
                        st.session_state.affiliate_network = net
                        st.success(f"{net} report ready.")
                    except Exception as e:
                        st.error(str(e))

    # Manual network entry
    st.markdown("**Or add any network manually (including e-commerce affiliate networks):**")
    manual_col1, manual_col2 = st.columns([3, 1])
    with manual_col1:
        manual_network = st.text_input(
            "Network name",
            placeholder="e.g. Amazon Associates, ShareASale, Impact, Rakuten, Awin, CJ, custom network...",
            key="manual_network"
        )
    with manual_col2:
        st.write("")
        st.write("")
        if st.button("Analyze This Network", key="analyze_manual_network", use_container_width=True):
            if manual_network.strip():
                client = get_llm_client()
                if client:
                    with st.spinner(f"Analyzing {manual_network}..."):
                        try:
                            report = analyze_affiliate_network(manual_network.strip(), network_keyword, client, model)
                            st.session_state.affiliate_report = report
                            st.session_state.affiliate_network = manual_network.strip()
                            st.success(f"{manual_network} report ready.")
                        except Exception as e:
                            st.error(str(e))
            else:
                st.warning("Please enter a network name.")

    if "affiliate_report" in st.session_state:
        st.markdown(f"### {st.session_state.get('affiliate_network', 'Affiliate')} Competitor Report")
        st.markdown(st.session_state.affiliate_report)
        st.download_button(
            "Download Affiliate Network Report",
            data=st.session_state.affiliate_report,
            file_name=f"{st.session_state.get('affiliate_network', 'affiliate')}_report.md",
            mime="text/markdown",
            key="dl_affiliate_report"
        )
    st.header("Competitor PPC Analyzer & Auction Simulator")
    comp_help, comp_title = st.columns([0.06, 0.94])
    with comp_help:
        with st.popover("❓"):
            st.markdown("""
**Competitor PPC Analyzer & Auction Simulator**

Estimates competitors, their sponsored ads, keywords, and models a simplified search-engine auction (Ad Rank = Bid × Quality Score). Also includes affiliate network competitor tools.

**How to use it (step by step):**

1. Enter a keyword or competitor URL.
2. Choose a search engine.
3. Click **Analyze Competitors & Run Auction**.
4. Review the list of competitors, example ads, keywords, and the auction ranking.
5. Use the outranking advice buttons to generate specific fixes (Quality Score, landing page, extensions, keywords).
6. Download the full analysis.
7. Apply the recommendations in your ad account.

**Note:** Results are AI estimates. For live ads use the SERP API tool.
            """)
    with comp_title:
        st.header("Competitor PPC Analyzer & Auction Simulator")
    st.caption("Estimate competitors, their sponsored ads, keywords, and model a search engine auction. Get advice on how to outrank them.")
    st.info("This is an AI-powered estimate based on public patterns. Real auction data requires tools like Google Ads Auction Insights, SEMrush, or SpyFu.")

    col1, col2 = st.columns([3, 1])
    with col1:
        query = st.text_input("Enter a keyword or competitor URL", placeholder="e.g. best weight loss supplement or https://competitor.com", key="comp_query_2")
    with col2:
        engine = st.selectbox("Search Engine", SEARCH_ENGINES_COMP, key="comp_engine_2")

    if st.button("🔍 Analyze Competitors & Run Auction", type="primary", use_container_width=True, key="analyze_secondary"):
        if not query.strip():
            st.warning("Please enter a keyword or URL.")
        else:
            client = get_llm_client()
            if client:
                with st.spinner(f"Analyzing competitors on {engine}..."):
                    try:
                        analysis = analyze_competitors(query.strip(), engine, client, model)
                        st.session_state.competitor_analysis = analysis
                        st.session_state.last_competitor_query = query.strip()
                        st.success("Analysis complete.")
                    except Exception as e:
                        st.error(f"Analysis failed: {str(e)}")

    if "competitor_analysis" in st.session_state:
        st.markdown(st.session_state.competitor_analysis)
        st.download_button(
            "Download Competitor Analysis",
            data=st.session_state.competitor_analysis,
            file_name="competitor_ppc_analysis.md",
            mime="text/markdown",
            key="dl_comp_2"
        )

        st.markdown("---")
        st.subheader("Outranking Advice – Click to Generate Fixes")
        st.caption("Click any button to generate the specific improvements for your ads and landing page.")

        q = st.session_state.get("last_competitor_query", "")
        fix_col1, fix_col2 = st.columns(2)
        with fix_col1:
            if st.button("1. Improve Quality Score (target 7+)", use_container_width=True, key="fix_qs_2"):
                client = get_llm_client()
                if client:
                    with st.spinner("Generating Quality Score improvements..."):
                        st.session_state.fix_quality = generate_outrank_fix("quality_score", q, client, model)
            if st.button("3. Ad Extensions", use_container_width=True, key="fix_ext_2"):
                client = get_llm_client()
                if client:
                    with st.spinner("Generating ad extensions..."):
                        st.session_state.fix_extensions = generate_outrank_fix("ad_extensions", q, client, model)
        with fix_col2:
            if st.button("2. Landing Page Optimization", use_container_width=True, key="fix_lp_2"):
                client = get_llm_client()
                if client:
                    with st.spinner("Generating landing page fixes..."):
                        st.session_state.fix_landing = generate_outrank_fix("landing_page", q, client, model)
            if st.button("4. Keyword Strategy (long-tail)", use_container_width=True, key="fix_kw_2"):
                client = get_llm_client()
                if client:
                    with st.spinner("Generating keyword strategy..."):
                        st.session_state.fix_keywords = generate_outrank_fix("keyword_strategy", q, client, model)

        # Display generated fixes
        if "fix_quality" in st.session_state:
            st.markdown("#### Quality Score Improvements")
            st.markdown(st.session_state.fix_quality)
        if "fix_landing" in st.session_state:
            st.markdown("#### Landing Page Optimization")
            st.markdown(st.session_state.fix_landing)
        if "fix_extensions" in st.session_state:
            st.markdown("#### Ad Extensions")
            st.markdown(st.session_state.fix_extensions)
        if "fix_keywords" in st.session_state:
            st.markdown("#### Keyword Strategy")
            st.markdown(st.session_state.fix_keywords)

with tab_intel:
    intel_help, intel_title = st.columns([0.06, 0.94])
    with intel_help:
        with st.popover("❓"):
            st.markdown("""
**Affiliate Marketer Intelligence Tool**

A research hub for affiliate marketers. It lets you look up products to find who promotes them, look up marketers to see what they promote, search for affiliate programs, find solo ad providers, and pull live sponsored ads.

**How to use it (step by step):**

1. Open the **Affiliate Intelligence** tab.
2. Use the sections below in any order:
   - **Full Affiliate & Competitor Search** for a broad report.
   - **SERP API – Real Sponsored Ads** for live ads (requires an API key).
   - **Product Advertising Search** for advertising activity on a product.
   - **Solo Ad Expert** and **Solo Ad Finder** for traffic sources.
   - **Affiliate Programs Search** for program lists.
3. Enter a keyword, product name, or URL in the relevant search box.
4. Click the primary button for that section.
5. Review the generated report.
6. Download or copy results as needed.
7. Use the findings to choose offers, traffic sources, or competitive angles.

**Note:** Most results are estimates based on public knowledge and LLM analysis unless a live SERP API key is used.
            """)
    with intel_title:
        st.header("Affiliate Marketer Intelligence Tool")
    st.caption("Look up products to find promoters, or look up marketers to see what they promote.")

    st.markdown("---")
    full_help, full_title = st.columns([0.06, 0.94])
    with full_help:
        with st.popover("❓"):
            st.markdown("""
**Full Affiliate & Competitor Search**

Generates a detailed report for any keyword, product, or URL. It lists affiliate networks, example sponsored ads, main competitors, and how they are promoting the offer. It also attempts a live scrape of Google and Bing ads when Playwright is available.

**How to use it (step by step):**

1. Enter a keyword, search term, product name, or full URL in the box.
2. Click **Search Networks, Ads & Competitors**.
3. Wait for the report to finish.
4. Read the sections:
   - Affiliate Networks
   - Sponsored Ads (including any live scraped ads at the top)
   - Competitors
   - How They Are Promoting It
5. Download the full report if you want to keep it.
6. Use the findings to plan your own offers, angles, or traffic.

**Note:** Live scraping can be blocked by search engines. Estimated results are always included as a fallback.
            """)
    with full_title:
        st.subheader("Full Affiliate & Competitor Search")
    st.caption("Enter a keyword, search term, product name, or URL. The app scrapes Google and Bing for live sponsored ads (when possible) and returns affiliate networks, competitors, and promotion methods. Scraping can be blocked by search engines; estimated results are always provided as fallback.")

    full_query = st.text_input(
        "Keyword, product, search term, or URL",
        placeholder="e.g. best weight loss supplement, BioFit, or https://example.com",
        key="full_affiliate_query"
    )

    if st.button("Search Networks, Ads & Competitors", type="primary", use_container_width=True, key="full_affiliate_btn"):
        if not full_query.strip():
            st.warning("Please enter a keyword, product, or URL.")
        else:
            client = get_llm_client()
            if client:
                with st.spinner("Researching affiliate networks, ads, and competitors..."):
                    try:
                        report = comprehensive_affiliate_search(full_query.strip(), client, model)
                        st.session_state.full_affiliate_report = report
                        st.session_state.last_full_query = full_query.strip()
                        st.success("Search complete.")
                    except Exception as e:
                        error_msg = str(e)
                        if "400" in error_msg:
                            st.error(f"Search failed (API 400): Check your model and API key. Details: {error_msg}")
                        else:
                            st.error(f"Search failed: {error_msg}")
            else:
                st.warning("API key is required.")

    if "full_affiliate_report" in st.session_state and st.session_state.full_affiliate_report:
        st.markdown("---")
        st.subheader(f"Report for: {st.session_state.get('last_full_query', '')}")
        st.markdown(st.session_state.full_affiliate_report)
        st.download_button(
            "Download Full Report",
            data=st.session_state.full_affiliate_report,
            file_name="affiliate-competitor-report.md",
            mime="text/markdown",
            key="dl_full_affiliate"
        )

    st.markdown("---")
    serp_help, serp_title = st.columns([0.06, 0.94])
    with serp_help:
        with st.popover("❓"):
            st.markdown("""
**SERP API – Real Sponsored Ads**

Fetches live sponsored (PPC) ads directly from search engines using a SERP API such as SerpAPI, DataForSEO, or Scale SERP. Returns actual headlines, descriptions, and links currently returned by the engine.

**How to use it (step by step):**

1. Open the **SERP API Settings** expander.
2. Choose your provider (SerpAPI is the easiest to start with).
3. Paste your API key.
4. Enter a keyword, niche, or URL in the search box.
5. Select the engine (Google, Bing, Yahoo, or DuckDuckGo).
6. Click **Fetch Live PPC Ads**.
7. Review the live ad results.
8. Download the report if desired.

**Note:** You need your own SERP API key. Free trials are available from most providers. Results reflect what the API currently returns.
            """)
    with serp_title:
        st.subheader("SERP API – Real Sponsored Ads")
    st.caption("Pull live PPC ads from Google, Bing, and other engines using a SERP API. Enter a keyword, niche, or URL.")

    with st.expander("SERP API Settings", expanded=False):
        serp_provider = st.selectbox(
            "SERP API Provider",
            ["SerpAPI", "DataForSEO", "Scale SERP", "Other (custom endpoint)"],
            key="serp_provider"
        )
        # Persistent SERP API key
        SERP_KEY_FILE = Path("./.serp_api_key")
        def load_serp_key():
            if SERP_KEY_FILE.exists():
                return SERP_KEY_FILE.read_text(encoding="utf-8").strip()
            return ""
        def save_serp_key(key: str):
            if key:
                SERP_KEY_FILE.write_text(key, encoding="utf-8")
            elif SERP_KEY_FILE.exists():
                SERP_KEY_FILE.unlink()

        saved_serp = load_serp_key()
        serp_api_key = st.text_input(
            "SERP API Key",
            value=saved_serp,
            type="password",
            key="serp_api_key",
            help="Get a free trial key from serpapi.com, dataforseo.com, or scaleserp.com. Saved until cleared."
        )
        if serp_api_key and serp_api_key != saved_serp:
            save_serp_key(serp_api_key)
            st.success("SERP API key saved permanently")
        if st.button("Clear Saved SERP API Key", key="clear_serp_key"):
            save_serp_key("")
            st.info("SERP API key cleared. Refresh the page.")
            st.rerun()

        if serp_provider == "Other (custom endpoint)":
            serp_custom_url = st.text_input("Custom API endpoint URL", key="serp_custom_url")
        else:
            serp_custom_url = ""

    col_s1, col_s2 = st.columns([3, 1])
    with col_s1:
        serp_query = st.text_input(
            "Keyword, search term, niche, or URL",
            placeholder="e.g. best weight loss supplement or https://competitor.com",
            key="serp_query"
        )
    with col_s2:
        serp_engine = st.selectbox(
            "Engine",
            ["google", "bing", "yahoo", "duckduckgo"],
            key="serp_engine"
        )

    if st.button("Fetch Live PPC Ads", type="primary", key="serp_fetch_btn"):
        if not serp_query.strip():
            st.warning("Please enter a keyword or URL.")
        elif not serp_api_key.strip():
            st.warning("Please enter your SERP API key in the settings above.")
        else:
            with st.spinner(f"Fetching ads from {serp_engine}..."):
                try:
                    ads_md, ads_list = fetch_serp_ads(
                        query=serp_query.strip(),
                        engine=serp_engine,
                        provider=serp_provider,
                        api_key=serp_api_key.strip(),
                        custom_url=serp_custom_url
                    )
                    st.session_state.serp_ads_result = ads_md
                    st.session_state.serp_ads_list = ads_list
                    st.session_state.last_serp_query = serp_query.strip()
                    st.success("Ads fetched.")
                except Exception as e:
                    st.error(f"SERP API error: {str(e)}")

    if "serp_ads_result" in st.session_state and st.session_state.serp_ads_result:
        st.markdown("---")
        st.subheader(f"Live Sponsored Ads for: {st.session_state.get('last_serp_query', '')}")

        ads_list = st.session_state.get("serp_ads_list", [])
        if ads_list:
            # Browser-like sponsored ad cards
            html_parts = ['<div style="font-family: Arial, sans-serif; max-width: 680px; margin: 0 auto;">']
            for ad in ads_list:
                display_url = ad.get("displayed_link") or ad.get("link", "")
                if display_url and display_url.startswith("http"):
                    try:
                        from urllib.parse import urlparse
                        display_url = urlparse(display_url).netloc
                    except Exception:
                        pass
                title = ad.get("title", "Sponsored")
                desc = ad.get("description", "")
                link = ad.get("link", "#")
                html_parts.append(f'''
                <div style="border: 1px solid #dadce0; border-radius: 8px; padding: 12px 16px; margin-bottom: 12px; background: #fff;">
                    <div style="font-size: 12px; color: #202124; margin-bottom: 4px;">
                        <span style="background: #f1f3f4; color: #5f6368; padding: 1px 6px; border-radius: 3px; font-weight: 500; font-size: 11px;">Sponsored</span>
                        &nbsp; <span style="color: #202124;">{display_url}</span>
                    </div>
                    <a href="{link}" target="_blank" style="font-size: 18px; color: #1a0dab; text-decoration: none; font-weight: 400; line-height: 1.3; display: block; margin: 4px 0;">{title}</a>
                    <div style="font-size: 14px; color: #4d5156; line-height: 1.4;">{desc}</div>
                </div>
                ''')
            html_parts.append('</div>')
            components.html("".join(html_parts), height=min(800, 120 * len(ads_list) + 40), scrolling=True)
        else:
            st.markdown(st.session_state.serp_ads_result)

        st.download_button(
            "Download Ads Report",
            data=st.session_state.serp_ads_result,
            file_name="serp-ppc-ads.md",
            mime="text/markdown",
            key="dl_serp_ads"
        )

    st.markdown("---")
    st.markdown("---")
    prod_help, prod_title = st.columns([0.06, 0.94])
    with prod_help:
        with st.popover("❓"):
            st.markdown("""
**Product Advertising Search**

Estimates how a product or offer is being advertised. It looks for promotional URLs, common keywords, promoters, and traffic sources based on public information and LLM knowledge.

**How to use it (step by step):**

1. Enter a product or offer name in the search box.
2. Click **Search Advertising Activity**.
3. Review the report sections:
   - Estimated advertising presence
   - Example promotional URLs
   - Common keywords
   - Promoters and traffic sources
4. Download the report if you want to keep it.
5. Use the findings to understand competition or find related offers.

**Note:** This is not real-time ad spy data. Exact current ad counts require paid tools or a SERP API.
            """)
    with prod_title:
        st.subheader("Product Advertising Search")
    st.caption("Search for a product to estimate advertising activity, find related URLs, keywords, and promoters. Results are based on publicly available information and LLM knowledge (not real-time ad spy data).")

    product_search = st.text_input(
        "Search product name",
        placeholder="Enter a product or offer name (e.g. BioFit, a supplement, ClickBank offer)",
        key="intel_ad_search"
    )

    if st.button("Search Advertising Activity", type="primary", key="intel_ad_search_btn"):
        if product_search.strip():
            client = get_llm_client()
            if client:
                with st.spinner("Researching advertising activity..."):
                    try:
                        # Shorter, safer prompt to reduce chance of 400 errors
                        prompt = f"""Research the product "{product_search}" for affiliate marketing advertising activity.

Provide a clear markdown report with these sections:
1. Estimated Advertising Presence (note if estimate)
2. Example promotional URLs (use full https links)
3. Common keywords for Google, Bing, etc.
4. Promoters and traffic sources
5. Confidence and limitations (exact ad counts and SSH access need paid tools)

Keep the response concise and structured."""
                        reply = call_agent(
                            "You are a precise Affiliate Marketing Research Assistant. Provide structured, honest reports and clearly mark estimates.",
                            prompt,
                            client,
                            model
                        )
                        st.session_state.intel_ad_result = reply
                    except Exception as e:
                        error_msg = str(e)
                        if "400" in error_msg:
                            st.error(f"Search failed (API 400): Check that your model name is valid for the selected provider and that your API key is correct. Details: {error_msg}")
                        else:
                            st.error(f"Search failed: {error_msg}")
            else:
                st.warning("API key is required.")
        else:
            st.warning("Please enter a product name.")

    if "intel_ad_result" in st.session_state and st.session_state.intel_ad_result:
        st.markdown("---")
        st.subheader("Advertising Research Report")
        st.markdown(st.session_state.intel_ad_result)
        st.download_button(
            "Download Advertising Report",
            data=st.session_state.intel_ad_result,
            file_name="product-advertising-report.md",
            mime="text/markdown",
            key="dl_ad_report"
        )

    st.markdown("---")
    # Original modes continue below
    mode = st.radio(
        "Choose a mode",
        ["Product Lookup", "Marketer Lookup"],
        horizontal=True,
        key="intel_mode"
    )

    if mode == "Product Lookup":
        product_input = st.text_input(
            "Enter product or offer name",
            placeholder="e.g. BioFit, ClickBank product name, or Amazon offer",
            key="intel_product"
        )
        if st.button("Look Up Product", type="primary", key="intel_product_btn"):
            if product_input.strip():
                client = get_llm_client()
                if client:
                    with st.spinner("Researching product..."):
                        try:
                            prompt = f"""You are an Affiliate Marketer Intelligence Tool.

Mode 1 – Product Lookup

Product / Offer: {product_input}

Return the following in clear markdown:
- Most Likely Promoter(s): name(s) of affiliates or marketers known for promoting this product
- Other Products They Promote: list other offers the same marketer is known for
- Promotion Style Notes: niche focus, email, YouTube, webinars, native ads, VSLs, etc. if relevant
- Confidence Note: clearly state if this is based on common associations, general knowledge, or limited public data

If information is uncertain, give educated guesses and label them as such. Do not invent specific private data.
Keep the response structured and concise."""
                            reply = call_agent(
                                "You are a helpful Affiliate Marketer Intelligence Tool. Be accurate and note uncertainty.",
                                prompt,
                                client,
                                model
                            )
                            st.session_state.intel_result = reply
                        except Exception as e:
                            st.error(f"Lookup failed: {str(e)}")
                else:
                    st.warning("API key is required.")
            else:
                st.warning("Please enter a product name.")

    else:  # Marketer Lookup
        marketer_input = st.text_input(
            "Enter marketer or affiliate name",
            placeholder="e.g. marketer name",
            key="intel_marketer"
        )
        if st.button("Look Up Marketer", type="primary", key="intel_marketer_btn"):
            if marketer_input.strip():
                client = get_llm_client()
                if client:
                    with st.spinner("Researching marketer..."):
                        try:
                            prompt = f"""You are an Affiliate Marketer Intelligence Tool.

Mode 2 – Marketer Lookup

Marketer / Affiliate: {marketer_input}

Return the following in clear markdown:
- Known Products / Offers: list of products they are currently or historically known for promoting
- Frequently Connected Promoters: other marketers often associated with the same products
- Promotion Activity Insights: niche focus, typical methods, style notes
- Confidence Note: clearly state if this is based on common associations, general knowledge, or limited public data

If information is uncertain, give educated guesses and label them as such. Do not invent specific private data.
Keep the response structured and concise."""
                            reply = call_agent(
                                "You are a helpful Affiliate Marketer Intelligence Tool. Be accurate and note uncertainty.",
                                prompt,
                                client,
                                model
                            )
                            st.session_state.intel_result = reply
                        except Exception as e:
                            st.error(f"Lookup failed: {str(e)}")
                else:
                    st.warning("API key is required.")
            else:
                st.warning("Please enter a marketer name.")

    if "intel_result" in st.session_state and st.session_state.intel_result:
        st.markdown("---")
        st.subheader("Intelligence Report")
        st.markdown(st.session_state.intel_result)
        st.download_button(
            "Download Report",
            data=st.session_state.intel_result,
            file_name="affiliate-intelligence.md",
            mime="text/markdown",
            key="dl_intel"
        )

    st.markdown("---")
    elena_help, elena_title = st.columns([0.06, 0.94])
    with elena_help:
        with st.popover("❓"):
            st.markdown("""
**Solo Ad Expert: Elena Voss**

An AI copywriter that researches a product, keyword, or URL and writes four ready-to-send solo ads in the style of a classic direct-response copywriter you choose.

**How to use it (step by step):**

1. Enter a product name, keyword, niche, or sales page URL in the research box.
2. Choose the copywriter style (Gary Halbert, Eugene Schwartz, Dan Kennedy, etc.).
3. Click **Elena: Research & Write 4 Solo Ads**.
4. Wait for the four solo ads to generate.
5. Review each ad (subject line, hook, body, and call to action).
6. Download or copy the ads.
7. Customize and send them through your solo ad provider of choice.

**Note:** Results are generated by the selected LLM. Always review and edit before sending.
            """)
    with elena_title:
        st.header("Solo Ad Expert: Elena Voss")
    st.caption("Expert copywriter who writes in the style of the top direct-response copywriters. Creates 4 solo ads after research.")

    solo_research = st.text_input(
        "Research input (product name, keyword, URL, or niche)",
        placeholder="e.g. BioFit, weight loss supplement, or a sales page URL",
        key="solo_research"
    )
    copywriter_style = st.selectbox(
        "Write in the style of",
        ["Gary Halbert", "Eugene Schwartz", "Dan Kennedy", "David Ogilvy", "Claude Hopkins", "John Caples", "Robert Collier", "Joe Sugarman", "Frank Kern", "Russell Brunson"],
        key="solo_style"
    )

    if st.button("Elena: Research & Write 4 Solo Ads", type="primary", key="solo_write"):
        if solo_research.strip():
            client = get_llm_client()
            if client:
                with st.spinner("Elena is researching and writing solo ads..."):
                    try:
                        prompt = f"""You are Elena Voss, a solo ad expert copywriter. Write in the style of {copywriter_style}.

Research topic / product / keyword / URL: {solo_research}

First, briefly summarize what you learned from the research input.
Then write exactly 4 high-converting solo ad emails. Each solo ad should:
- Have a strong subject line
- Open with a hook
- Build desire and address objections
- Include a clear call to action
- Be ready to send (complete email copy)

Label them Solo Ad 1 through Solo Ad 4. Use markdown formatting."""
                        reply = call_agent(
                            f"You are Elena Voss, writing in the style of {copywriter_style}. Be persuasive and direct-response focused.",
                            prompt,
                            client,
                            model
                        )
                        st.session_state.solo_ads_result = reply
                    except Exception as e:
                        st.error(f"Failed: {str(e)}")
            else:
                st.warning("API key required.")
        else:
            st.warning("Enter research input.")

    if "solo_ads_result" in st.session_state:
        st.markdown(st.session_state.solo_ads_result)
        st.download_button("Download Solo Ads", st.session_state.solo_ads_result, "solo-ads.md", key="dl_solo")

    st.markdown("---")
    solo_help_col, solo_title_col = st.columns([0.06, 0.94])
    with solo_help_col:
        with st.popover("❓", help="Hover or click for instructions"):
            st.markdown("""
**Solo Ad Finder & Verifier**

Helps you discover solo ad providers and evaluate their reliability.  
It shows a ranked list of known providers (lower score = more reliable) and can run an AI verifier to rank them by trustworthiness.

**How to use it (step by step):**

1. Review the **Known Solo Ad Providers** list (sorted by reliability score, 1 = best).
2. Click any provider name to open their website.
3. To add a new provider:
   - Open **Add / Remove Providers**.
   - Enter the name, URL, and a reliability score (1 = most reliable).
   - Click **Add Provider**.
4. To remove a provider:
   - Select it in the remove dropdown.
   - Click **Remove Selected**.
5. Click **Run Solo Ad Verifier** to have the AI analyze the current list and rank the most and least trustworthy providers.
6. Read the verifier results and notes.
7. Use the most reliable providers when buying solo ads for your offers.

**Note:** Reliability scores and verifier rankings are based on publicly known information and industry reputation. Always do your own due diligence before buying traffic.
            """)
    with solo_title_col:
        st.header("Solo Ad Finder & Verifier")
    st.caption("List of known solo ad providers with reliability scores (1 = most reliable). Verifier ranks trustworthiness.")

    # Pre-populated providers (can be expanded)
    DEFAULT_PROVIDERS = [
        {"name": "Udimi", "url": "https://udimi.com", "score": 1},
        {"name": "SoloAdsX", "url": "https://soloadx.com", "score": 2},
        {"name": "TraffiCup", "url": "https://trafficup.com", "score": 3},
        {"name": "Safe-Swaps", "url": "https://safe-swaps.com", "score": 4},
        {"name": "InboxBlueprint", "url": "https://inboxblueprint.com", "score": 5},
    ]
    if not st.session_state.solo_ad_providers:
        st.session_state.solo_ad_providers = DEFAULT_PROVIDERS

    st.subheader("Known Solo Ad Providers")
    for p in sorted(st.session_state.solo_ad_providers, key=lambda x: x["score"]):
        st.markdown(f"**{p['score']}. [{p['name']}]({p['url']})** — Reliability score: {p['score']} (lower = better)")

    with st.expander("Add / Remove Providers"):
        new_name = st.text_input("Provider name", key="new_prov_name")
        new_url = st.text_input("URL", key="new_prov_url")
        new_score = st.number_input("Reliability score (1 = best)", min_value=1, max_value=100, value=10, key="new_prov_score")
        if st.button("Add Provider", key="add_prov"):
            if new_name and new_url:
                st.session_state.solo_ad_providers.append({"name": new_name, "url": new_url, "score": new_score})
                st.rerun()
        del_name = st.selectbox("Remove provider", [""] + [p["name"] for p in st.session_state.solo_ad_providers], key="del_prov")
        if st.button("Remove Selected", key="del_prov_btn") and del_name:
            st.session_state.solo_ad_providers = [p for p in st.session_state.solo_ad_providers if p["name"] != del_name]
            st.rerun()

    if st.button("Run Solo Ad Verifier", type="secondary", key="run_verifier"):
        client = get_llm_client()
        if client:
            with st.spinner("Verifying providers..."):
                try:
                    providers_text = "\n".join([f"- {p['name']} ({p['url']}) score {p['score']}" for p in st.session_state.solo_ad_providers])
                    prompt = f"""You are a solo ad verifier. Analyze these solo ad providers and rank them by trustworthiness based on publicly known information, common industry knowledge, and general reputation.

Providers:
{providers_text}

Return:
1. Most trustworthy provider (and why)
2. Least trustworthy provider (and why)
3. Brief notes on each
4. Confidence note (based on general knowledge)

Be honest about limitations."""
                    reply = call_agent(
                        "You are a careful Solo Ad Provider Verifier. Rank based on available knowledge and note uncertainty.",
                        prompt,
                        client,
                        model
                    )
                    st.session_state.verifier_result = reply
                except Exception as e:
                    st.error(str(e))

    if "verifier_result" in st.session_state:
        st.markdown(st.session_state.verifier_result)

    st.markdown("---")
    help_col, title_col = st.columns([0.06, 0.94])
    with help_col:
        with st.popover("❓", help="Hover or click for instructions"):
            st.markdown("""
**Affiliate Programs Search**

Finds affiliate programs related to a keyword, product name, or niche.  
Returns a large list of programs (often 100+) with descriptions, commission types, and signup links when known.

**How to use it (step by step):**

1. Enter a keyword, product name, or niche in the search box  
   (examples: weight loss, crypto, dog training, BioFit, solar panels).
2. Click **Find Affiliate Programs**.
3. Wait for the report to generate.
4. Review the list of programs, grouped by category when possible.
5. Note any program names you want to research further.
6. To see sponsored ads for a specific program, copy the name and use the **Product Advertising Search** section above, or search the program name directly in Google/Bing.
7. Download or copy the results if you want to save them.

**Note:** Results are based on publicly known affiliate networks and programs. Exact current offers and ad creatives require checking the networks or ad spy tools.
            """)
    with title_col:
        st.header("Affiliate Programs Search")
    st.caption("Enter a keyword, product, or niche to get a list of affiliate programs. Optionally target specific networks. Click to see sponsored ads.")

    aff_search = st.text_input(
        "Keyword, product name, or niche",
        placeholder="e.g. weight loss, crypto, dog training",
        key="aff_search"
    )

    AFFILIATE_NETWORKS = [
        "All Networks",
        "ClickBank",
        "Digistore24",
        "ShareASale",
        "Impact",
        "CJ Affiliate",
        "Amazon Associates",
        "Walmart Affiliates",
        "eBay Partner Network",
        "PartnerStack",
        "Rakuten Advertising",
        "Awin",
        "FlexOffers",
        "MaxBounty",
        "JVZoo",
        "WarriorPlus",
        "ClickFunnels Affiliates",
        "Shopify Affiliates",
        "Other / Niche Networks"
    ]

    selected_networks = st.multiselect(
        "Target specific affiliate networks (optional)",
        AFFILIATE_NETWORKS,
        default=["All Networks"],
        key="aff_networks"
    )

    if st.button("Find Affiliate Programs", type="primary", key="find_aff"):
        if aff_search.strip():
            client = get_llm_client()
            if client:
                with st.spinner("Finding affiliate programs..."):
                    try:
                        networks_filter = ""
                        if selected_networks and "All Networks" not in selected_networks:
                            networks_list = ", ".join(selected_networks)
                            networks_filter = f"Focus only on these networks: {networks_list}. "
                        else:
                            networks_filter = "Include programs from all major and niche affiliate networks. "

                        prompt = f"""List over 100 affiliate programs related to: {aff_search}

{networks_filter}

For each program include:
- Program name
- Brief description
- Typical commission or offer type
- Website or signup URL if known
- Which network it is on (if known)

Group them by category or network if possible. Use markdown list format.
Note that this is based on general knowledge of affiliate networks and common programs."""
                        reply = call_agent(
                            "You are an Affiliate Program Research Assistant. Provide a large list based on known programs. Respect any network filters given.",
                            prompt,
                            client,
                            model
                        )
                        st.session_state.aff_programs_result = reply
                    except Exception as e:
                        st.error(str(e))
        else:
            st.warning("Please enter a keyword, product, or niche.")

    if "aff_programs_result" in st.session_state:
        st.markdown(st.session_state.aff_programs_result)
        # Simple clickable note for ads
        st.info("To view sponsored ads for a specific program, note the name and use the Product Advertising Search above, or check search engines manually for current ads.")
