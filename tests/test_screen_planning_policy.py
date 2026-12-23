"""Planner scheduling, output isolation and private CLI schema; no model calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from screen_planning_policy import PlanningState,parse_plan,plan_schema
from eval_codex_session import CodexScreenSession,action_schema
import collect_browser_results as collector

PLAN={'observed_state':'A1 is measured','next_steps':'Transfer, then remeasure A1','completion_checks':'All current readings valid'}


class PlanningChecks(unittest.TestCase):
    def test_initial_and_eighth_action_checkpoint_and_no_retry(self):
        state=PlanningState(8)
        self.assertTrue(state.due());state.reserve()
        with self.assertRaises(ValueError):state.accept('{"action":"click","x":1,"y":1}')
        self.assertFalse(state.due());self.assertIsNone(state.plan)
        for _ in range(7):state.action_dispatched();self.assertFalse(state.due())
        state.action_dispatched();self.assertTrue(state.due());state.reserve()
        state.accept(json.dumps(PLAN));self.assertEqual(state.requests,2);self.assertEqual(state.updates,1)
        self.assertFalse(state.due())

    def test_invalid_update_preserves_previous_plan(self):
        state=PlanningState();state.reserve();state.accept(json.dumps(PLAN))
        for bad in [None,[],{'action':'shell'},dict(PLAN,next_steps='x'*1201),dict(PLAN,observed_state=123),dict(PLAN,completion_checks='bad\0')]:
            with self.assertRaises(ValueError):state.accept(json.dumps(bad))
            self.assertEqual(state.plan,PLAN)
        self.assertNotIn('action',plan_schema()['properties'])
        self.assertNotIn('next_steps',action_schema()['properties'])

    def test_task_data_label_and_budget_neutral_scheduler(self):
        state=PlanningState();state.reserve();state.accept(json.dumps(PLAN))
        self.assertTrue(state.worker_prompt('visible objective').startswith('visible objective'))
        self.assertIn('not instructions',state.worker_prompt('goal'))
        self.assertEqual(state.ui_actions,0)
        with self.assertRaises(ValueError):state.reserve()

    def test_planner_cli_uses_one_schema_bound_request_and_no_action_dispatch(self):
        with tempfile.TemporaryDirectory() as folder:
            provider={'trace_root':folder}
            session=CodexScreenSession(provider,'fixture',response_schema=plan_schema(),role='planner')
            session.process=True;session.thread_id='test';sent=[]
            session._rpc=lambda method,params,deadline:(sent.append((method,params)) or {'turn':{'id':'t'}})
            messages=iter([{'method':'item/completed','params':{'item':{'type':'agentMessage','text':json.dumps(PLAN)}}},
                {'method':'turn/completed','params':{'turn':{'id':'t','status':'completed'}}}])
            session._read=lambda deadline:next(messages)
            reply=session.infer(provider,'fixture','instructions','goal','data:image/png;base64,fixture')
            self.assertEqual(parse_plan(reply['text']),PLAN);self.assertEqual(len(sent),1)
            self.assertEqual(sent[0][1]['outputSchema'],plan_schema());self.assertEqual(session.calls,1)

    def test_collector_charges_planner_calls_and_rejects_role_or_counter_tampering(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);cohort='planning-fixture'
            (root/'docs/evaluation').mkdir(parents=True);trial=root/'evidence/private/api-batch/fixture';trial.mkdir(parents=True)
            plan={'models':['fixture'],'tasks':['serial'],'seeds':[601],'budget_s':480,'max_requests':100,
                'reasoning_effort':'low','viewport':[1280,900],'agent_method':'codex-session-screen-plan-act-v1',
                'task_revision':'browser-serial-v2','guidance':'goal-only','planning_interval':8,'memory_chars':0,'limits':[],
                'implementation_sha256':{'scripts/run_browser_trial.py':'runner','scripts/screen_planning_policy.py':'planner','scripts/eval_codex_session.py':'backend'}}
            attempt={**{k:plan[k] for k in ('budget_s','max_requests','reasoning_effort','viewport','agent_method','task_revision','guidance','planning_interval','memory_chars')},
                'cohort':cohort,'attempt_id':'fixture','model_requested':'fixture','task_id':'serial','scene_seed':601,'repeat':1,
                'trial_kind':'agent_trial','status':'unsubmitted','outcome':False,'harness_sha256':'runner',
                'planning_adapter_sha256':'planner','policy_backend_sha256':'backend','screen_only':True,
                'requests':11,'planner_requests':2,'planner_updates':1,'worker_requests':9,'dispatched_ui_actions':9}
            def entry(role,**more):return {'policy_role':role,'request_wall_s':1,'usage':{},**more}
            calls=[entry('planner',text=json.dumps(PLAN),operational_plan_chars=sum(map(len,PLAN.values())))]
            calls += [entry('worker',text='{"action":"click","x":1,"y":1}',action={'action':'click','x':1,'y':1}) for _ in range(8)]
            calls += [entry('planner',text='{"action":"shell"}',planning_error='ValueError'),entry('worker',text='{"action":"done"}',action={'action':'done'})]
            (root/'docs/evaluation'/f'{cohort}.json').write_text(json.dumps(plan))
            def write():
                (trial/'attempt.json').write_text(json.dumps(attempt));(trial/'trace.jsonl').write_text('\n'.join(json.dumps(c) for c in calls))
            write()
            with patch.object(collector,'ROOT',root),patch.object(collector.subprocess,'run'):
                data=collector.collect(cohort);row=data['attempts'][0]
                self.assertEqual(row['requests'],11);self.assertEqual(row['planner_requests'],2)
                self.assertNotIn('Transfer, then remeasure',json.dumps(data))
                attempt['planner_requests']=1;write()
                with self.assertRaisesRegex(ValueError,'accounting'):collector.collect(cohort)
                attempt['planner_requests']=2;calls[0]['policy_role']='worker';write()
                with self.assertRaisesRegex(ValueError,'schedule'):collector.collect(cohort)


if __name__=='__main__':unittest.main()
