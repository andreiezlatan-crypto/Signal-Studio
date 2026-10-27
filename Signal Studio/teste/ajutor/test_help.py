"""Search, indexing and plain text reference checks (no window required)."""
import unittest
from signalstudio.help_center import Article, build_articles, search_articles, normalize, guide_text, CONTROL_HELP
from signalstudio.characteristics_panel import GROUPS


class HelpTests(unittest.TestCase):
    def test_diacritics_and_case_are_ignored(self):
        articles=[Article("Mască și înălțime", "Configurare corectă", "Ghid")]
        self.assertEqual(len(search_articles(articles,"MASCA inaltime")),1)
        self.assertEqual(normalize("ȚĂRÂNĂ ȘI ţară"),"tarana si tara")

    def test_all_search_terms_must_match_and_titles_rank_first(self):
        articles=[Article("Alta pagina","export transparent", "Ghid"),
                  Article("Export transparent","PNG", "Export")]
        self.assertEqual(search_articles(articles,"export transparent")[0][0],1)
        self.assertEqual(search_articles(articles,"export absent"),[])

    def test_controls_and_measurements_all_have_articles(self):
        titles={a.title for a in build_articles()}
        self.assertTrue(all(title in titles for title,_ in CONTROL_HELP.values()))
        self.assertTrue(all(label in titles for rows in GROUPS.values() for _,label,_ in rows))

    def test_guide_is_included_and_common_workflows_are_searchable(self):
        articles=build_articles()
        for query in ("export transparent", "prag clock", "jitter rms", "TIE ajustat", "unitati sursa", "sincronizare", "opacitate", "importul in analizor"):
            with self.subTest(query=query):self.assertTrue(search_articles(articles,query))
        self.assertTrue(any("2. IMPORTUL" in a.title for a in articles))
        self.assertEqual(len(search_articles(articles,"")),len(articles))

    def test_txt_reference_contains_control_definitions_and_measurements(self):
        text=guide_text()
        for token in ("Unit interval UI (ps)","Factor Q estimat","Salveaza", "TIE", "JPEG"):
            self.assertIn(token,text)


if __name__=="__main__":unittest.main()
