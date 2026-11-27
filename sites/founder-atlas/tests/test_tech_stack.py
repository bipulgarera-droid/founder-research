import json
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tech_stack import attach_tech_stack

class TechEvidenceTests(unittest.TestCase):
    def attach(self, digest):
        payload = {'businesses': [{'sources': [{'url': 'https://youtube.com/watch?v=sample', 'video_id': 'sample', 'content_sha256': 'original'}], 'search_text': 'Business'}], 'videos': [{'id': 'sample', 'status': 'retrieved'}], 'coverage': {}}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'tech-stack-video-a.json').write_text(json.dumps({'records': [{'video_id': 'sample', 'transcript_sha256': digest, 'tools': [{'name': 'React', 'role': 'frontend', 'status': 'used'}, {'name': 'Vue', 'role': 'frontend', 'status': 'former'}, {'name': 'AWS', 'role': 'hosting', 'status': 'planned'}]}]}))
            attach_tech_stack(payload, root)
        return payload

    def test_former_and_planned_tools_are_not_usage_filter_values(self):
        result = self.attach('original')
        self.assertEqual(result['businesses'][0]['stack_names'], ['React'])
        self.assertEqual(len(result['businesses'][0]['tech_stack']), 3)

    def test_stale_review_cannot_supply_business_or_video_technology(self):
        result = self.attach('changed')
        self.assertEqual(result['businesses'][0]['tech_stack'], [])
        self.assertEqual(result['videos'][0]['tech_stack'], [])
        self.assertEqual(result['coverage']['stack_video_sources_reviewed'], 0)
