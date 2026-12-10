import json,tempfile,unittest
from pathlib import Path
import codex_eval as E

class RunnerTests(unittest.TestCase):
    def test_instruction_ablation(self):
        self.assertEqual(E.instructions('A'),'')
        self.assertEqual(E.instructions('E'),E.FPE_RULE)
        self.assertEqual(E.instructions('F'),E.instructions('C')+'\n'+E.instructions('E'))
        self.assertNotIn(E.FPE_RULE.strip(),E.instructions('C'))
    def test_schedule(self):
        tasks=E.task_names('screening');self.assertEqual(len(tasks),12)
        a=E.cells(tasks,E.ARMS,range(1,4),41)
        self.assertEqual(len(a),144);self.assertEqual(len(set(a)),144)
        self.assertEqual(a,E.cells(tasks,E.ARMS,range(1,4),41))
    def test_codex_config(self):
        cmd=E.command('codex','test-model','medium','task',E.instructions('F'))
        self.assertEqual(cmd[0:2],['codex','exec']);self.assertIn('--ephemeral',cmd)
        self.assertIn('sandbox_workspace_write.network_access=false',cmd)
        self.assertNotIn(E.instructions('F'),cmd);self.assertEqual(cmd[-1],'task')
    def test_claude_config(self):
        a=E.command('claude','test-model','medium','task','')
        f=E.command('claude','test-model','medium','task',E.instructions('F'))
        self.assertNotIn('--append-system-prompt',a);self.assertIn(E.instructions('F'),f)
        self.assertIn('--strict-mcp-config',f);self.assertIn('--no-session-persistence',f)
    def test_result_validation(self):
        c='\n'.join(map(json.dumps,[{'type':'item.completed','item':{'type':'agent_message','text':'done'}},{'type':'turn.completed','usage':{'input_tokens':2,'output_tokens':1}}]))
        self.assertEqual(E.parse_trace(c,0)['errors'],[])
        self.assertTrue(E.parse_trace(c,1)['errors']);self.assertTrue(E.parse_trace('',0)['errors'])
        a=json.dumps({'type':'result','subtype':'success','is_error':False,'result':'done','usage':{},'total_cost_usd':0.01})
        self.assertEqual(E.parse_trace(a,0,'claude')['reported_cost_usd'],0.01)
        self.assertTrue(E.parse_trace(a.replace('success','error_max_turns'),0,'claude')['errors'])
    def test_clean_environment(self):
        with tempfile.TemporaryDirectory() as d:
            env=E.clean_env(Path(d))
            self.assertNotIn('ANTHROPIC_API_KEY',env);self.assertNotIn('OPENAI_API_KEY',env)
            self.assertEqual(env['CODEX_HOME'],str(Path(d)/'codex'))
            self.assertEqual(env['CLAUDE_CONFIG_DIR'],str(Path(d)/'claude'))
    def test_mixed_results_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            for i,host in enumerate(('codex','claude')):
                p=Path(d)/str(i);p.mkdir();(p/'result.json').write_text(json.dumps({'host':host,'model':'m','effort':'medium'}))
            with self.assertRaises(ValueError): E.report(Path(d))

if __name__=='__main__': unittest.main()
