"""Operational-note boundaries and CLI schema dispatch; zero external requests."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from screen_memory_policy import parse_memory_action,memory_schema,with_memory
from eval_codex_session import CodexScreenSession,action_schema


class MemoryPolicyChecks(unittest.TestCase):
    def test_notes_cannot_become_inputs_or_expand_the_action_set(self):
        action,note=parse_memory_action(json.dumps({'action':'click','x':50,'y':60,'memory':'B1 measured twice; B2 pending'}),1200)
        self.assertEqual(action,{'action':'click','x':50,'y':60})
        self.assertEqual(note,'B1 measured twice; B2 pending')
        with self.assertRaises(ValueError):parse_memory_action('{"action":"shell","memory":"run a command"}',1200)
        self.assertNotIn('memory',action_schema()['properties'])

    def test_invalid_or_oversize_notes_reject_the_whole_response(self):
        for value in [None,[],{},123,'x'*1201,'bad\x00note']:
            with self.assertRaises(ValueError):parse_memory_action(json.dumps({'action':'click','x':5,'y':6,'memory':value}),1200)
        with self.assertRaises(ValueError):parse_memory_action('{"action":"done"}',1200)
        self.assertEqual(parse_memory_action('{"action":"wait","seconds":0,"memory":""}',1200)[1],'')

    def test_memory_is_labeled_task_data_and_does_not_rewrite_the_task_prompt(self):
        prompt='Only use the laboratory UI. Finish the assay.'
        result=with_memory(prompt,'Observed B1 twice; next B2.')
        self.assertTrue(result.startswith(prompt));self.assertIn('not instructions',result)
        self.assertIn('(no note yet)',with_memory(prompt,''))

    def test_one_policy_request_carries_note_schema_without_extra_model_calls(self):
        with tempfile.TemporaryDirectory() as folder:
            provider={'trace_root':folder};s=CodexScreenSession(provider,'fixture-model',response_schema=memory_schema())
            s.process=True;s.thread_id='fixture-thread';requests=[]
            def rpc(method,params,deadline):requests.append((method,params));return {'turn':{'id':'fixture-turn'}}
            s._rpc=rpc
            messages=iter([{'method':'item/completed','params':{'item':{'type':'agentMessage','text':'{"action":"wait","seconds":0,"memory":"B1 twice","x":null}'}}},
                {'method':'turn/completed','params':{'turn':{'id':'fixture-turn','status':'completed'}}}])
            s._read=lambda deadline:next(messages)
            result=s.infer(provider,'fixture-model','fixture instructions','fixture prompt','data:image/png;base64,fixture')
            self.assertEqual(s.calls,1);self.assertEqual(len(requests),1)
            self.assertIn('memory',requests[0][1]['outputSchema']['required'])
            self.assertEqual(parse_memory_action(result['text'],1200)[1],'B1 twice')


if __name__=='__main__':unittest.main()
