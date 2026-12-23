from __future__ import annotations

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import translation

from lib.seo_utils import localized_path
from main.models import ExerciseSession


class I18nSitemap(Sitemap):
    """
    Minimal i18n-aware Sitemap base.

    Key points:
    - Do NOT override internal URL generation hooks like `_urls()`.
      Django's sitemap view expects each Sitemap to yield relative locations,
      and it renders proper XML (<urlset>, <url>, <loc>, etc.).
    - We instead override `get_urls()` to emit one entry per configured language.
      This uses Django's public API and produces valid XML output via the
      built-in `django.contrib.sitemaps.views.sitemap` view.
    """

    protocol = "https"

    def get_urls(self, page=1, site=None, protocol=None):
        """
        Return URL dicts for all languages.

        We temporarily activate each language to make `reverse()` (within `location()`)
        produce language-prefixed URLs under `i18n_patterns`.
        """
        urls: list[dict] = []

        # Respect protocol passed in by the sitemap view, otherwise fall back.
        protocol = protocol or self.protocol

        with translation.override(None):
            for lang_code, _lang_name in getattr(settings, "LANGUAGES", ()):
                with translation.override(lang_code):
                    # Important: call super().get_urls so Django builds absolute <loc>
                    # and includes lastmod/changefreq/priority correctly.
                    urls.extend(
                        super().get_urls(page=page, site=site, protocol=protocol)
                    )

        return urls


class StaticViewSitemap(I18nSitemap):
    """
    Sitemap for static pages in both languages.

    Deliberately not listed:
    - "main:technische_mechanik": canonicalizes to the latest semester page.
    - Worldle region pages: near-identical quiz pages with a random country.

    There is no lastmod because we don't track changes. A made-up "now" teaches
    Google to ignore it.
    """

    priority = 0.8
    changefreq = "weekly"

    def items(self) -> list[str]:
        return [
            "main:home",
            "worldle:home",
            "worldle:leaderboards",
        ]

    def location(self, item: str) -> str:
        # Use the same canonical paths as the page <link rel="canonical"> tags:
        # the German (default language) home lives at "/" (see lib.seo_utils).
        return localized_path(item, lang_code=translation.get_language())


class TechnischeMechanikSitemap(I18nSitemap):
    """Sitemap for Engineering Mechanics semester pages in both languages."""

    priority = 0.7
    changefreq = "weekly"

    def items(self) -> list[str]:
        tm_sessions = ExerciseSession.objects.filter(
            short_name__startswith="TM_"
        ).values_list("short_name", flat=True)

        # "TM_HS24" -> "HS24" (keep the canonical casing used by the URLs)
        semesters = sorted([s.replace("TM_", "") for s in tm_sessions])
        return semesters

    def location(self, item: str) -> str:
        return reverse("main:technische_mechanik_semester", args=[item])
