import streamlit as st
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

def init_session_state():
    if "results" not in st.session_state:
        st.session_state.results = []
    if "fixes" not in st.session_state:
        st.session_state.fixes = {}

init_session_state()

st.set_page_config(page_title="SEO Compliance Auditor", layout="wide")
st.title("Technical SEO Compliance Crawler & Fixer")

# Sidebar settings
st.sidebar.header("Settings")
start_url = st.sidebar.text_input("Target start URL", "https://example.com")
max_pages = st.sidebar.slider("Max pages to crawl", 1, 50, 10)
delay = st.sidebar.slider("Delay between requests (seconds)", 0.5, 5.0, 1.0, 0.1)
use_js = st.sidebar.toggle("JavaScript rendering (Playwright)", value=False)
respect_robots = st.sidebar.toggle("Respect robots.txt", value=True)
provider = st.sidebar.selectbox("LLM provider", ["xAI Grok API", "OpenAI API"])
default_key = os.getenv("XAI_API_KEY", "") if provider == "xAI Grok API" else os.getenv("OPENAI_API_KEY", "")
api_key = st.sidebar.text_input("API Key", value=default_key, type="password")
default_model = "grok-3-mini" if provider == "xAI Grok API" else "gpt-4.1-mini"
model = st.sidebar.text_input("Model name", value=default_model)

def get_llm_client():
    if not api_key:
        st.error("API key is required")
        return None
    if provider == "xAI Grok API":
        return OpenAI(api_key=api_key, base_url="https://api.x.ai/v1")
    else:
        return OpenAI(api_key=api_key)

def audit_seo(html: str, page_url: str):
    soup = BeautifulSoup(html, "html.parser")
    issues = []
    score = 100

    # Title 30-60 characters
    title_tag = soup.find("title")
    title_text = title_tag.get_text(strip=True) if title_tag else ""
    if not title_text or not (30 <= len(title_text) <= 60):
        issues.append("Title tag missing or length not between 30 and 60 characters")
        score -= 14

    # Meta description 70-160 characters
    meta_desc = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "description"})
    desc_content = meta_desc.get("content", "").strip() if meta_desc else ""
    if not desc_content or not (70 <= len(desc_content) <= 160):
        issues.append("Meta description missing or length not between 70 and 160 characters")
        score -= 14

    # Exactly one H1
    h1_tags = soup.find_all("h1")
    if len(h1_tags) != 1:
        issues.append(f"Page must have exactly one H1 tag (found {len(h1_tags)})")
        score -= 14

    # Every img has non-empty alt
    img_penalty = 0
    for img in soup.find_all("img"):
        alt = img.get("alt")
        if alt is None or not str(alt).strip():
            issues.append("Image missing non-empty alt attribute")
            img_penalty += 3
    score -= min(15, img_penalty)

    # Canonical link
    canonical = soup.find("link", rel=lambda x: x and "canonical" in str(x).lower())
    if not canonical or not canonical.get("href"):
        issues.append("Canonical link tag missing")
        score -= 14

    # Viewport meta
    viewport = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "viewport"})
    if not viewport:
        issues.append("Viewport meta tag missing")
        score -= 10

    # HTML lang attribute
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
                else:
                    resp = requests.get(
                        clean,
                        headers={"User-Agent": "SEOComplianceBot/1.0"},
                        timeout=15
                    )
                    status = resp.status_code
                    html = resp.text
                    if status >= 400:
                        st.warning(f"HTTP {status} for {clean}")

                score, issues = audit_seo(html, clean)
                results.append({
                    "url": clean,
                    "status": status,
                    "score": score,
                    "issues": issues,
                    "html": html
                })

                # Extract same-host links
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

def generate_compliant_html(page_data: dict, client: OpenAI, model_name: str) -> str:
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

# Run crawl button
if st.sidebar.button("Run Crawl & Audit", type="primary"):
    if not start_url.startswith(("http://", "https://")):
        st.error("Please enter a valid URL starting with http:// or https://")
    else:
        with st.spinner("Crawling and auditing..."):
            try:
                st.session_state.results = crawl_site(start_url, max_pages, delay, use_js, respect_robots)
                st.session_state.fixes = {}
                st.success(f"Crawled {len(st.session_state.results)} pages")
            except Exception as e:
                st.error(f"Crawl failed: {str(e)}")

# Main dashboard
if st.session_state.results:
    results = st.session_state.results
    pages_crawled = len(results)
    total_issues = sum(len(r["issues"]) for r in results)
    clean_pages = sum(1 for r in results if len(r["issues"]) == 0)
    avg_score = sum(r["score"] for r in results) / pages_crawled if pages_crawled else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Pages Crawled", pages_crawled)
    col2.metric("Total Issues Found", total_issues)
    col3.metric("Clean Pages", clean_pages)
    col4.metric("Average Compliance Score", f"{avg_score:.1f}")

    # Interactive table
    table_data = [
        {
            "URL": r["url"],
            "Status": r["status"],
            "Score": r["score"],
            "Issue Count": len(r["issues"]),
            "Issues": "; ".join(r["issues"]) if r["issues"] else "None"
        }
        for r in results
    ]
    st.dataframe(table_data, use_container_width=True, hide_index=True)

    # Page selector
    urls = [r["url"] for r in results]
    selected_url = st.selectbox("Select page to inspect / fix", urls)
    selected = next(r for r in results if r["url"] == selected_url)

    st.subheader(f"Details for {selected_url}")
    st.write(f"**HTTP Status:** {selected['status']} | **Compliance Score:** {selected['score']} | **Issue Count:** {len(selected['issues'])}")
    if selected["issues"]:
        st.write("**Exact issues:**")
        for iss in selected["issues"]:
            st.write(f"- {iss}")
    else:
        st.success("This page is fully compliant!")

    # Fix & review workflow
    st.subheader("Fix & Review")
    if st.button("Generate SEO-Compliant HTML", key="gen_selected"):
        client = get_llm_client()
        if client:
            with st.spinner("Generating SEO-compliant HTML..."):
                try:
                    new_html = generate_compliant_html(selected, client, model)
                    st.session_state.fixes[selected_url] = new_html
                    st.success("Generated new HTML")
                except Exception as e:
                    st.error(f"LLM API error: {str(e)}")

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

        # Unified diff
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

        # Save and download
        save_col, dl_col = st.columns(2)
        if save_col.button("Save to Staging", key="save_selected"):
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

    # Fix all pages with issues
    if st.button("Fix All Pages with Issues"):
        client = get_llm_client()
        if client:
            pages_to_fix = [r for r in results if r["issues"]]
            if not pages_to_fix:
                st.info("No pages with issues to fix.")
            else:
                progress = st.progress(0)
                status_text = st.empty()
                fixed_count = 0
                for idx, page in enumerate(pages_to_fix):
                    url = page["url"]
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
                        st.error(f"Failed to fix {url}: {str(e)}")
                    progress.progress((idx + 1) / len(pages_to_fix))
                status_text.empty()
                progress.empty()
                st.success(f"Fixed and saved {fixed_count} pages to ./staging/")
else:
    st.info("Configure settings in the sidebar and click **Run Crawl & Audit** to begin.")
