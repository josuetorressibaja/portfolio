"""
Tests for Portfolio DOM & HTML Integrity
Validates DOCTYPE, meta tags, OpenGraph, JSON-LD Schema, Section IDs,
Element ID uniqueness, JavaScript element binding targets, and accessibility.
"""

import json
import os
import re
import unittest
from html.parser import HTMLParser

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_DIR = os.path.join(ROOT_DIR, "public")
DIST_DIR = os.path.join(ROOT_DIR, "dist")
INDEX_PATH = os.path.join(DIST_DIR, "index.html")
ES_INDEX_PATH = os.path.join(DIST_DIR, "es", "index.html")
TRANSLATIONS_PATH = os.path.join(ROOT_DIR, "src", "i18n", "translations.js")


class TagCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.ids = []
        self.images = []
        self.links = []
        self.buttons = []

    def handle_starttag(self, tag, attrs):
        attr_dict = dict(attrs)
        self.tags.append((tag, attr_dict))
        if "id" in attr_dict:
            self.ids.append(attr_dict["id"])
        if tag == "img":
            self.images.append(attr_dict)
        if tag == "a":
            self.links.append(attr_dict)
        if tag == "button":
            self.buttons.append(attr_dict)


class TestDOMIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(INDEX_PATH, "r", encoding="utf-8") as f:
            cls.html = f.read()

        cls.collector = TagCollector()
        cls.collector.feed(cls.html)

    def test_doctype_and_html_tag(self):
        """Verify proper HTML5 DOCTYPE and html tag declaration."""
        self.assertTrue(self.html.lstrip().startswith("<!DOCTYPE html>"), "Missing <!DOCTYPE html>")
        self.assertRegex(self.html, r'<html\s+lang=["\'](en|es)["\']', "Missing html tag with lang attribute")

    def test_charset_meta_tag(self):
        """Verify UTF-8 charset meta tag is declared."""
        self.assertRegex(self.html, r'(?i)<meta\s+charset=["\']utf-8["\']', "Missing UTF-8 charset meta tag")

    def test_viewport_meta_tag(self):
        """Verify mobile-responsive viewport meta tag."""
        self.assertRegex(self.html, r'<meta\s+name=["\']viewport["\']', "Missing viewport meta tag")
        self.assertIn("width=device-width", self.html, "Viewport missing width=device-width")

    def test_title_tag(self):
        """Verify page title exists and is non-empty."""
        match = re.search(r"<title>(.*?)</title>", self.html, re.IGNORECASE | re.DOTALL)
        self.assertIsNotNone(match, "Missing <title> tag")
        self.assertGreater(len(match.group(1).strip()), 5, "Page title is too short or empty")

    def test_meta_description(self):
        """Verify SEO meta description exists and is descriptive."""
        match = re.search(r'<meta\s+name=["\']description["\']\s+content=["\'](.*?)["\']', self.html, re.IGNORECASE)
        self.assertIsNotNone(match, "Missing meta description")
        self.assertGreater(len(match.group(1).strip()), 20, "Meta description is too short")

    def test_opengraph_meta_tags(self):
        """Verify essential OpenGraph meta tags (title, description, type, url)."""
        required_og = ["og:title", "og:description", "og:type", "og:url"]
        for prop in required_og:
            match = re.search(rf'<meta\s+property=["\']{prop}["\']\s+content=["\'](.*?)["\']', self.html)
            self.assertIsNotNone(match, f"Missing OpenGraph tag: {prop}")
            self.assertTrue(bool(match.group(1).strip()), f"OpenGraph tag {prop} content is empty")

    def test_favicon_link(self):
        """Verify favicon link exists."""
        match = re.search(r'<link\s+rel=["\']icon["\']', self.html, re.IGNORECASE)
        self.assertIsNotNone(match, "Missing favicon link")

    def test_schema_jsonld_validity(self):
        """Verify that Schema.org JSON-LD structured data is present and valid JSON."""
        match = re.search(r'<script\s+type=["\']application/ld\+json["\']\s*>([\s\S]*?)</script>', self.html)
        self.assertIsNotNone(match, "Missing Schema.org JSON-LD script")
        try:
            data = json.loads(match.group(1).strip())
        except json.JSONDecodeError as e:
            self.fail(f"Invalid JSON-LD schema: {e}")

        self.assertIn("@context", data, "JSON-LD missing @context")
        has_type = "@type" in data
        has_graph = "@graph" in data and isinstance(data["@graph"], list)
        self.assertTrue(has_type or has_graph, "JSON-LD missing @type or @graph")

    def test_no_duplicate_element_ids(self):
        """Verify there are zero duplicate IDs across the entire HTML document."""
        ids = self.collector.ids
        from collections import Counter
        counts = Counter(ids)
        duplicates = [item for item, count in counts.items() if count > 1]
        self.assertEqual(duplicates, [], f"Found duplicate element IDs in index.html: {duplicates}")

    def test_essential_section_ids_exist(self):
        """Verify that all portfolio sections exist as IDs in index.html."""
        sections = [
            "hero",
            "about",
            "experience",
            "education",
            "skills",
            "projects",
            "ai",
            "mindset",
            "interests",
            "contact",
        ]
        for sec in sections:
            self.assertIn(sec, self.collector.ids, f"Section id='{sec}' missing in index.html")

    def test_javascript_binding_targets_exist(self):
        """Verify that all element IDs referenced by JavaScript interactivity exist in DOM."""
        js_targets = [
            "hero-cv-btn",
            "hero-cv-dropdown",
            "hero-cv-container",
            "copy-email-btn",
            "email-text",
            "copy-icon",
            "check-icon",
            "theme-toggle-btn",
            "theme-toggle-mobile",
            "lang-toggle-btn",
            "lang-toggle-mobile",
            "hero-typewriter",
            "photo-carousel-track",
            "photo-prev-btn",
            "photo-next-btn",
            "photo-carousel-container",
            "photo-dots-container",
            "image-lightbox-modal",
            "lightbox-img",
            "lightbox-caption",
            "lightbox-close-btn",
            "start-adventure-btn",
            "adventure-rail",
            "adventure-rail-wrapper",
            "adventure-dialogue-box",
            "adventure-dialogue-inner",
            "dialogue-stage-label",
            "dialogue-text",
            "dialogue-avatar-btn",
            "dialogue-avatar-sprite",
            "dialogue-level-tile",
            "dialogue-mute-btn",
            "dialogue-mute-img",
            "dialogue-close-btn",
            "rail-character-walker",
            "rail-character-scale-wrap",
            "rail-character-sprite",
            "rail-active-indicator",
            "rail-exit-btn",
            "rail-exit-tooltip",
            "hero-photo-card",
            "hero-photo-wrapper",
            "hero-profile-img",
            "hero-portal-overlay",
            "hero-portal-sprite-wrap",
            "hero-portal-sprite",
            "adventure-stage-wrapper",
            "portfolio-loader",
            "loader-sprite",
            "loader-progress-bar",
            "loader-status-text",
            "loader-percent",
        ]
        for target in js_targets:
            self.assertIn(target, self.collector.ids, f"Required JS binding target id='{target}' missing in index.html")

    def test_all_images_have_alt_attribute(self):
        """Verify accessibility: every img tag has an alt attribute."""
        for img in self.collector.images:
            self.assertIn("alt", img, f"Image tag missing alt attribute: {img.get('src', 'unknown src')}")

    def test_external_links_security(self):
        """Verify all external target='_blank' links have rel='noopener noreferrer'."""
        for link in self.collector.links:
            target = link.get("target")
            href = link.get("href", "")
            if target == "_blank" and href.startswith("http"):
                rel = link.get("rel", "")
                self.assertIn("noopener", rel, f"External link {href} missing 'noopener' in rel")
                self.assertIn("noreferrer", rel, f"External link {href} missing 'noreferrer' in rel")

    def test_buttons_accessibility(self):
        """Verify buttons have text, title, or aria-label for screen reader accessibility."""
        for btn in self.collector.buttons:
            has_aria = "aria-label" in btn or "aria-labelledby" in btn or "title" in btn
            btn_id = btn.get("id", "")
            if btn_id in ["copy-email-btn", "theme-toggle-btn", "theme-toggle-mobile", "lightbox-close-btn", "lightbox-prev-btn", "lightbox-next-btn", "photo-prev-btn", "photo-next-btn", "rail-exit-btn", "dialogue-close-btn", "dialogue-mute-btn"]:
                self.assertTrue(has_aria, f"Icon button id='{btn_id}' missing aria-label or title for accessibility")

    def test_audio_suppressed_during_preloader(self):
        """Verify audio system and UI preloader cooperate to maintain 100% silence during loading."""
        audio_path = os.path.join(PUBLIC_DIR, "js", "modules", "audio.js")
        ui_path = os.path.join(PUBLIC_DIR, "js", "modules", "ui.js")
        index_path = os.path.join(DIST_DIR, "index.html")

        with open(audio_path, "r", encoding="utf-8") as f:
            audio_code = f.read()
        with open(ui_path, "r", encoding="utf-8") as f:
            ui_code = f.read()
        with open(index_path, "r", encoding="utf-8") as f:
            index_code = f.read()

        # Audio module checks preloader active status before synthesizing or unlocking
        self.assertIn("isPreloaderActive", audio_code)
        self.assertIn("portfolio-loader", audio_code)
        self.assertIn("__portfolioLoaderActive", audio_code)

        # UI module and index.html manage the preloader flag
        self.assertIn("__portfolioLoaderActive = true", index_code)
        self.assertIn("__portfolioLoaderActive = true", ui_code)
        self.assertIn("__portfolioLoaderActive = false", ui_code)

        # Adventure dialogue & UI updates do not run or play speaking blips when adventure mode is not active
        adv_path = os.path.join(PUBLIC_DIR, "js", "modules", "adventure.js")
        with open(adv_path, "r", encoding="utf-8") as f:
            adv_code = f.read()
        self.assertIn("function typeAdventureDialogue(text, onComplete) {\n    if (!isAdventureActive) return;", adv_code)
        self.assertIn("function updateAdventureUI(skipWalkerAnim) {\n    if (!isAdventureActive) return;", adv_code)

    def test_pulsing_badges_have_no_text_shadow(self):
        """Verify that pulsing dot status/project badges have no inline filter: drop-shadow creating duplicate letters."""
        with open(os.path.join(DIST_DIR, "index.html"), "r", encoding="utf-8") as f:
            index_code = f.read()

        # Find all divs containing animate-pulse dots
        pulse_badge_matches = re.findall(r'<div[^>]*class="[^"]*pixel-corners-btn[^"]*"[^>]*style="[^"]*drop-shadow[^"]*"[^>]*>\s*<span[^>]*animate-pulse', index_code)
        self.assertEqual(len(pulse_badge_matches), 0, f"Found pulsing badges with drop-shadow duplicating letters: {pulse_badge_matches}")

    def test_navbar_monogram_icon_source(self):
        """Verify the navbar monogram icon references /img/icons/favicon.png."""
        monograms = [img for img in self.collector.images if img.get("alt") == "Josue"]
        self.assertEqual(len(monograms), 1, "Expected exactly one navbar monogram image")
        self.assertEqual(monograms[0].get("src"), "/img/icons/favicon.png")
        self.assertEqual(monograms[0].get("class"), "w-full h-full object-cover pixelated")

    def test_sun_button_light_background_restored(self):
        """Verify the sun button in light mode uses the light button surface, not the chassis gray."""
        css_path = os.path.join(ROOT_DIR, "src", "styles", "styles.css")
        with open(css_path, "r", encoding="utf-8") as f:
            css_code = f.read()

        self.assertIn("html.light #theme-toggle-btn::before", css_code)
        self.assertIn("background: var(--light-surface) !important; /* Same light surface as the other buttons (not the darker chassis gray) */", css_code)

    def test_primary_button_hover_effects(self):
        """Verify primary blue/celeste button has an illuminated hover effect and glow in light mode."""
        css_path = os.path.join(ROOT_DIR, "src", "styles", "styles.css")
        with open(css_path, "r", encoding="utf-8") as f:
            css_code = f.read()

        self.assertIn("html.light .pixel-btn-primary:hover", css_code)
        self.assertIn("background: #38bdf8 !important;", css_code)
        self.assertIn("rgba(56, 189, 248, 0.5)", css_code)

    def test_stepped_border_badges_light_mode_corners(self):
        """Verify tech capsules and Guía badges use stepped border bevel system with 1.5px inset in light mode."""
        css_path = os.path.join(ROOT_DIR, "src", "styles", "styles.css")
        with open(css_path, "r", encoding="utf-8") as f:
            css_code = f.read()

        # Slate tech capsules
        self.assertIn("html.light .pixel-corners-btn.border-slate-700\\/60", css_code)
        self.assertIn("background: var(--light-frame) !important;", css_code)

        # Cyan badges (Guía badge)
        self.assertIn("html.light .pixel-corners-btn.border-cyan-800\\/60", css_code)
        self.assertIn("background: #0284c7 !important;", css_code)

    def test_every_stepped_border_color_has_its_styles(self):
        """A pixel-cornered label or photo whose color has no stepped rules shows a thin border with empty corners."""
        src = os.path.join(ROOT_DIR, "src")
        with open(os.path.join(src, "styles", "styles.css"), "r", encoding="utf-8") as f:
            css_code = f.read()
        markup = ""
        for folder, _, names in os.walk(src):
            for name in names:
                if name.endswith((".astro", ".js")):
                    with open(os.path.join(folder, name), "r", encoding="utf-8") as f:
                        markup += f.read()

        checked = set()
        for classes in re.findall(r'["\'`]([^"\'`]*pixel-corners-(?:btn|sm)[^"\'`]*)["\'`]', markup):
            names = classes.split()
            for name in names:
                escaped = name.replace(":", "\\:").replace("/", "\\/")
                if "pixel-corners-btn" in names and re.fullmatch(r"border-[a-z]+-\d+/\d+", name):
                    selector = ".pixel-corners-btn." + escaped
                    needed = [selector + "::before", "html.light " + selector]
                else:
                    continue
                checked.add(name)
                for rule in needed:
                    self.assertIn(rule, css_code, f"{name} needs its stepped border rules")
        self.assertIn("border-rose-500/40", checked)

        # Photo hover colors; the project screenshots keep theirs in a list apart from the markup
        hovers = set(re.findall(r"hover:border-([a-z]+)-500/50", markup))
        self.assertIn("indigo", hovers)
        for color in hovers:
            selector = ".lightbox-trigger.pixel-corners-sm.hover\\:border-" + color + "-500\\/50:hover"
            for rule in ("    " + selector, "html.light " + selector):
                self.assertIn(rule, css_code, f"{color} photos need their hover border rules")

    def test_hero_bio_has_period_with_nowrap_protection(self):
        """Verify hero bio has the final period (.) in both EN and ES, protected by whitespace-nowrap with C# / .NET so it never orphans alone."""
        with open(os.path.join(DIST_DIR, "index.html"), "r", encoding="utf-8") as f:
            index_code = f.read()
        with open(TRANSLATIONS_PATH, "r", encoding="utf-8") as f:
            trans_code = f.read()

        # Protected structure: whitespace-nowrap wrapper around badge and period
        nowrap_pattern = r'<span class="whitespace-nowrap"><span[^>]*>C# / \.NET</span>\.</span>'
        self.assertRegex(index_code, nowrap_pattern, "index.html missing whitespace-nowrap protected period after C# / .NET")

        matches = re.findall(nowrap_pattern, trans_code)
        self.assertEqual(len(matches), 2, "translations.js must have whitespace-nowrap protected period in both EN and ES hero_bio")

    def test_loader_init_text_has_no_brackets(self):
        """Verify the preloader initialization status text has no enclosing brackets [] in HTML and translations."""
        with open(os.path.join(DIST_DIR, "index.html"), "r", encoding="utf-8") as f:
            index_code = f.read()
        with open(TRANSLATIONS_PATH, "r", encoding="utf-8") as f:
            trans_code = f.read()

        # In index.html
        self.assertNotIn("[ SYSTEM INITIALIZING ]", index_code)
        self.assertNotIn("[ INICIALIZANDO SISTEMA ]", index_code)
        self.assertIn("SYSTEM INITIALIZING", index_code)

        # In translations.js
        self.assertNotIn('loader_init: "[', trans_code)
        self.assertNotIn(']"', trans_code.split("loader_init")[1].split("\n")[0])
        self.assertIn('loader_init: "SYSTEM INITIALIZING"', trans_code)
        self.assertIn('loader_init: "INICIALIZANDO SISTEMA"', trans_code)

    def test_hero_mobile_spacing_compact(self):
        """Verify hero section does not have excessive empty space (pt-20) on mobile between subnav and status badge."""
        with open(os.path.join(DIST_DIR, "index.html"), "r", encoding="utf-8") as f:
            index_code = f.read()

        hero_section_match = re.search(r'<section id="hero" class="([^"]+)"', index_code)
        self.assertIsNotNone(hero_section_match, "Hero section not found in index.html")
        classes = hero_section_match.group(1).split()

        # Ensure pt-20 is not used as base mobile padding
        self.assertNotIn("pt-20", classes, "Hero section has excessive mobile padding pt-20 (80px gap)")
        # Ensure a compact mobile padding like pt-6, pt-7, or pt-8 is used
        has_compact_pt = any(c in classes for c in ["pt-5", "pt-6", "pt-7", "pt-8"])
        self.assertTrue(has_compact_pt, f"Hero section missing compact mobile padding, found: {classes}")
        # Ensure desktop padding is preserved
        self.assertIn("md:pt-28", classes)

    def test_hero_cursor_blink_calmed(self):
        """Verify the hero typewriter cursor blink rate is slowed down to 1s (calmed by ~0.2s from 0.8s)."""
        css_path = os.path.join(ROOT_DIR, "src", "styles", "styles.css")
        with open(css_path, "r", encoding="utf-8") as f:
            css_code = f.read()

        self.assertNotIn("animation: cursorBlink 0.8s infinite;", css_code)
        self.assertIn("animation: cursorBlink 1s infinite;", css_code)

    def test_preloader_animation_and_fadeout_integrity(self):
        """Verify preloader fadeout transition, hidden styles, and progress animation logic."""
        css_path = os.path.join(ROOT_DIR, "src", "styles", "styles.css")
        ui_path = os.path.join(PUBLIC_DIR, "js", "modules", "ui.js")
        with open(css_path, "r", encoding="utf-8") as f:
            css_code = f.read()
        with open(ui_path, "r", encoding="utf-8") as f:
            ui_code = f.read()

        # CSS transitions and hidden state
        self.assertIn("transition: opacity 0.4s ease-out;", css_code)
        self.assertIn("#portfolio-loader.loader-hidden", css_code)
        self.assertIn("opacity: 0 !important;", css_code)
        self.assertIn("pointer-events: none !important;", css_code)

        # UI dismissal sequence in ui.js
        self.assertIn("progressBar.style.width = '100%'", ui_code)
        self.assertIn("percentText.textContent = '100%'", ui_code)
        self.assertIn("loader.classList.add('loader-hidden')", ui_code)
        self.assertIn("loader.style.display = 'none'", ui_code)

        # Progress calculation logic (min 15%, max 100%, fallback 10000ms)
        self.assertIn("Math.min(100, Math.max(15, Math.round(ratio * 100)))", ui_code)
        self.assertIn("setTimeout(dismissLoader, 10000)", ui_code)
        # Every image, full-size versions included, loads behind the loading screen
        self.assertIn("querySelectorAll('img[data-full-src]')", ui_code)
        self.assertIn("querySelectorAll('img[src]')", ui_code)

    def test_loader_progress_bar_wrapper_container(self):
        """Verify the loading bar on the preloader screen has an outer wrapper casing container that encases the chassis and bar."""
        with open(os.path.join(DIST_DIR, "index.html"), "r", encoding="utf-8") as f:
            index_code = f.read()
        css_path = os.path.join(ROOT_DIR, "src", "styles", "styles.css")
        with open(css_path, "r", encoding="utf-8") as f:
            css_code = f.read()

        # HTML structure: outer wrapper container enclosing chassis and bar
        self.assertIn("loader-progress-wrapper", index_code)
        self.assertIn("loader-progress-chassis", index_code)
        self.assertIn("loader-progress-bar", index_code)

        # Ensure hierarchy: wrapper surrounds chassis and bar inside #portfolio-loader
        wrapper_match = re.search(r'class="[^"]*loader-progress-wrapper[^"]*"[^>]*>[\s\S]*?class="[^"]*loader-progress-chassis[^"]*"[\s\S]*?id="loader-progress-bar"', index_code)
        self.assertIsNotNone(wrapper_match, "loader-progress-wrapper must enclose loader-progress-chassis and loader-progress-bar")

        # CSS styling: wrapper has stepped border and casing in both dark and light modes
        self.assertIn("#portfolio-loader .loader-progress-wrapper", css_code)
        self.assertIn("html.light #portfolio-loader .loader-progress-wrapper", css_code)
        self.assertIn("#portfolio-loader .loader-progress-chassis", css_code)
        self.assertIn("html.light #portfolio-loader .loader-progress-chassis", css_code)

    def test_preloader_bilingual_full_implementation(self):
        """Verify each language page renders its own preloader, with no text from the other language."""
        with open(INDEX_PATH, "r", encoding="utf-8") as f:
            index_code = f.read()
        with open(ES_INDEX_PATH, "r", encoding="utf-8") as f:
            es_index_code = f.read()
        with open(TRANSLATIONS_PATH, "r", encoding="utf-8") as f:
            trans_code = f.read()
        with open(os.path.join(PUBLIC_DIR, "js", "main.js"), "r", encoding="utf-8") as f:
            main_code = f.read()

        def loader_markup(page):
            return page.split('<div id="portfolio-loader"')[1].split('</div>\n  </div>')[0]

        # 1. The English page (/) has an English preloader
        en_loader = loader_markup(index_code)
        self.assertIn('aria-label="Loading portfolio..."', en_loader)
        self.assertIn('alt="Loading..."', en_loader)
        self.assertIn('SYSTEM INITIALIZING', en_loader)
        self.assertIn('JOSUE TORRES SIBAJA', en_loader)
        self.assertIn('LOADING ASSETS...', en_loader)
        self.assertNotIn('CARGANDO RECURSOS...', en_loader)
        self.assertNotIn('Cargando portafolio...', en_loader)

        # 2. The Spanish page (/es/) has a Spanish preloader from the first paint
        es_loader = loader_markup(es_index_code)
        self.assertIn('aria-label="Cargando portafolio..."', es_loader)
        self.assertIn('alt="Cargando..."', es_loader)
        self.assertIn('INICIALIZANDO SISTEMA', es_loader)
        self.assertIn('JOSUÉ TORRES SIBAJA', es_loader)
        self.assertIn('CARGANDO RECURSOS...', es_loader)
        self.assertNotIn('LOADING ASSETS...', es_loader)
        self.assertNotIn('Loading portfolio...', es_loader)

        # 3. Bilingual completeness in translations.js
        self.assertIn('loader_init: "SYSTEM INITIALIZING"', trans_code)
        self.assertIn('loader_status: "LOADING ASSETS..."', trans_code)
        self.assertIn('loader_aria: "Loading portfolio..."', trans_code)
        self.assertIn('loader_alt: "Loading..."', trans_code)

        self.assertIn('loader_init: "INICIALIZANDO SISTEMA"', trans_code)
        self.assertIn('loader_status: "CARGANDO RECURSOS..."', trans_code)
        self.assertIn('loader_aria: "Cargando portafolio..."', trans_code)
        self.assertIn('loader_alt: "Cargando..."', trans_code)

        # 4. Application bootstrap runs i18n before UI preloader initialization
        i18n_pos = main_code.find("PortfolioI18n.init")
        ui_pos = main_code.find("PortfolioUI.init")
        self.assertTrue(i18n_pos < ui_pos, "PortfolioI18n.init must run before PortfolioUI.init to ensure translated DOM")

    def test_character_sprites_preloading_and_dom_cache(self):
        """Verify all 8 character sprites are preloaded in head, pre-cached in DOM, and decoded in preloader."""
        with open(os.path.join(DIST_DIR, "index.html"), "r", encoding="utf-8") as f:
            index_code = f.read()
        with open(os.path.join(PUBLIC_DIR, "js", "modules", "ui.js"), "r", encoding="utf-8") as f:
            ui_code = f.read()

        sprites = [
            "idle.png",
            "front.png",
            "jump.png",
            "walk-1.png",
            "walk-2.png",
            "back.png",
            "back-walk-1.png",
            "back-walk-2.png"
        ]

        # 1. Check <link rel="preload" as="image"> in <head> for all 8 sprites
        for sprite in sprites:
            preload_tag = f'<link rel="preload" as="image" href="/img/character-sprites/{sprite}">'
            self.assertIn(preload_tag, index_code, f"Missing preload tag in head for {sprite}")

        # 2. Check DOM cache container exists and holds all 8 sprites
        self.assertIn('id="character-sprites-cache"', index_code)
        for sprite in sprites:
            img_tag = f'src="/img/character-sprites/{sprite}"'
            self.assertIn(img_tag, index_code, f"Missing cached img element for {sprite}")

        # 3. Check ui.js defines CHARACTER_SPRITES with all 8 sprites
        for sprite in sprites:
            sprite_path = f'/img/character-sprites/{sprite}'
            self.assertIn(sprite_path, ui_code, f"Missing sprite path {sprite} in ui.js")

        # 4. Check sprite decoding and global caching
        self.assertIn("window.__portfolioSpriteCache", ui_code)
        self.assertIn("spriteImg.decode", ui_code)
        self.assertIn("CHARACTER_SPRITES: CHARACTER_SPRITES", ui_code)

    def test_adventure_smooth_scroll_and_gpu_acceleration(self):
        """Verify programmatic scroll flag suppresses thrashing during startAdventure and sprites have GPU acceleration."""
        with open(os.path.join(PUBLIC_DIR, "js", "modules", "adventure.js"), "r", encoding="utf-8") as f:
            adv_code = f.read()
        with open(os.path.join(ROOT_DIR, "src", "styles", "styles.css"), "r", encoding="utf-8") as f:
            css_code = f.read()

        # 1. startAdventure sets isProgrammaticScroll = true to prevent scroll listener thrashing
        start_adv_block = adv_code.split("function startAdventure(")[1].split("isAdventureActive = true;")[0]
        self.assertIn("isProgrammaticScroll = true;", start_adv_block)

        # 2. styles.css contains GPU acceleration properties for character sprites
        self.assertIn("#hero-portal-sprite", css_code)
        self.assertIn("#rail-character-walker", css_code)
        self.assertIn("will-change: transform;", css_code)
        self.assertIn("transform: translateZ(0);", css_code)

    def test_adventure_motion_stays_on_compositor(self):
        """Verify the companion, rail indicator and page shift animate with transform, never top/left layout."""
        with open(os.path.join(PUBLIC_DIR, "js", "modules", "adventure.js"), "r", encoding="utf-8") as f:
            adv_code = f.read()
        with open(os.path.join(ROOT_DIR, "src", "styles", "styles.css"), "r", encoding="utf-8") as f:
            css_code = f.read()

        # 1. Walker and indicator move with translate3d, not the top property
        self.assertIn("function setRailOffset(", adv_code)
        self.assertNotIn("style.top", adv_code)
        self.assertNotIn("'top ' +", adv_code)

        # 2. The stage wrapper slides with transform instead of left
        wrapper_rule = css_code.split("#adventure-stage-wrapper {")[1].split("}")[0]
        self.assertIn("transition: transform", wrapper_rule)
        self.assertNotIn("left", wrapper_rule)
        self.assertNotIn("stageWrapper.style.left", adv_code)

        # 3. Typewriter flips one character per tick instead of rebuilding innerHTML
        self.assertIn("function buildDialogueTypewriter(", adv_code)
        self.assertNotIn("dialogueTextEl.innerHTML", adv_code)

        # 4. Landing hops use an animation (Tailwind translate classes lose to the translateZ(0) GPU rule)
        self.assertIn("@keyframes sprite-hop", css_code)
        self.assertNotIn("-translate-y-2", adv_code)
        self.assertNotIn("-translate-y-3", adv_code)

    def test_long_scrolls_avoid_per_frame_blur(self):
        """Verify long scrolls (e.g. a companion jump to the last section) don't re-blur the page every frame."""
        with open(os.path.join(ROOT_DIR, "src", "styles", "styles.css"), "r", encoding="utf-8") as f:
            css_code = f.read()

        # 1. The ~30 near-opaque cards and the fixed dialogue box have no backdrop blur
        card_rule = css_code.split(".pixel-frame-inner {")[1].split("}")[0]
        self.assertNotIn("backdrop-filter", card_rule)
        dialogue_rule = css_code.split("#adventure-dialogue-inner {")[1].split("}")[0]
        self.assertNotIn("backdrop-filter", dialogue_rule)

        # 2. The shifted page uses a 2D translate, so it does not stay in one giant GPU layer
        shifted_rule = css_code.split(".adventure-stage-shifted #adventure-stage-wrapper {")[1].split("}")[0]
        self.assertIn("translateX(", shifted_rule)
        self.assertNotIn("translate3d", shifted_rule)

    def test_adventure_intro_cancelled_on_close(self):
        """Verify the intro timers are tied to a session so closing mid-intro never revives the rail or dialogue."""
        with open(os.path.join(PUBLIC_DIR, "js", "modules", "adventure.js"), "r", encoding="utf-8") as f:
            adv_code = f.read()

        self.assertIn("function later(", adv_code)
        self.assertIn("function clearIntroIntervals(", adv_code)

        start_block = adv_code.split("function startAdventure(")[1].split("function closeAdventure(")[0]
        close_block = adv_code.split("function closeAdventure(")[1].split("function initAdventureMode(")[0]
        self.assertIn("adventureSession++;", start_block)
        intro_block = start_block.split("adventureSession++;")[1]
        self.assertNotIn("setTimeout(", intro_block)
        self.assertNotIn("setInterval(", intro_block)
        self.assertIn("adventureSession++;", close_block)
        self.assertIn("clearIntroIntervals();", close_block)

    def test_language_url_parameter_support(self):
        """Verify ?lang=en|es wins over the saved preference and sends the visitor to that language's page."""
        for path in (INDEX_PATH, ES_INDEX_PATH):
            with open(path, "r", encoding="utf-8") as f:
                head_code = f.read().split("</head>")[0]

            self.assertIn("const urlLang = new URLSearchParams(window.location.search).get('lang');", head_code)
            self.assertIn("const savedLang = localStorage.getItem('portfolio_lang');", head_code)
            self.assertIn("const wantedLang = (urlLang === 'en' || urlLang === 'es') ? urlLang : savedLang;", head_code)
            self.assertIn("window.location.replace((wantedLang === 'es' ? '/es/' : '/') + window.location.hash);", head_code)

    def test_education_cards_have_no_status_badge(self):
        """Verify the education cards carry no "Graduating"/"Completed" badge, in the markup or the translations."""
        with open(os.path.join(ROOT_DIR, "src", "components", "sections", "Education.astro"), "r", encoding="utf-8") as f:
            self.assertNotIn("_status", f.read())
        with open(os.path.join(ROOT_DIR, "src", "i18n", "translations.js"), "r", encoding="utf-8") as f:
            self.assertIsNone(re.search(r"edu_\w+_status", f.read()))

    def test_theme_does_not_change_font_weight(self):
        """Verify the light theme only changes colors, so texts of the same kind keep the same weight."""
        with open(os.path.join(ROOT_DIR, "src", "styles", "styles.css"), "r", encoding="utf-8") as f:
            css_code = f.read()
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css_code):
            if "html.light" in selector:
                self.assertNotIn("font-weight", body, selector.strip())

    def test_dialogue_text_area_fits_its_lines_on_phones(self):
        """Verify the companion's text area, box and the map above it shrink with the phone width (5, 4 and 3 lines)."""
        dialogue_text = re.search(r'<p id="dialogue-text" class="([^"]+)"', self.html).group(1).split()
        for cls in ["h-[84px]", "min-[360px]:h-[66px]", "min-[480px]:h-[50px]", "sm:h-[58px]"]:
            self.assertIn(cls, dialogue_text)
        box = re.search(r'<div id="adventure-dialogue-box" class="([^"]+)"', self.html).group(1).split()
        for cls in ["h-[160px]", "min-[360px]:h-[142px]", "min-[480px]:h-[128px]", "sm:h-[136px]"]:
            self.assertIn(cls, box)
        rail = re.search(r'<aside id="adventure-rail" class="([^"]+)"', self.html).group(1).split()
        for cls in ["bottom-[172px]", "min-[360px]:bottom-[154px]", "min-[480px]:bottom-[140px]", "sm:bottom-[166px]"]:
            self.assertIn(cls, rail)


    def test_map_returns_when_the_window_grows(self):
        """Verify a guide opened on a phone brings the map on screen, at the current level, once the window is wide."""
        with open(os.path.join(PUBLIC_DIR, "js", "modules", "adventure.js"), "r", encoding="utf-8") as f:
            code = f.read()
        self.assertIn("window.addEventListener('resize', syncRailWithViewport)", code)
        sync = code.split("function syncRailWithViewport()")[1].split("\n  }\n")[0]
        self.assertIn("showRail()", sync)
        self.assertIn("placeRailMarkers()", sync)
        show = code.split("function showRail()")[1].split("\n  }\n")[0]
        self.assertIn("rail.classList.remove('opacity-0', 'translate-x-48')", show)
        self.assertIn("return window.innerWidth >= 640 && window.innerHeight >= 600;", code)
        with open(os.path.join(ROOT_DIR, "src", "styles", "styles.css"), "r", encoding="utf-8") as f:
            self.assertIn("(min-width: 640px) and (max-height: 599px)", f.read())

    def test_youtube_loads_only_after_play(self):
        """Verify the vodcast shows a local cover and ui.js mounts the YouTube player only on click."""
        self.assertNotIn("<iframe", self.html, "No iframe should load with the page")
        self.assertNotIn("youtube.com/embed", self.html)
        facade = re.search(r'<button[^>]*class="video-facade[^"]*"[^>]*>', self.html)
        self.assertIsNotNone(facade, "Missing the click-to-play video button")
        self.assertIn('data-youtube-id="ltSKzyDhLzY"', facade.group(0))
        self.assertIn("aria-label=", facade.group(0))
        self.assertTrue(os.path.exists(os.path.join(PUBLIC_DIR, "img", "projects", "vodcast", "cover.jpg")))
        with open(os.path.join(PUBLIC_DIR, "js", "modules", "ui.js"), "r", encoding="utf-8") as f:
            ui_code = f.read()
        self.assertIn("setupVideoFacades();", ui_code.split("function initUI()")[1])
        self.assertIn("'https://www.youtube-nocookie.com/embed/'", ui_code)
        self.assertIn("?autoplay=1", ui_code)

    def test_audio_unlock_touch_listener_is_passive(self):
        """Verify the audio unlock listens to touchstart passively, so it never delays scrolling."""
        with open(os.path.join(PUBLIC_DIR, "js", "modules", "audio.js"), "r", encoding="utf-8") as f:
            audio_code = f.read()
        self.assertIn("document.addEventListener('touchstart', unlockAudio, { capture: true, passive: true });", audio_code)
        self.assertNotIn("addEventListener('touchstart', unlockAudio, true)", audio_code)

    def test_pixel_buttons_use_jetbrains_mono(self):
        """Verify every pixel button uses JetBrains Mono (not the OS's own monospace) and the hero labels stay on one line."""
        with open(os.path.join(ROOT_DIR, "src", "styles", "styles.css"), "r", encoding="utf-8") as f:
            css_code = f.read()
        block = css_code.split("    .pixel-btn {")[1].split("}")[0]
        self.assertIn("font-family: 'JetBrains Mono', ui-monospace", block)
        hero = self.html.split('<section id="hero"')[1].split("</section>")[0]
        hero_buttons = re.findall(r'class="w-full sm:w-auto pixel-btn [^"]*"', hero)
        self.assertEqual(len(hero_buttons), 2)
        for cls in hero_buttons:
            self.assertIn("whitespace-nowrap", cls)

if __name__ == "__main__":
    unittest.main()
