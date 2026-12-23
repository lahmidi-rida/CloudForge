import unittest
from unittest.mock import patch
import containers

class Lifecycle(unittest.TestCase):
    def test_ownership(self):
        with patch('containers.docker',return_value='[{"Config":{"Labels":{}},"Id":"abc"}]'):
            with self.assertRaises(RuntimeError):
                containers.owned({'owner':'lab'},{'id':'abc'})

    def test_failed_release_preserves_previous(self):
        data={'owner':'lab','releases':[{'port':8811,'id':'old'}]}
        with patch('containers.docker',return_value='new') as docker,patch('containers.healthy',side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                containers.deploy(data)
            docker.assert_called_with('stop','new')
        self.assertEqual(len(data['releases']),1)

    def test_rollback(self):
        data={'releases':[{'id':'first'},{'id':'second'}]}
        with patch('containers.owned',side_effect=['first','second']),patch('containers.docker') as docker,patch('containers.healthy'),patch('containers.save'):
            containers.rollback(data)
            docker.assert_called_with('stop','second')
        self.assertEqual(data['releases'][-1]['id'],'first')
