"""Dependency-free checks for publication chronology, metadata, and status rendering."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import cv_citation, cv_publications, data, ordered_publications, publication, render_publications


class PublicationTests(unittest.TestCase):
    def test_cv_uses_one_publication_list_in_the_same_order_as_the_homepage(self):
        papers = data("publications.json")
        rendered = cv_publications(papers)
        self.assertEqual(rendered.count(r"\begin{enumerate}"), 1)
        self.assertIn(r"\makerubrichead{Publications}", rendered)
        expected = [cv_citation(pub)[0] for pub in ordered_publications(papers) if pub.get("cv", True)]
        self.assertEqual([line for line in rendered.splitlines() if line.startswith(r"\item ")], expected)
        self.assertNotIn("Under Submission", rendered)

    def test_first_online_date_overrides_venue_year_and_cv_month(self):
        entries = [
            {"id": "older-preprint", "category": "preprint", "online_date": "2025-07-12", "year": 2025},
            {"id": "accepted", "category": "conference", "online_date": "2026-02-01", "year": 2027, "status": "to_appear"},
            {"id": "newer-preprint", "category": "preprint", "online_date": "2026-12-01", "year": 2026},
            {"id": "journal", "category": "journal", "online_date": "2026-10-23", "cv_date": "2027-03", "year": 2027},
            {"id": "unposted", "category": "conference", "cv_date": "2027-03", "year": 2027, "status": "to_appear"},
        ]
        self.assertEqual([p["id"] for p in ordered_publications(entries)], [
            "newer-preprint", "journal", "accepted", "older-preprint", "unposted"
        ])

    def test_arxiv_preprint_omits_year_and_submission_badge(self):
        pub = next(p for p in data("publications.json") if p["id"] == "parallel-hac-low-dimensions")
        rendered = publication(pub)
        self.assertEqual(pub["status"], "under_submission")
        self.assertNotIn("Under Submission", rendered)
        self.assertNotIn('class="pub-year"', rendered)
        self.assertIn('arXiv', rendered)

    def test_paper_keeps_preprint_metadata_in_the_complete_list(self):
        colpipnn = next(p for p in data("publications.json") if p["id"] == "colpipnn")
        url = "https://arxiv.org/abs/2612.02602v1"
        self.assertIn('aria-hidden="true"></span>Preprint</span>', publication(colpipnn))
        self.assertIn(f'href="{url}"', publication(colpipnn))
        self.assertIn('>arXiv</a>', publication(colpipnn))
        cv_entry = cv_publications([colpipnn])
        self.assertIn(r"\emph{arXiv}", cv_entry)
        self.assertIn(r"\href{" + url + "}", cv_entry)
        accepted = next(p for p in data("publications.json") if p["id"] == "low-outdegree")
        self.assertIn('class="pub-year">2027</span>', publication(accepted))
        self.assertIn('arXiv', publication(accepted))

    def test_selection_ranks_do_not_duplicate_or_reorder_the_static_list(self):
        papers = ordered_publications()
        newest, oldest = papers[0]["id"], papers[-1]["id"]
        rendered = render_publications(papers, [oldest, newest])
        first = f'id="{newest}" data-selected-order="2"'
        last = f'id="{oldest}" data-selected-order="1"'
        self.assertEqual(rendered.count(first), 1)
        self.assertEqual(rendered.count(last), 1)
        self.assertLess(rendered.index(first), rendered.index(last))
        for selection in ([newest, newest], ["unknown"]):
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                render_publications(papers, selection)

    def test_acceptance_updates_and_new_journal(self):
        pubs = {p["id"]: p for p in data("publications.json")}
        for identifier in ("ultrakmeans", "low-outdegree", "ef1"):
            pub = pubs[identifier]
            self.assertEqual(pub["category"], "conference")
            self.assertEqual(pub["status"], "to_appear")
            self.assertNotIn("to appear", publication(pub))
            self.assertNotIn("to appear", cv_publications([pub]))
        self.assertEqual(pubs["ultrakmeans"]["year"], 2027)
        self.assertEqual(pubs["ultrakmeans"]["venue"], "PPoPP")
        self.assertNotIn('<a ', publication(pubs["ultrakmeans"]))
        self.assertEqual(pubs["mv-ivf"]["venue"], "VecDB")
        journal = pubs["set-cover-exponential-clocks"]
        self.assertEqual(journal["category"], "journal")
        self.assertEqual(journal["year"], 2027)
        self.assertEqual(journal["links"][0]["url"], 'https://doi.org/10.1016/j.orl.2026.107553')

    def test_award_and_undated_submission_remain_supported(self):
        award = next(p for p in data("publications.json") if p["id"] == "ufo-trees")
        self.assertIn('class="pub-award">Best Paper Nominee</p>', publication(award))
        draft = {"id": "draft", "category": "under_submission", "title": "Draft", "authors": ["Kishen N Gowda"], "venue": "Under Submission", "links": []}
        rendered = publication(draft)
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
