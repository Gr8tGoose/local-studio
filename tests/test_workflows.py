"""Check the graphs sent to ComfyUI without loading models or starting a GPU."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('local_studio', ROOT / 'server.py')
studio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        shared = Path(self.temp.name)
        checkpoint = shared / 'models' / 'checkpoints'
        checkpoint.mkdir(parents=True)
        (checkpoint / studio.VIDEO).touch()
        patcher = patch.object(studio, 'SH', shared)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_text_to_image(self):
        graph = studio.workflow({'mode': 'image', 'prompt': 'mountains', 'negative': 'blur', 'size': '512x384', 'steps': 16, 'seed': '42'})
        self.assertEqual(graph['2']['inputs']['text'], 'mountains')
        self.assertEqual(graph['3']['inputs']['text'], 'blur')
        self.assertEqual((graph['4']['inputs']['width'], graph['4']['inputs']['height']), (512, 384))
        self.assertEqual(graph['5']['inputs']['seed'], 42)
        self.assertEqual(graph['7']['class_type'], 'SaveImage')
        self.assertNotIn('16', graph)

    def test_animate_uploaded_image(self):
        graph = studio.workflow({'mode': 'animate', 'upload': 'sample.png', 'frames': 8, 'steps': 8})
        self.assertEqual(graph['8']['inputs']['image'], 'sample.png')
        self.assertEqual(graph['11']['inputs']['init_image'], ['8', 0])
        self.assertEqual(graph['11']['inputs']['video_frames'], 8)
        self.assertEqual(graph['16']['class_type'], 'SaveVideo')
        self.assertEqual(graph['16']['inputs']['format'], 'mp4')

    def test_text_to_video_connects_generated_still(self):
        graph = studio.workflow({'mode': 'textvideo', 'prompt': 'lake', 'frames': 14, 'steps': 8})
        self.assertEqual(graph['11']['inputs']['init_image'], ['6', 0])
        self.assertEqual(graph['11']['inputs']['video_frames'], 14)
        self.assertEqual(graph['16']['inputs']['video'], ['15', 0])

    def test_missing_video_model_has_actionable_error(self):
        (studio.SH / 'models' / 'checkpoints' / studio.VIDEO).unlink()
        with self.assertRaisesRegex(ValueError, 'video model is not installed'):
            studio.workflow({'mode': 'textvideo', 'prompt': 'lake'})

    def test_animate_requires_an_image(self):
        with self.assertRaisesRegex(ValueError, 'Choose an image'):
            studio.workflow({'mode': 'animate'})


if __name__ == '__main__':
    unittest.main()
