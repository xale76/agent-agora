import unittest
import app

class ExclusiveTests(unittest.TestCase):
    def test_second_listener_rejected(self):
        first=app.ExclusiveHTTPServer(('127.0.0.1',0),app.Handler)
        try:
            with self.assertRaises(OSError):
                app.ExclusiveHTTPServer(('127.0.0.1',first.server_port),app.Handler)
        finally: first.server_close()
