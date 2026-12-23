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
    if "results" not in st.session_state:
        st.session_state.results = []
    if "fixes" not in st.session_state:
        st.session_state.fixes = {}
    if "agent_outputs" not in st.session_state:
        st.session_state.agent_outputs = {}
    if "ppc_outputs" not in st.session_state:
        st.session_state.ppc_outputs = {}

init_session_state()

st.set_page_config(page_title="SEO Compliance Auditor + Redesign Agents", layout="wide")
st.title("Technical SEO Compliance Crawler, Fixer & Multi-Agent Redesign Studio")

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

def run_redesign_agents(page_data: dict, client: OpenAI, model_name: str):
    url = page_data["url"]
    issues = "\n".join(f"- {i}" for i in page_data["issues"])
    html_snippet = page_data["html"][:12000]

    designer_system = """You are a senior UX/UI designer specializing in modern, high-converting websites.
Propose exactly 3 distinct redesign concepts. For each concept include:
- Concept name and overall vibe
- Recommended wireframe (choose or describe from common patterns such as hero+cards, split-screen, bento, timeline, magazine, etc.)
- Recommended layout system (grid, flex, full-bleed, masonry, etc.)
- Color palette (primary, secondary, accent, background, text with hex codes)
- Font pairing (heading + body with Google Fonts or system recommendations)
- Specific improvements over the original
Also list your top 5 recommended wireframes and top 5 recommended layouts from a broad catalog for this particular page.
Keep each concept concise but detailed enough to guide implementation. Use clear markdown headings."""

    designer_user = f"""Analyze this page and propose redesigns.
URL: {url}
SEO issues: {issues}
Current HTML (truncated): {html_snippet}

Focus on better usability, visual hierarchy, conversion, and modern aesthetics while preserving core meaning."""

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

    outputs = {}
    with st.spinner("Designer Agent generating concepts..."):
        outputs["designer"] = call_agent(designer_system, designer_user, client, model_name)
    with st.spinner("Copywriter Agent rewriting content..."):
        outputs["copywriter"] = call_agent(copy_system, copy_user, client, model_name)
    with st.spinner("Strategist Agent proposing improvements..."):
        outputs["strategist"] = call_agent(strategist_system, strategist_user, client, model_name)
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
if st.sidebar.button("Run Crawl & Audit", type="primary"):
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

    urls = [r["url"] for r in results]
    selected_url = st.selectbox("Select page to inspect / fix / redesign", urls)
    selected = next(r for r in results if r["url"] == selected_url)

    st.subheader(f"Details for {selected_url}")
    st.write(f"**HTTP Status:** {selected['status']} | **Compliance Score:** {selected['score']} | **Issue Count:** {len(selected['issues'])}")
    if selected["issues"]:
        st.markdown("**Issues found (highlighted):**")
        for iss in selected["issues"]:
            st.error(iss)
    else:
        st.success("No issues found on this page.")
    else:
        st.success("This page is fully compliant!")

    # Existing Fix & Review
    st.subheader("Quick SEO Compliance Fix")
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
        save_col, dl_col = st.columns(2)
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

    # ===== Multi-Agent Redesign Studio =====
    st.header("Multi-Agent Redesign Studio")
    st.caption("Collaborative AI agents redesign your HTML into modern, responsive webpages.")

    source_tab1, source_tab2, source_tab3, source_tab4 = st.tabs(["Redesign", "From URL", "From Screenshot", "From Wireframe"])

    with source_tab1:
        col_w, col_l, col_btn = st.columns([2, 2, 1])
        with col_w:
            wireframe_choice = st.selectbox(
                "Base Wireframe / Reference",
                WIREFRAMES,
                key=f"wireframe_{selected_url}"
            )
        with col_l:
            layout_choice = st.selectbox(
                "Target Layout",
                LAYOUTS,
                key=f"layout_{selected_url}"
            )
        with col_btn:
            st.write("")  # spacer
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
        tab1, tab2, tab3 = st.tabs(["Designer Concepts", "Copywriter", "Improvement Ideas"])

        with tab1:
            designer_text = st.text_area(
                "Designer Concepts (editable)",
                value=outputs.get("designer", "No designer output"),
                height=200,
                key=f"designer_edit_{selected_url}"
            )
            concept_choice = st.radio(
                "Select a concept",
                ["Concept 1", "Concept 2", "Concept 3", "Ignore concepts / use only wireframe + layout"],
                key=f"concept_{selected_url}",
                horizontal=True
            )
            st.text_area("Optional notes on the design concept", key=f"design_notes_{selected_url}", height=80)

        with tab2:
            copywriter_text = st.text_area(
                "Copywriter Output (editable)",
                value=outputs.get("copywriter", "No copywriter output"),
                height=200,
                key=f"copywriter_edit_{selected_url}"
            )
            st.text_area("Optional notes on copy", key=f"copy_notes_{selected_url}", height=80)

            st.subheader("Rewrite Assistant")
            studio_text_to_rewrite = st.text_area(
                "Text to rewrite",
                height=80,
                key=f"studio_text_to_rewrite_{selected_url}",
                placeholder="Paste text to get 10 natural suggestions..."
            )
            if st.button("Get 10 Rewrite Suggestions", key="studio_get_suggestions"):
                if studio_text_to_rewrite.strip():
                    client = get_llm_client()
                    if client:
                        with st.spinner("Generating suggestions..."):
                            try:
                                suggestions = get_rewrite_suggestions(studio_text_to_rewrite, selected["html"], client, model)
                                st.session_state[f"studio_suggestions_{selected_url}"] = suggestions
                            except Exception as e:
                                st.error(f"Failed: {str(e)}")
                else:
                    st.warning("Paste some text first.")

            if f"studio_suggestions_{selected_url}" in st.session_state:
                for idx, sug in enumerate(st.session_state[f"studio_suggestions_{selected_url}"], 1):
                    st.write(f"{idx}. {sug}")

        with tab3:
            strategist_text = st.text_area(
                "Improvement Ideas (editable)",
                value=outputs.get("strategist", "No strategist output"),
                height=200,
                key=f"strategist_edit_{selected_url}"
            )
            st.text_area("Optional notes on strategy", key=f"strategy_notes_{selected_url}", height=80)

        with tab3:
            strategist_text = st.text_area(
                "Improvement Ideas (editable)",
                value=outputs.get("strategist", "No strategist output"),
                height=250,
                key=f"strategist_edit_{selected_url}"
            )
            st.text_area("Optional notes on strategy", key=f"strategy_notes_{selected_url}", height=100)

        if st.button("Generate Full Redesign from Selected Concept", key="gen_redesign"):
            client = get_llm_client()
            if client:
                with st.spinner("Synthesizing full redesigned HTML..."):
                    try:
                        design_notes = st.session_state.get(f"design_notes_{selected_url}", "")
                        copy_notes = st.session_state.get(f"copy_notes_{selected_url}", "")
                        strategy_notes = st.session_state.get(f"strategy_notes_{selected_url}", "")
                        wireframe_choice = st.session_state.get(f"wireframe_{selected_url}", WIREFRAMES[0])
                        layout_choice = st.session_state.get(f"layout_{selected_url}", LAYOUTS[0])
                        selected_concept_text = outputs.get("designer", "") + "\n\nUser notes: " + design_notes
                        final_html = generate_full_redesign(
                            selected,
                            selected_concept_text,
                            wireframe_choice,
                            layout_choice,
                            outputs.get("copywriter", "") + "\n\nUser notes: " + copy_notes,
                            outputs.get("strategist", "") + "\n\nUser notes: " + strategy_notes,
                            client,
                            model
                        )
                        st.session_state.redesign_html[selected_url] = final_html
                        st.success("Full redesign generated!")
                    except Exception as e:
                        st.error(f"Redesign generation failed: {str(e)}")

        if selected_url in st.session_state.redesign_html:
            redesign = st.session_state.redesign_html[selected_url]
            st.subheader("Generated Redesign")
            new_score, new_issues = audit_seo(redesign, selected_url)
            st.metric("Redesign Compliance Score", new_score)
            if new_issues:
                st.write("Remaining issues (if any):")
                for i in new_issues:
                    st.write(f"- {i}")

            # Editable HTML
            edited_html = st.text_area(
                "Editable HTML (edit directly, then click Update Preview)",
                value=redesign,
                height=400,
                key=f"edit_html_{selected_url}"
            )
            if st.button("Update Preview & Score from Edited HTML", key="update_preview"):
                st.session_state.redesign_html[selected_url] = edited_html
                st.rerun()

            # Rewrite assistant
            st.subheader("Rewrite Assistant")
            st.caption("Paste any text (a word, sentence, paragraph, or the whole page content) and get 10 natural 12th-grade-level replacements from the Copywriter agent.")
            text_to_rewrite = st.text_area(
                "Text to rewrite",
                height=100,
                key=f"text_to_rewrite_{selected_url}",
                placeholder="Paste the text you want rewritten here..."
            )
            if st.button("Get 10 Rewrite Suggestions", key="get_suggestions"):
                if text_to_rewrite.strip():
                    client = get_llm_client()
                    if client:
                        with st.spinner("Copywriter agent generating 10 suggestions..."):
                            try:
                                suggestions = get_rewrite_suggestions(text_to_rewrite, edited_html, client, model)
                                st.session_state[f"suggestions_{selected_url}"] = suggestions
                            except Exception as e:
                                st.error(f"Suggestion generation failed: {str(e)}")
                else:
                    st.warning("Please paste some text to rewrite.")

            if f"suggestions_{selected_url}" in st.session_state:
                suggestions = st.session_state[f"suggestions_{selected_url}"]
                st.write("**10 Suggestions:**")
                for idx, sug in enumerate(suggestions, 1):
                    col1, col2 = st.columns([5, 1])
                    col1.write(f"{idx}. {sug}")
                    if col2.button("Use", key=f"use_sug_{selected_url}_{idx}"):
                        # Replace first occurrence in the HTML
                        current = st.session_state.get(f"edit_html_{selected_url}", redesign)
                        if text_to_rewrite in current:
                            updated = current.replace(text_to_rewrite, sug, 1)
                            st.session_state.redesign_html[selected_url] = updated
                            st.session_state[f"edit_html_{selected_url}"] = updated
                            st.success("Replaced in HTML. Click Update Preview to refresh.")
                        else:
                            st.info("Original text not found exactly in HTML. Copy the suggestion manually.")

            st.subheader("Live Preview")
            preview_html = st.session_state.get(f"edit_html_{selected_url}", redesign)
            components.html(preview_html, height=800, scrolling=True)

            col_a, col_b = st.columns(2)
            if col_a.button("Save Redesign to Staging", key="save_redesign"):
                staging_dir = Path("./staging")
                staging_dir.mkdir(parents=True, exist_ok=True)
                fname = "redesign_" + safe_filename(selected_url)
                fpath = staging_dir / fname
                fpath.write_text(redesign, encoding="utf-8")
                st.success(f"Saved to {fpath}")
            col_b.download_button(
                "Download Redesigned HTML",
                data=redesign,
                file_name="redesign_" + safe_filename(selected_url),
                mime="text/html",
                key="dl_redesign"
            )
            # Simple preview note
            st.info("Live preview is shown above. You can also download the HTML and open it in a browser. Iterate by adjusting notes and regenerating.")

        # Preview area for redesign studio (shows after generation)
        if selected_url in st.session_state.redesign_html:
            st.subheader("Redesign Preview (from Multi-Agent Studio)")
            components.html(st.session_state.redesign_html[selected_url], height=800, scrolling=True)

    # ===== PPC / Paid Search Studio =====
    st.header("PPC / Paid Search Studio")
    st.warning(
        "PPC places paid ads at the top of search results for immediate visibility. "
        "It does **not** make your site rank on the organic first 3 pages of Google, Bing, or any other search engine. "
        "Organic rankings require content, links, technical SEO, and time. Use PPC for fast traffic while you improve organic SEO."
    )

    if st.button("Generate PPC Campaign for Selected Page", type="primary", key="gen_ppc"):
        client = get_llm_client()
        if client:
            with st.spinner("Building keyword lists, ad groups, and Responsive Search Ads..."):
                try:
                    ppc_plan = generate_ppc_campaign(selected, client, model)
                    st.session_state.ppc_outputs[selected_url] = ppc_plan
                    st.success("PPC campaign plan generated.")
                except Exception as e:
                    st.error(f"PPC generation failed: {str(e)}")

    if selected_url in st.session_state.ppc_outputs:
        st.subheader(f"PPC Campaign Plan for {selected_url}")
        st.markdown(st.session_state.ppc_outputs[selected_url])
        st.download_button(
            "Download PPC Plan (Markdown)",
            data=st.session_state.ppc_outputs[selected_url],
            file_name=f"ppc_plan_{safe_filename(selected_url).replace('.html', '.md')}",
            mime="text/markdown",
            key="dl_ppc"
        )

else:
    st.info("Configure settings in the sidebar and click **Run Crawl & Audit** to begin.")
