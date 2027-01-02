"""
Tests for the Localized Pages
Validates that the build writes one page per language (English at /, Spanish at /es/),
each with its own <html lang>, title, canonical address and hreflang alternates, every
data-i18n element rendered in that language, and only that language shipped to the scripts.
"""

import html
import json
import os
import re
import unittest
from html.parser import HTMLParser

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIR = os.path.join(ROOT_DIR, "dist")
PUBLIC_DIR = os.path.join(ROOT_DIR, "public")
SITE = "https://josuetorressibaja.com"

PAGES = {
    "en": {"path": os.path.join(DIST_DIR, "index.html"), "url": f"{SITE}/", "og_locale": "en_US"},
    "es": {"path": os.path.join(DIST_DIR, "es", "index.html"), "url": f"{SITE}/es/", "og_locale": "es_CR"},
}


class I18nElementCollector(HTMLParser):
    """Collects the rendered text and attributes of every element marked with a data-i18n* key."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.texts = []  # (key, text)
        self.attrs = []  # (key, attribute, value)
        self.lang_links = []
        self._open = []  # stack of [tag, key or None, collected text]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "data-i18n-aria" in a:
            self.attrs.append((a["data-i18n-aria"], "aria-label", a.get("aria-label")))
        if "data-i18n-title" in a:
            self.attrs.append((a["data-i18n-title"], "title", a.get("title")))
        if tag == "a" and "lang-switch-btn" in a.get("class", ""):
            self.lang_links.append(a)
        if tag in ("img", "br", "meta", "link", "input"):
            return
        self._open.append([tag, a.get("data-i18n"), []])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in ("img", "br", "meta", "link", "input") and self._open:
            self._open.pop()

    def handle_data(self, data):
        for entry in self._open:
            if entry[1] is not None:
                entry[2].append(data)

    def handle_endtag(self, tag):
        while self._open:
            entry = self._open.pop()
            if entry[1] is not None:
                self.texts.append((entry[1], "".join(entry[2])))
            if entry[0] == tag:
                break


def read_page(lang):
    with open(PAGES[lang]["path"], "r", encoding="utf-8") as f:
        return f.read()


def runtime_strings(page):
    match = re.search(r"window\.I18N = (\{.*?\});</script>", page, re.DOTALL)
    return json.loads(match.group(1)) if match else None


class TestLocalizedPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {lang: read_page(lang) for lang in PAGES}
        cls.dicts = {lang: runtime_strings(page) for lang, page in cls.pages.items()}

    def test_one_page_per_language(self):
        """Verify the build writes / and /es/."""
        for lang, info in PAGES.items():
            self.assertTrue(os.path.exists(info["path"]), f"Missing built page for '{lang}': {info['path']}")

    def test_html_lang_matches_page(self):
        """Verify each page declares its own language on <html>."""
        for lang, page in self.pages.items():
            self.assertRegex(page, rf'<html lang="{lang}"', f"/{lang} page has the wrong <html lang>")

    def test_scripts_receive_only_the_page_language(self):
        """Verify window.I18N holds exactly the page's language."""
        for lang, strings in self.dicts.items():
            self.assertIsNotNone(strings, f"window.I18N missing on the '{lang}' page")
            self.assertEqual(list(strings.keys()), [lang])
            self.assertGreater(len(strings[lang]), 200, f"window.I18N for '{lang}' has too few keys")

    def test_runtime_strings_cannot_close_the_script(self):
        """Verify no raw '<' reaches the inline window.I18N script."""
        for lang, page in self.pages.items():
            script = re.search(r"window\.I18N = (\{.*?\});</script>", page, re.DOTALL).group(1)
            self.assertNotIn("<", script, f"Unescaped '<' in the '{lang}' window.I18N script")

    def test_title_and_description_are_localized(self):
        """Verify <title>, meta description and Open Graph tags come from the page's dictionary."""
        for lang, page in self.pages.items():
            strings = self.dicts[lang][lang]
            title = re.search(r"<title>(.*?)</title>", page).group(1)
            self.assertEqual(html.unescape(title), strings["page_title"])
            description = re.search(r'<meta name="description" content="([^"]*)"', page).group(1)
            self.assertEqual(html.unescape(description), strings["meta_description"])
            og_title = re.search(r'<meta property="og:title" content="([^"]*)"', page).group(1)
            self.assertEqual(html.unescape(og_title), strings["page_title"])
            self.assertIn(f'<meta property="og:locale" content="{PAGES[lang]["og_locale"]}">', page)

    def test_canonical_points_to_the_page_itself(self):
        """Verify each page is canonical to its own address."""
        for lang, page in self.pages.items():
            self.assertIn(f'<link rel="canonical" href="{PAGES[lang]["url"]}">', page)
            self.assertIn(f'<meta property="og:url" content="{PAGES[lang]["url"]}">', page)

    def test_hreflang_alternates_list_every_language(self):
        """Verify both pages link to every language and to the English x-default."""
        for page in self.pages.values():
            for lang, info in PAGES.items():
                self.assertIn(f'<link rel="alternate" hreflang="{lang}" href="{info["url"]}">', page)
            self.assertIn(f'<link rel="alternate" hreflang="x-default" href="{SITE}/">', page)

    def test_data_i18n_text_is_rendered_in_the_page_language(self):
        """Verify every data-i18n element shows its dictionary text for that page."""
        for lang, page in self.pages.items():
            strings = self.dicts[lang][lang]
            collector = I18nElementCollector()
            collector.feed(page)
            self.assertGreater(len(collector.texts), 150, f"Too few data-i18n elements on the '{lang}' page")
            for key, text in collector.texts:
                self.assertIn(key, strings, f"data-i18n key '{key}' missing from the '{lang}' strings")
                self.assertEqual(text, strings[key], f"data-i18n '{key}' is not rendered in '{lang}'")

    def test_data_i18n_attributes_are_rendered_in_the_page_language(self):
        """Verify every data-i18n-aria / data-i18n-title attribute holds its dictionary text."""
        for lang, page in self.pages.items():
            strings = self.dicts[lang][lang]
            collector = I18nElementCollector()
            collector.feed(page)
            self.assertGreater(len(collector.attrs), 10, f"Too few data-i18n-aria/title attributes on the '{lang}' page")
            for key, attribute, value in collector.attrs:
                self.assertEqual(value, strings[key], f"{attribute} for '{key}' is not rendered in '{lang}'")

    def test_data_i18n_html_is_rendered_in_the_page_language(self):
        """Verify every data-i18n-html element contains its dictionary markup for that page."""
        for lang, page in self.pages.items():
            strings = self.dicts[lang][lang]
            keys = set(re.findall(r'data-i18n-html="([^"]+)"', page))
            self.assertGreater(len(keys), 5, f"Too few data-i18n-html elements on the '{lang}' page")
            for key in keys:
                self.assertIn(strings[key], page, f"data-i18n-html '{key}' is not rendered in '{lang}'")

    def test_language_button_links_to_the_other_page(self):
        """Verify the single EN/ES button (desktop and mobile) shows the current language and links to the other page."""
        for lang, page in self.pages.items():
            collector = I18nElementCollector()
            collector.feed(page)
            other = "es" if lang == "en" else "en"
            self.assertEqual([link["id"] for link in collector.lang_links], ["lang-toggle-btn", "lang-toggle-mobile"])
            for link in collector.lang_links:
                self.assertEqual(link["data-lang"], other)
                self.assertEqual(link["hreflang"], other)
                self.assertEqual(link["href"], "/es/" if other == "es" else "/")
            labels = re.findall(r'<a id="lang-toggle-[^>]*>([^<]*)</a>', page)
            self.assertEqual([label.strip() for label in labels], [lang.upper()] * 2)

    def test_adventure_rail_labels_are_localized(self):
        """Verify the nine rail checkpoints carry the page's level names."""
        for lang, page in self.pages.items():
            strings = self.dicts[lang][lang]
            for i, aria in enumerate(strings["adv_node_arias"]):
                self.assertIn(f'data-level="{i}"', page)
                self.assertIn(f'aria-label="{html.escape(aria, quote=True)}"', page)
            for tooltip in strings["adv_node_tooltips"]:
                self.assertIn(html.escape(tooltip, quote=False), page)

    def test_every_section_is_in_the_menu_and_the_map(self):
        """Verify the three menus and the adventure map list every section, in page order."""
        with open(os.path.join(PUBLIC_DIR, "js", "modules", "adventure.js"), "r", encoding="utf-8") as f:
            ids = re.findall(r"'#(\w+)'", re.search(r"var sectionIds = \[([^\]]*)\]", f.read()).group(1))
        for lang, page in self.pages.items():
            sections = re.findall(r'<section id="(\w+)"', page)
            self.assertEqual(ids, sections)
            self.assertEqual(re.findall(r'data-target="#(\w+)"', page), sections, f"map on the '{lang}' page")
            menus = re.findall(r'<a href="#(\w+)" data-i18n="nav_', page)
            self.assertEqual(menus, sections[1:] * 3, f"menus on the '{lang}' page")
            self.assertEqual(len(self.dicts[lang][lang]["adv_stage_labels"]), len(sections))

    def test_photo_places_are_translated(self):
        """Verify the photo places use each page's language and the place tag has one fixed width."""
        for page, own, other in [("index.html", ["Naomi Park, Quepos", "Bejuco Beach, Parrita"], ["Parque Naomi", "Playa Bejuco"]),
                                 ("es/index.html", ["Parque Naomi, Quepos", "Playa Bejuco, Parrita"], ["Naomi Park", "Bejuco Beach"])]:
            with open(os.path.join(ROOT_DIR, "dist", *page.split("/")), "r", encoding="utf-8") as f:
                html = f.read()
            for place in own:
                self.assertIn(f'data-location-name="{place}, Puntarenas, Costa Rica"', html)
                self.assertIn(f'<span class="truncate">{place}</span>', html)
            for place in other:
                self.assertNotIn(place, html)
            self.assertRegex(html, r'id="lightbox-location-link"[^>]*sm:w-\[34rem\]')
            # One font for the whole tag: the place and the Google Maps text
            tag = html.split('id="lightbox-location-link"')[1].split('</a>')[0]
            self.assertNotIn('font-mono', tag)

    def test_education_cards_link_their_documents(self):
        """Verify the degree links the academic record and the UNA card its certificate, with localized tooltips."""
        for lang, page in self.pages.items():
            strings = self.dicts[lang][lang]
            for link_id, pdf, title_key, btn_key in [
                ("ucr-record-link", "Josue_Torres_Sibaja_Academic_Record.pdf", "edu_ucr_record_title", "edu_ucr_record_btn"),
                ("una-cert-link", "Josue_Torres_Sibaja_English_Certificate_UNA.pdf", "edu_una_cert_title", "edu_una_cert_btn"),
            ]:
                link = re.search(rf'<a id="{link_id}"[^>]*>', page)
                self.assertIsNotNone(link, f"{link_id} missing on the '{lang}' page")
                self.assertIn(f'href="/docs/{pdf}"', link.group(0))
                self.assertIn(f'title="{html.escape(strings[title_key], quote=True)}"', link.group(0))
                self.assertIn(html.escape(strings[btn_key], quote=False), page)

    def test_typing_zoo_project_card(self):
        """Verify Typing Zoo is listed after the CS Interactive Workshop, with its live site and repository."""
        for lang, page in self.pages.items():
            projects = page.split('id="projects"')[1].split("</section>")[0]
            workshop = projects.find("https://workshop.josuetorressibaja.com/")
            typing = projects.find("https://typing.josuetorressibaja.com/")
            self.assertTrue(0 <= workshop < typing, f"Typing Zoo should follow the workshop on the '{lang}' page")
            self.assertIn("https://github.com/josuetorressibaja/typing-zoo", projects)
            strings = self.dicts[lang][lang]
            for key in ["p6_type", "p6_title", "p6_desc", "p6_b1", "p6_b4"]:
                self.assertIn(html.escape(strings[key], quote=False), projects, f"{key} missing on the '{lang}' page")

    def test_section_order(self):
        """Verify Projects comes right after Experience, and AI is one of the four skill cards."""
        order = ["hero", "about", "experience", "projects", "education", "skills", "mindset", "interests", "contact"]
        for lang, page in self.pages.items():
            positions = [page.find(f'<section id="{sid}"') for sid in order]
            self.assertNotIn(-1, positions, f"a section is missing on the '{lang}' page")
            self.assertEqual(positions, sorted(positions), f"sections out of order on the '{lang}' page")
            self.assertNotIn('<section id="ai"', page)
            skills = page.split('<section id="skills"')[1].split("</section>")[0]
            self.assertIn('<div id="ai" class="card-hover', skills, f"AI should be one more skill card on the '{lang}' page")
            self.assertEqual(skills.count('<div class="terminal-header">'), 4)
            self.assertEqual([ul.count('<li ') for ul in skills.split('<ul ')[1:]], [6, 6, 6, 6])

    def test_featured_project_screenshots(self):
        """Verify the four main projects show a screenshot loaded with the page, in the page's language when the app has one."""
        for lang, page in self.pages.items():
            projects = page.split('id="projects"')[1].split("</section>")[0]
            for path in [f"cs-interactive-workshop/{n}-{lang}.jpg" for n in (1, 2)] + [f"typing-zoo/{n}-{lang}.jpg" for n in (1, 2)] + ["mi-vueltica/1.jpg", "mi-vueltica/2.jpg", "virtual-microscope/1.jpg", "virtual-microscope/2.jpg"]:
                img = re.search(rf'<img[^>]*src="/img/projects/thumbs/{re.escape(path)}"[^>]*>', projects)
                self.assertIsNotNone(img, f"{path} missing on the '{lang}' page")
                self.assertIn(f'data-full-src="/img/projects/{path}"', img.group(0))
                self.assertNotIn('loading="lazy"', img.group(0))
                self.assertTrue(os.path.exists(os.path.join(PUBLIC_DIR, "img", "projects", path)))
                self.assertTrue(os.path.exists(os.path.join(PUBLIC_DIR, "img", "projects", "thumbs", path)))

    def test_cards_share_one_label_style(self):
        """Verify every role and project card opens with the same coloured label, each role in its own accent."""
        label = re.compile(r'pixel-corners-btn bg-slate-900 border border-(\w+)-500/40 text-\1-400 [^"]*font-mono"[^>]*>\s*<span class="[^"]*bg-\1-400 animate-pulse shrink-0"[^>]*></span>\s*<span data-i18n="(\w+)"')
        for lang, page in self.pages.items():
            self.assertNotIn(".accent}", page, f"an accent class was not interpolated on the '{lang}' page")
            found = {}
            for sid in ("experience", "projects"):
                section = page.split(f'<section id="{sid}"')[1].split("</section>")[0]
                found[sid] = [(key, color) for color, key in label.findall(section)]
            self.assertEqual(found["experience"], [("itori_badge", "amber"), ("lasce_type", "cyan"), ("experience_type", "emerald")])
            self.assertEqual([key for key, _ in found["projects"]], ["p3_type", "p1_type", "p5_type", "p6_type", "p4_type", "p0_type"])

    def test_phones_show_only_the_date_above_the_title(self):
        """Verify the coloured labels and the places are hidden on phones, and Itöri's award still shows there."""
        for lang, page in self.pages.items():
            labels = re.findall(r'class="([^"]*)pixel-corners-btn bg-slate-900 border border-\w+-500/40 [^"]*font-mono"[^>]*>\s*<span class="[^"]*animate-pulse shrink-0"', page)
            self.assertEqual([c.split()[:2] for c in labels], [["hidden", "md:inline-flex"]] * 9, f"on the '{lang}' page")
            for key in ("itori", "lasce", "experience"):
                self.assertRegex(page, rf'data-i18n="{key}_location" class="hidden md:inline ', f"{key} on the '{lang}' page")
            self.assertRegex(page, r'data-i18n="itori_badge" class="md:hidden ')

    def test_section_headings_share_one_size(self):
        """Verify every section heading uses the same type size."""
        for lang, page in self.pages.items():
            headings = re.findall(r'<h3 data-i18n="\w+_heading" class="([^"]*)"', page)
            self.assertGreaterEqual(len(headings), 6)
            for classes in headings:
                self.assertIn("text-3xl sm:text-4xl font-extrabold", classes, f"on the '{lang}' page")

    def test_icon_boxes_put_the_text_below_on_phones(self):
        """Verify the Information Technology support boxes keep the icon beside the title and the text below both on phones."""
        for lang, page in self.pages.items():
            for n in range(1, 5):
                self.assertRegex(page, rf'data-i18n="experience_item{n}_desc" class="col-span-2 md:col-span-1 ', f"item {n} on the '{lang}' page")

    def test_dates_sit_below_the_label_on_narrow_cards(self):
        """Verify the date takes its own row: up to tablets on the compact cards, and on phones on the wide ones."""
        for lang, page in self.pages.items():
            for key in ("p4", "p0"):
                self.assertRegex(page, rf'data-i18n="{key}_date" class="w-full lg:w-auto ', f"{key} on the '{lang}' page")
            for key in ("p3", "p6", "p5", "p1"):
                self.assertRegex(page, rf'data-i18n="{key}_date" class="w-full md:w-auto ', f"{key} on the '{lang}' page")
            for key in ("itori", "lasce", "experience"):
                self.assertRegex(page, rf'<div class="w-full flex [^"]*md:contents"[^>]*>\s*<span data-i18n="{key}_timeframe"', f"{key} on the '{lang}' page")

    def test_card_buttons_share_one_size(self):
        """Verify every button in a role, project or education card uses the shared classes, with one or two per row."""
        for lang, page in self.pages.items():
            for sid, rows in (("experience", [1, 2, 1]), ("projects", [2, 1, 2, 2, 1, 2]), ("education", [1, 1])):
                section = page.split(f'<section id="{sid}"')[1].split("</section>")[0]
                counts = [row.split("</div>")[0].count(" card-btn\"") for row in re.split(r'class="[^"]* card-actions[^"]*"', section)[1:]]
                self.assertEqual(counts, rows, f"{sid} on the '{lang}' page")
                self.assertEqual(section.count("pixel-btn pixel-btn-"), sum(rows) + section.count("pixel-btn pixel-btn-icon"))

    def test_photo_groups(self):
        """Verify every family of photos is grouped for the viewer's arrows, and single photos are not."""
        for lang, page in self.pages.items():
            groups, stack = [], []
            for tag in re.finditer(r"<(/?)div\b([^>]*)>", page):
                if tag.group(1):
                    stack.pop()
                    continue
                stack.append(len(groups) if "data-photo-group" in tag.group(2) else None)
                if stack[-1] is not None:
                    groups.append(0)
                if "lightbox-trigger" in tag.group(2):
                    owner = next((g for g in reversed(stack) if g is not None), None)
                    if owner is None:
                        groups.append(-1)
                    else:
                        groups[owner] += 1
            # Orientation Office, four projects, landscapes and handicrafts; the profile and LASCE photos stand alone.
            self.assertEqual([g for g in groups if g != -1], [3, 2, 2, 2, 2, 6, 3], f"photo groups on the '{lang}' page")
            self.assertEqual(groups.count(-1), 2, f"single photos on the '{lang}' page")
            for btn in ("lightbox-prev-btn", "lightbox-next-btn"):
                self.assertEqual(page.count(f'id="{btn}"'), 1)

    def test_phone_carousels(self):
        """Verify the galleries of three or more photos are carousels with dots and a swipe hint."""
        for lang, page in self.pages.items():
            galleries = page.split("<div data-carousel ")[1:] + page.split('id="photo-carousel-container" data-carousel ')[1:]
            self.assertEqual(len(galleries), 3, f"carousels on the '{lang}' page")
            for part in ("data-carousel-track", "data-carousel-dots"):
                self.assertEqual(len(re.findall(rf"\s{part}[\s>]", page)), 3, f"{part} on the '{lang}' page")
            # One hint per carousel and one in the full-screen viewer
            self.assertEqual(page.count('data-i18n="photo_swipe_hint"'), 4)

    def test_sitemap_lists_both_languages(self):
        """Verify the sitemap lists / and /es/ with their hreflang alternates."""
        with open(os.path.join(PUBLIC_DIR, "sitemap.xml"), "r", encoding="utf-8") as f:
            sitemap = f.read()
        for info in PAGES.values():
            self.assertIn(f"<loc>{info['url']}</loc>", sitemap)
        self.assertEqual(sitemap.count('hreflang="es"'), 2)


if __name__ == "__main__":
    unittest.main()
