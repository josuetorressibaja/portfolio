"""
Tests for Portfolio Assets Integrity
Validates that every image, sprite, icon, document, modular script, and stylesheet referenced in HTML,
CSS, and JavaScript actually exists on disk, has non-zero file size, and is accessible.
"""

import os
import re
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_DIR = os.path.join(ROOT_DIR, "public")
DIST_DIR = os.path.join(ROOT_DIR, "dist")
INDEX_PATH = os.path.join(DIST_DIR, "index.html")
CSS_PATH = os.path.join(ROOT_DIR, "src", "styles", "styles.css")
JS_DIR = os.path.join(PUBLIC_DIR, "js")


class TestAssetsIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(INDEX_PATH, "r", encoding="utf-8") as f:
            cls.html = f.read()

        cls.css = ""
        if os.path.exists(CSS_PATH):
            with open(CSS_PATH, "r", encoding="utf-8") as f:
                cls.css = f.read()

        cls.js_texts = []
        for root, _, files in os.walk(JS_DIR):
            for file in files:
                if file.endswith(".js"):
                    with open(os.path.join(root, file), "r", encoding="utf-8") as f:
                        cls.js_texts.append(f.read())

    def _resolve_path(self, relative_path):
        clean = relative_path.strip().lstrip("./").replace("/", os.sep)
        clean = clean.split("?")[0].split("#")[0]
        return os.path.join(PUBLIC_DIR, clean)

    def test_favicon_exists(self):
        """Verify root favicon.ico exists, img/icons/favicon.png exists, and other duplicates are removed."""
        ico_path = os.path.join(PUBLIC_DIR, "favicon.ico")
        icons_png_path = os.path.join(PUBLIC_DIR, "img", "icons", "favicon.png")
        img_png_path = os.path.join(PUBLIC_DIR, "img", "favicon.png")
        root_png_path = os.path.join(PUBLIC_DIR, "favicon.png")

        self.assertTrue(os.path.exists(ico_path), "favicon.ico missing from root")
        self.assertGreater(os.path.getsize(ico_path), 0, "favicon.ico in root is empty")
        self.assertTrue(os.path.exists(icons_png_path), "favicon.png missing from img/icons/ directory")
        self.assertGreater(os.path.getsize(icons_png_path), 0, "img/icons/favicon.png is empty")
        self.assertFalse(os.path.exists(img_png_path), "img/favicon.png should be removed (only img/icons/favicon.png and root favicon.ico)")
        self.assertFalse(os.path.exists(root_png_path), "favicon.png should not exist in root (only favicon.ico in root)")

    def test_all_html_img_sources_exist(self):
        """Verify all local image sources in index.html exist on disk."""
        srcs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', self.html)
        local_srcs = [s for s in srcs if not s.startswith("http") and not s.startswith("data:")]
        self.assertGreater(len(local_srcs), 5, "Too few local images found in index.html")

        for src in local_srcs:
            full_path = self._resolve_path(src)
            self.assertTrue(os.path.exists(full_path), f"Image referenced in index.html not found: {src}")
            self.assertGreater(os.path.getsize(full_path), 0, f"Image file is empty (0 bytes): {src}")

    def test_all_html_doc_links_exist(self):
        """Verify resume/CV documents referenced in index.html exist on disk."""
        hrefs = re.findall(r'<a[^>]+href=["\']([^"\']+\.pdf)["\']', self.html)
        local_docs = [h for h in hrefs if not h.startswith("http")]
        self.assertGreater(len(local_docs), 0, "No local PDF documents found in index.html")

        for doc in local_docs:
            full_path = self._resolve_path(doc)
            self.assertTrue(os.path.exists(full_path), f"Document referenced in index.html not found: {doc}")
            self.assertGreater(os.path.getsize(full_path), 0, f"Document file is empty: {doc}")

    def test_documents_follow_the_naming_convention_and_are_linked(self):
        """Verify every PDF in public/docs is named Josue_Torres_Sibaja_<Name>.pdf, is a real PDF and is linked from the page."""
        docs_dir = os.path.join(PUBLIC_DIR, "docs")
        docs = sorted(f for f in os.listdir(docs_dir) if not f.startswith("."))
        self.assertIn("Josue_Torres_Sibaja_Academic_Record.pdf", docs)
        linked = set(re.findall(r'href="/docs/([^"]+)"', self.html))
        for doc in docs:
            self.assertRegex(doc, r"^Josue_Torres_Sibaja_[A-Z][A-Za-z]*(_[A-Z][A-Za-z]*)*\.pdf$", f"Badly named document: {doc}")
            with open(os.path.join(docs_dir, doc), "rb") as f:
                self.assertEqual(f.read(5), b"%PDF-", f"Not a PDF file: {doc}")
            self.assertIn(doc, linked, f"Document is not linked from the page: {doc}")

    def test_css_stylesheet_exists(self):
        """Verify src/styles/styles.css exists and is non-empty."""
        self.assertTrue(os.path.exists(CSS_PATH), "src/styles/styles.css does not exist")
        self.assertGreater(os.path.getsize(CSS_PATH), 100, "src/styles/styles.css is empty or too small")

    def test_all_character_sprites_exist(self):
        """Verify all essential adventure mode character pixel sprites exist."""
        required_sprites = [
            "front.png",
            "back.png",
            "idle.png",
            "jump.png",
            "walk-1.png",
            "walk-2.png",
            "back-walk-1.png",
            "back-walk-2.png",
        ]
        sprites_dir = os.path.join(PUBLIC_DIR, "img", "character-sprites")
        self.assertTrue(os.path.isdir(sprites_dir), "img/character-sprites directory does not exist")

        for sprite in required_sprites:
            sprite_path = os.path.join(sprites_dir, sprite)
            self.assertTrue(os.path.exists(sprite_path), f"Character sprite missing: {sprite}")
            self.assertGreater(os.path.getsize(sprite_path), 0, f"Character sprite is empty: {sprite}")

    def test_adventure_sound_icons_exist(self):
        """Verify all adventure sound toggle icons exist for both light and dark themes."""
        sound_icons = [
            "sound-on-dark.png",
            "sound-on-light.png",
            "sound-off-dark.png",
            "sound-off-light.png",
        ]
        icons_dir = os.path.join(PUBLIC_DIR, "img", "icons")
        self.assertTrue(os.path.isdir(icons_dir), "img/icons directory does not exist")

        for icon in sound_icons:
            icon_path = os.path.join(icons_dir, icon)
            self.assertTrue(os.path.exists(icon_path), f"Sound icon missing: {icon}")
            self.assertGreater(os.path.getsize(icon_path), 0, f"Sound icon is empty: {icon}")

    def test_favicon_set_is_complete(self):
        """Verify the full icon set (ICO frames in multiples of 48 px, SVG, apple-touch-icon, manifest icons) exists and is linked."""
        import json
        import struct

        with open(os.path.join(PUBLIC_DIR, "favicon.ico"), "rb") as f:
            _, kind, count = struct.unpack("<HHH", f.read(6))
            self.assertEqual(kind, 1, "favicon.ico is not an icon file")
            sizes = set()
            for _ in range(count):
                w, h = struct.unpack("<BB", f.read(2))
                f.read(14)
                sizes.add((w or 256, h or 256))
        for size in [(48, 48), (96, 96), (144, 144), (192, 192)]:
            self.assertIn(size, sizes, f"favicon.ico lacks the {size[0]}x{size[1]} frame")

        with open(os.path.join(PUBLIC_DIR, "favicon.svg"), "r", encoding="utf-8") as f:
            self.assertIn("<svg", f.read(), "favicon.svg is not an SVG")

        with open(os.path.join(PUBLIC_DIR, "apple-touch-icon.png"), "rb") as f:
            head = f.read(24)
        self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n", "apple-touch-icon.png is not a PNG")
        self.assertEqual(struct.unpack(">II", head[16:24]), (180, 180), "apple-touch-icon.png must be 180x180")

        with open(os.path.join(PUBLIC_DIR, "site.webmanifest"), "r", encoding="utf-8") as f:
            manifest = json.load(f)
        for icon in manifest["icons"]:
            self.assertTrue(os.path.exists(self._resolve_path("." + icon["src"])), f"Manifest icon missing: {icon['src']}")

        with open(os.path.join(DIST_DIR, "index.html"), "r", encoding="utf-8") as f:
            html = f.read()
        for needle in ['href="/favicon.ico"', 'href="/favicon.svg"', 'href="/apple-touch-icon.png"', 'href="/site.webmanifest"', 'name="theme-color"']:
            self.assertIn(needle, html, f"index.html does not declare {needle}")

    def test_photography_photos_exist(self):
        """Verify that all photography gallery images exist and are non-empty."""
        photo_dir = os.path.join(PUBLIC_DIR, "img", "photography")
        self.assertTrue(os.path.isdir(photo_dir), "img/photography directory does not exist")

        photos = [f for f in os.listdir(photo_dir) if f.lower().endswith((".webp", ".jpg", ".jpeg", ".png"))]
        self.assertGreaterEqual(len(photos), 4, f"Photography directory has too few images: {len(photos)}")

        for photo in photos:
            photo_path = os.path.join(photo_dir, photo)
            self.assertGreater(os.path.getsize(photo_path), 0, f"Photography photo is empty: {photo}")

    def test_experience_and_handicraft_images_exist(self):
        """Verify that experience and handicrafts photo directories exist with valid images (experience photos live in one folder per role)."""
        for sub in ["experience", "handicrafts"]:
            d = os.path.join(PUBLIC_DIR, "img", sub)
            self.assertTrue(os.path.isdir(d), f"img/{sub} directory does not exist")
            files = [
                os.path.join(root, f)
                for root, dirs, names in os.walk(d)
                if os.path.basename(root) != "thumbs" and os.sep + "thumbs" not in root
                for f in names
                if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
            ]
            self.assertGreaterEqual(len(files), 1, f"img/{sub} has no images")
            for f in files:
                self.assertGreater(os.path.getsize(f), 0, f"Image {f} in img/{sub} is empty")

    def test_every_gallery_photo_has_a_matching_thumb(self):
        """Verify each photo shown in a card loads its thumbs/ copy, which mirrors the photo's folder and name."""
        pairs = re.findall(r'src="(/img/[^"]*/thumbs/[^"]+)" data-full-src="(/img/[^"]+)"', self.html)
        self.assertGreater(len(pairs), 5, "Too few gallery photos with thumbs found")
        for thumb, full in pairs:
            full_dir, full_name = full.rsplit("/", 1)
            gallery_root = thumb.split("/thumbs/")[0]
            mirrored = gallery_root + "/thumbs" + full_dir[len(gallery_root):] + "/" + os.path.splitext(full_name)[0] + ".jpg"
            self.assertEqual(thumb, mirrored, f"Thumb does not mirror its photo: {thumb} for {full}")
            self.assertTrue(os.path.exists(self._resolve_path(full)), f"Photo not found: {full}")

    def test_js_referenced_local_assets_exist(self):
        """Verify any asset paths referenced in JS files exist on disk."""
        for js_text in self.js_texts:
            asset_refs = re.findall(r'["\'](/img/[^"\']+)["\']', js_text)
            for ref in asset_refs:
                full_path = self._resolve_path(ref)
                self.assertTrue(os.path.exists(full_path), f"Asset referenced in JS not found on disk: {ref}")
                self.assertGreater(os.path.getsize(full_path), 0, f"Asset referenced in JS is empty: {ref}")

    def test_all_modular_js_files_exist(self):
        """Verify all modular JS architecture files exist and are non-empty."""
        expected_modules = [
            os.path.join("js", "modules", "audio.js"),
            os.path.join("js", "modules", "theme.js"),
            os.path.join("js", "modules", "ui.js"),
            os.path.join("js", "modules", "i18n.js"),
            os.path.join("js", "modules", "lightbox.js"),
            os.path.join("js", "modules", "adventure.js"),
            os.path.join("js", "main.js"),
        ]
        for rel in expected_modules:
            full = os.path.join(PUBLIC_DIR, rel)
            self.assertTrue(os.path.exists(full), f"Modular JS file missing: {rel}")
            self.assertGreater(os.path.getsize(full), 50, f"Modular JS file is too small or empty: {rel}")


if __name__ == "__main__":
    unittest.main()
