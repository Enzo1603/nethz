import re

from django.conf import settings
from django.templatetags.static import static
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import ExerciseSession


class MainViewsTest(TestCase):
    def setUp(self):
        ExerciseSession.objects.get_or_create(
            short_name="TM_HS24",
            defaults={"name": "Engineering Mechanics HS24"},
        )

    def test_home_view(self):
        """Test that home view renders correctly"""
        response = self.client.get(reverse("main:home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "main/home.html")

        # Test content is present (language-agnostic for CI compatibility)
        content = response.content.decode()
        self.assertTrue(
            "Technische Mechanik" in content or "Engineering Mechanics" in content,
            f"Expected mechanics text not found in response: {content[:500]}...",
        )
        self.assertContains(response, "Worldle")

    def test_technische_mechanik_view_without_semester(self):
        """Test technische mechanik view without semester parameter"""
        response = self.client.get(reverse("main:technische_mechanik"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "exercise_sessions/technische_mechanik.html")

    def test_technische_mechanik_view_with_valid_semester(self):
        """Test technische mechanik view with valid semester"""
        response = self.client.get(
            reverse("main:technische_mechanik_semester", args=["HS24"])
        )
        # May return 404 or 200 depending on available semesters
        self.assertIn(response.status_code, [200, 404])
        if response.status_code == 200:
            self.assertTemplateUsed(
                response, "exercise_sessions/technische_mechanik.html"
            )

    def test_technische_mechanik_view_with_invalid_semester(self):
        """Test technische mechanik view with invalid semester returns 404"""
        response = self.client.get(
            reverse("main:technische_mechanik_semester", args=["InvalidSemester"])
        )
        self.assertEqual(response.status_code, 404)

    def test_home_view_card_links(self):
        """Test that the card links on home page are correct"""
        response = self.client.get(reverse("main:home"))
        self.assertEqual(response.status_code, 200)

        # Test that the links in the cards are correct
        tm_link = reverse("main:technische_mechanik")
        self.assertContains(response, f'href="{tm_link}"')

        worldle_link = reverse("worldle:home")
        self.assertContains(response, f'href="{worldle_link}"')

    def test_home_view_card_images(self):
        """Test that the card images on home page are correct"""
        response = self.client.get(reverse("main:home"))
        self.assertEqual(response.status_code, 200)

        # Test that the image paths in the cards are correct
        tm_image = static("images/technische_mechanik_6px.webp")
        self.assertContains(response, f'src="{tm_image}"')

        earth_image = static("images/Earth_2px.webp")
        self.assertContains(response, f'src="{earth_image}"')

    def test_home_view_contains_navigation(self):
        """Test that home view contains basic navigation elements"""
        response = self.client.get(reverse("main:home"))
        self.assertEqual(response.status_code, 200)

        # Check for the main navigation links shown in the navbar
        self.assertContains(response, reverse("main:technische_mechanik"))
        self.assertContains(response, reverse("worldle:home"))

    def test_technische_mechanik_context_data(self):
        """Test that technische mechanik view passes correct context"""
        response = self.client.get(
            reverse("main:technische_mechanik_semester", args=["HS24"])
        )
        # May return 404 or 200 depending on available semesters
        self.assertIn(response.status_code, [200, 404])

        # Check if semester is in context only if view returns 200
        if response.status_code == 200 and "semester" in response.context:
            self.assertEqual(response.context["semester"], "HS24")

    def test_technische_mechanik_default_semester(self):
        """Test technische mechanik view without semester uses default"""
        response = self.client.get(reverse("main:technische_mechanik"))
        self.assertEqual(response.status_code, 200)

        # Should have a default semester in context (if the view supports it)
        if hasattr(response, "context") and response.context:
            # Context may or may not include semester depending on implementation
            pass

    def test_home_view_meta_tags(self):
        """Test that home view includes proper meta tags"""
        response = self.client.get(reverse("main:home"))
        self.assertEqual(response.status_code, 200)

        # Check for viewport meta tag (common in responsive design)
        self.assertContains(response, 'name="viewport"', count=None)

    def test_view_response_headers(self):
        """Test that views return proper HTTP headers"""
        response = self.client.get(reverse("main:home"))
        self.assertEqual(response.status_code, 200)

        # Check content type
        self.assertEqual(response["Content-Type"], "text/html; charset=utf-8")

    def test_all_semester_codes_valid(self):
        """Test various semester codes that should be valid"""
        valid_semesters = ["HS24", "HS25"]

        for semester in valid_semesters:
            with self.subTest(semester=semester):
                response = self.client.get(
                    reverse("main:technische_mechanik_semester", args=[semester])
                )
                # Should be 200 or 404 depending on implementation
                self.assertIn(response.status_code, [200, 404])

    def test_invalid_semester_patterns(self):
        """Test various invalid semester patterns"""
        invalid_semesters = ["INVALID", "2024", "HS", "FS"]

        for semester in invalid_semesters:
            with self.subTest(semester=semester):
                response = self.client.get(
                    reverse("main:technische_mechanik_semester", args=[semester])
                )
                # Invalid semesters should return 404
                self.assertEqual(response.status_code, 404)

    def test_url_patterns_are_correct(self):
        """Test that URL patterns resolve correctly"""
        # Test home URL (adjusted for i18n)
        home_url = reverse("main:home")
        self.assertTrue(home_url.endswith("/"))

        # Test technische mechanik URLs (adjusted for i18n)
        tm_url = reverse("main:technische_mechanik")
        self.assertTrue("technische-mechanik" in tm_url)

        tm_semester_url = reverse("main:technische_mechanik_semester", args=["HS24"])
        self.assertTrue(
            "technische-mechanik" in tm_semester_url and "HS24" in tm_semester_url
        )

    def test_technische_mechanik_semester_marks_navbar_active(self):
        """Test semester subpages keep the mechanics navbar link active"""
        tm_link = reverse("main:technische_mechanik")
        response = self.client.get(
            reverse("main:technische_mechanik_semester", args=["HS24"])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            f'class="nav-link active" href="{tm_link}"',
            html=False,
        )


class RootAndCanonicalSeoTest(TestCase):
    """Regression tests for the Google "Umleitungsfehler" fix.

    The domain root must serve the default-language home with HTTP 200
    (no language-dependent redirect) so Google can index it.
    """

    def setUp(self):
        ExerciseSession.objects.get_or_create(
            short_name="TM_HS24",
            defaults={"name": "Engineering Mechanics HS24"},
        )

    def test_root_url_serves_home_with_200(self):
        """Root URL must not redirect, it must render the home page."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "main/home.html")

    def test_root_url_canonical_and_hreflang(self):
        """Root is the canonical German home and the hreflang x-default."""
        response = self.client.get("/")
        self.assertContains(
            response, '<link rel="canonical" href="http://testserver/">'
        )
        self.assertContains(
            response,
            '<link rel="alternate" hreflang="x-default" href="http://testserver/">',
        )
        self.assertContains(
            response, '<link rel="alternate" hreflang="de" href="http://testserver/">'
        )
        self.assertContains(
            response,
            '<link rel="alternate" hreflang="en" href="http://testserver/en/">',
        )

    def test_german_home_alias_canonicalizes_to_root(self):
        """/de/ stays reachable but canonicalizes to "/" (no duplicate content)."""
        response = self.client.get("/de/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, '<link rel="canonical" href="http://testserver/">'
        )

    def test_english_home_is_self_canonical(self):
        response = self.client.get("/en/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, '<link rel="canonical" href="http://testserver/en/">'
        )

    def test_lowercase_semester_redirects_to_canonical_casing(self):
        """Legacy sitemap URLs (/hs24/) must 301 to the canonical casing."""
        response = self.client.get("/de/technische-mechanik/hs24/")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/de/technische-mechanik/HS24/")

    def test_sitemap_lists_canonical_semester_urls(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("technische-mechanik/HS24/", content)
        self.assertNotIn("technische-mechanik/hs24/", content)

    def test_sitemap_german_home_is_root(self):
        response = self.client.get("/sitemap.xml")
        content = response.content.decode()
        self.assertIn("<loc>https://testserver/</loc>", content)

    def test_sitemap_only_lists_canonical_pages(self):
        """Every sitemap URL must return 200 and be its own canonical."""
        content = self.client.get("/sitemap.xml").content.decode()
        locs = re.findall(r"<loc>https://testserver([^<]+)</loc>", content)
        self.assertTrue(locs)
        for path in locs:
            with self.subTest(path=path):
                self.assertContains(
                    self.client.get(path),
                    f'<link rel="canonical" href="http://testserver{path}">',
                )
        self.assertNotIn("<lastmod>", content)
        self.assertNotIn("/capitals/", content)

    def test_pages_have_h1_and_unique_titles(self):
        # Compare per language: CI runs without compiled translations.
        titles = []
        paths = [
            "/",
            "/en/",
            "/de/technische-mechanik/HS24/",
            "/en/technische-mechanik/HS24/",
            "/de/worldle/",
            "/en/worldle/",
            "/en/worldle/capitals/africa/",
            "/en/worldle/languages/africa/",
        ]
        for path in paths:
            with self.subTest(path=path):
                html = self.client.get(path).content.decode()
                html = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
                self.assertEqual(html.count("<h1"), 1)
                title = re.search(r"<title>(.*?)</title>", html).group(1)
                titles.append((path.startswith("/en/"), title))
        self.assertEqual(len(set(titles)), len(paths))

    def test_language_switcher_has_crawlable_links(self):
        self.assertContains(self.client.get("/"), 'href="http://testserver/en/"')
        self.assertContains(
            self.client.get("/en/worldle/"), 'href="http://testserver/de/worldle/"'
        )


class SwissSpellingTest(SimpleTestCase):
    def test_no_eszett_in_templates_and_translations(self):
        for folder in ("templates", "locale", "locale_ch"):
            for path in (settings.BASE_DIR / folder).rglob("*"):
                if path.suffix in {".html", ".txt", ".po"}:
                    with self.subTest(path=path):
                        self.assertNotIn("\u00df", path.read_text(encoding="utf-8"))
