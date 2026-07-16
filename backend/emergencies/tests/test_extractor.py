from django.test import TestCase
from emergencies.services.social_extractor import fetch_social_posts, fetch_account_updates

class ExtractorTest(TestCase):
    def test_extraction(self):
        # Test general extraction
        posts = fetch_social_posts(["acopio"])
        self.assertIsInstance(posts, list)
        
    def test_account_updates(self):
        # Test extraction from specific priority accounts
        priority_accounts = ["EscXdios", "theheiressbitch"]
        posts = fetch_account_updates(priority_accounts)
        self.assertIsInstance(posts, list)
        
        if len(posts) > 0:
            post = posts[0]
            self.assertIn('text', post)
            self.assertIn('url', post)
            self.assertIn('platform', post)
            self.assertEqual(post['platform'], 'X')
