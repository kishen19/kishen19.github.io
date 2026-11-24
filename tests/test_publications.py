"""Dependency-free checks for publication chronology, metadata, and status rendering."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import cv_groups, cv_publications, data, ordered_publications, publication, website_groups


class PublicationTests(unittest.TestCase):
    def test_cv_uses_version_dates_independently_of_homepage_order(self):
        papers = data("publications.json")
        groups = cv_groups(papers)
        self.assertEqual(list(groups), ["Forthcoming Papers", "Publications", "Preprints"])
        self.assertEqual({p["id"] for group in groups.values() for p in group},
                         {p["id"] for p in papers if p.get("cv", True)})
        self.assertEqual([p["id"] for p in groups["Preprints"]],
                         ["batch-dynamic-coreness", "chamfer-linkage", "parallel-hac-low-dimensions"])
        self.assertNotIn("Under Submission", cv_publications(groups["Preprints"]))
        expected = [p["id"] for p in groups["Publications"]]
        self.assertLess(expected.index("golden-barrier-journal"), expected.index("golden-barrier"))
        # The website's manual order and citation year can both disagree with appearance order.
        entries = [{"title": title, "category": "conference", "year": year, "order": order, "cv_date": month}
                   for title, year, order, month in [("A", 2027, 20, "2026-03"), ("B", 2026, 1, "2026-08")]]
        self.assertEqual([p["title"] for p in cv_groups(entries)["Publications"]], ["B", "A"])

    def test_unposted_first_then_year_then_manual_order(self):
        entries = [
            {"id": "older-preprint", "category": "under_submission", "year": 2025, "order": 1},
            {"id": "accepted", "category": "conference", "year": 2027, "order": 50},
            {"id": "newer-preprint", "category": "under_submission", "year": 2026, "order": 30},
            {"id": "same-year-journal", "category": "journal", "year": 2026, "order": 20},
            {"id": "unposted", "category": "under_submission", "order": 999},
        ]
        self.assertEqual([p["id"] for p in ordered_publications(entries)], [
            "unposted", "accepted", "newer-preprint", "same-year-journal", "older-preprint"
        ])

    def test_preprint_omits_submission_badge_and_year(self):
        pub = next(p for p in data("publications.json") if p["id"] == "parallel-hac-low-dimensions")
        rendered = publication(pub, 1)
        self.assertEqual(pub["status"], "under_submission")
        self.assertNotIn("Under Submission", rendered)
        self.assertNotIn('class="pub-year"', rendered)
        self.assertIn('arXiv', rendered)

    def test_website_groups_preprints_by_venue_status_not_artifact_links(self):
        groups = website_groups(data("publications.json"))
        self.assertEqual(list(groups), ["Conference and journal papers", "Preprints"])
        self.assertEqual(groups["Preprints"][0]["id"], "batch-dynamic-coreness")
        for pub in groups["Preprints"]:
            self.assertNotIn('class="pub-year"', publication(pub))
        accepted = next(p for p in groups["Conference and journal papers"] if p["id"] == "low-outdegree")
        self.assertIn('class="pub-year">2027</span>', publication(accepted))
        self.assertIn('arXiv', publication(accepted))

    def test_acceptance_updates_and_new_journal(self):
        pubs = {p["id"]: p for p in data("publications.json")}
        for identifier in ("ultrakmeans", "ef1"):
            pub = pubs[identifier]
            self.assertEqual(pub["category"], "conference")
            self.assertEqual(pub["status"], "to_appear")
            self.assertIn('class="pub-status">to appear</span>', publication(pub, 1))
        self.assertEqual(pubs["ultrakmeans"]["year"], 2027)
        self.assertEqual(pubs["ultrakmeans"]["venue"], "PPoPP")
        self.assertNotIn('<a ', publication(pubs["ultrakmeans"], 1))
        self.assertEqual(pubs["mv-ivf"]["venue"], "VecDB")
        journal = pubs["set-cover-exponential-clocks"]
        self.assertEqual(journal["category"], "journal")
        self.assertEqual(journal["year"], 2027)
        self.assertEqual(journal["links"][0]["url"], 'https://doi.org/10.1016/j.orl.2026.107553')

    def test_award_and_undated_submission_remain_supported(self):
        award = next(p for p in data("publications.json") if p["id"] == "ufo-trees")
        self.assertIn('class="pub-award">Best Paper Nominee</p>', publication(award, 1))
        draft = {"id": "draft", "category": "under_submission", "title": "Draft", "authors": ["Kishen N Gowda"], "venue": "Under Submission", "links": []}
        rendered = publication(draft, 1)
        self.assertNotIn('class="pub-year"', rendered)
        self.assertNotIn('href="#"', rendered)

    def test_cv_journals_use_venue_without_a_type_prefix(self):
        for pub in data("publications.json"):
            if pub["category"] != "journal":
                continue
            with self.subTest(publication=pub["id"]):
                rendered = cv_publications([pub])
                self.assertNotIn("Journal:", rendered)
                self.assertIn(f'{pub["venue"]} {pub["year"]}', rendered)


if __name__ == "__main__":
    unittest.main()
