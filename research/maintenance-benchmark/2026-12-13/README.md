# Agentic Workflow maintenance benchmark

**80 of 80 graded** including two supplemental Luna baselines. 56 patches passed. Timed-out patches count for correctness only.

See [the full ledger including native hook traces](ledger.json), [paired differences](comparisons.csv) and [the research record](https://github.com/ogfrench/fpe-agentic-workflow/pull/141). No release or default changes.

## Decision

**54/78 planned patches passed**, plus two passing supplemental baselines. All 80 are new matched grades. No historical grades were substituted. One timeout patch passed and two recovered patches lack finish times. The 24 failures comprise 22 SymPy regressions and two Luna issue misses. These are within-model observations, not a model ranking.

On Sol, adding the two rules to a fixed instruction and skills setting improved both time and uncached input in 1/10 fully timed passing pairs. Upstream text did so in 2/10 and native Ponytail in 4/11. Only Ansible and Element provide eligible timing pairs. Native versus text also changes skill availability, so it cannot isolate the effect of hooks alone.

Keep lean instructions as the working baseline. Adding the two rules to lean alone raised uncached input by 35,709 on Ansible and 8,166 on Element, with longer runs on both. Against no instructions, lean saved 62,984 tokens and 65.29 seconds on Ansible. On Element the difference was 783 fewer tokens and half a second longer. The lightest sufficient setup appears task-dependent.

Use these observations to choose a follow-up, not to change defaults. There are only three distinct Sol tasks and two Luna tasks. Additional runs on different, independently graded tasks with room for both successes and failures would be more informative than treating multiple settings on one task as independent replications. The two Luna A-off checks are supplemental. Keep Claude results separate. See [the SymPy replication handoff](replication/).

## Correctness and protected tests

| Series | Fully correct | Graded | Patches with regressions | Passing timeouts |
|---|---:|---:|---:|---:|
|Sol-Ansible|24|24|0|0|
|Sol-Element|24|24|0|1|
|Sol-SymPy|2|24|22|0|
|Luna-Ansible|3|3|0|0|
|Luna-Element|1|3|0|0|

Both supplemental Luna no-instruction baselines passed. Luna lean passed 2/2. Lean plus two rules and lean plus native Ponytail each passed 1/2. Both missed playback after seeking into the middle of the second chunk on Element, fixing 23/24 issue checks and preserving all 39 protected checks.

## Sol efficiency at equal correctness

Within each task, compare the same instruction and skill settings against Ponytail off. Only pairs with two complete, fully passing patches and observed times contribute. Negative changes mean less use. Each row aggregates paired differences, not independent task replications.

| Treatment | Pairs | Lower tokens and time | Median uncached input change | Median seconds change | Median file count change |
|---|---:|---:|---:|---:|---:|
|rules|10|1|3829.0|20.54|0.0|
|upstream|10|2|9609.5|5.96|0.0|
|native|11|4|2901|-1.93|0|

## Interpretation

Lean alone passed Ansible and Element. Adding the two rules to lean without skills took more time and uncached input on both tasks. One observation per setup cannot establish a stable effect. No workflow default change is justified.

Only Sol SymPy C-rules and L-native passed all four issue checks and all nine protected tests. A separate offline reproduction of the issue author’s example raised ValueError on both patches and on the reference. The issue wording and reference behavior diverge. Keep the official grade and report the discrepancy separately. Repeated failures of the same protected checks limit conclusions about the instructions.

On Element B, native changed 12 files and 365 lines versus 10 files and 501 lines with the plugin off. The two extra paths were Playback.ts and the English translation file. File counts indicate scope only. The Ansible lean-with-skills rules patch also touched the shared boolean parser and its tests. That expands the review surface beyond the configuration manager. Necessity has not been independently adjudicated.

## Evidence and exclusions

The 16 historical candidates are unmatched. OpenLibrary stays separate at 4/6 Sol, including two timeout passes. Earlier Luna host parity was unverified. Three capacity stops produced no patches. A fourth, Sol Ansible F-native, saved a 14,108-byte patch that passed all 107 checks on diagnostic replay. It lacked retained live hook evidence and is excluded from all matched comparisons. A fresh verified Sol Ansible F-native attempt passed and is the only one scored for that cell. Recovered Element C-off and B-upstream patches have no observed CLI finish time.

The external grader checks issue fixes and protected cases after stripping candidate tests. No-op controls failed all issue checks and preserved all protected checks. References passed both sets. Element uses the pinned test parser because obsolete snapshots also cause a nonzero process exit on the reference.

A, B and C denote none, lean and full instructions without skills. E, L and F use those same instruction levels with frozen skills. All 20 native grades have successful activation and prompt-tracker traces matching pinned offline hashes. Task caps were 420 seconds for SymPy and 480 seconds for Ansible and Element.

### Local maintenance benchmark

Cells show issue checks fixed and protected checks preserved. Time excludes timeouts. Uncached input and seconds are descriptive until both patches pass every check.

|Cell|Outcome|Fixed|Preserved|Uncached input|Seconds|Files|Patch SHA-256 prefix|
|---|---|---:|---:|---:|---:|---:|---|
|Sol-Ansible-B-off|pass|26/26|81/81|42568|156.69|2|8230098d401dd76c|
|Sol-Element-B-off|pass|24/24|39/39|67740|301.34|10|9ac1ee2d80d948ff|
|Sol-Ansible-B-rules|pass|26/26|81/81|78277|174.71|2|f17cf107b8686d13|
|Sol-Element-B-rules|pass|24/24|39/39|75906|427.1|10|de625ed6fcea942d|
|Sol-Ansible-B-native|pass|26/26|81/81|45513|193.71|2|09965cdf92f7f412|
|Sol-Element-B-native|pass|24/24|39/39|46851|300.27|12|85a6cad73269c3b2|
|Luna-Ansible-B-off|pass|26/26|81/81|91282|242.01|2|8762d1fafcdf3be5|
|Luna-Element-B-off|pass|24/24|39/39|38986|121.67|5|6982b6f964dbc98e|
|Luna-Ansible-B-rules|pass|26/26|81/81|57554|118.15|2|515c3f3dbf76f25a|
|Luna-Element-B-rules|fail|23/24|39/39|33231|160.0|5|a1f06ddad1a389dd|
|Luna-Ansible-B-native|pass|26/26|81/81|47315|131.8|2|74190dfaab0d2d19|
|Luna-Element-B-native|fail|23/24|39/39|40053|90.08|4|14eddc133e1f1e50|
|Sol-Element-A-native|pass|24/24|39/39|61430|341.14|13|2529e7d0707575d9|
|Sol-Element-L-rules|pass|24/24|39/39|71610|313.97|11|280f165ef25077ab|
|Sol-Ansible-E-off|pass|26/26|81/81|37488|193.63|2|faddbfa0b688d816|
|Sol-Ansible-L-upstream|pass|26/26|81/81|58462|166.53|2|d42716b1307c9625|
|Sol-Element-C-upstream|pass|24/24|39/39|46287|333.71|11|519d9e2e0678bec9|
|Sol-Ansible-L-off|pass|26/26|81/81|45349|178.59|2|bc47b6086e9ecfb9|
|Sol-Ansible-B-upstream|pass|26/26|81/81|33566|164.1|2|fc187d1f5751e5d1|
|Sol-Element-A-off|pass|24/24|39/39|68523|300.84|11|a97d150ea8b18b4e|
|Sol-SymPy-A-off|fail|3/4|7/9|27458|136.63|2|8d1c870f4933aae0|
|Sol-Element-C-off|pass|24/24|39/39|54594|—|11|112fff25af2eec26|
|Sol-SymPy-B-upstream|fail|4/4|7/9|22603|122.58|2|68d1ffd2f7b2773f|
|Sol-Element-E-upstream|pass|24/24|39/39|76407|444.14|12|6360dd064f113c72|
|Sol-SymPy-A-rules|fail|3/4|7/9|33832|180.71|2|baecd85c4aab5bee|
|Sol-Ansible-L-rules|pass|26/26|81/81|38283|183.51|4|6b324ce6453427bb|
|Sol-Ansible-C-upstream|pass|26/26|81/81|50098|179.37|2|35e9d38c7677380c|
|Sol-SymPy-C-upstream|fail|4/4|7/9|41939|119.14|2|e245370cc89d3caf|
|Sol-Element-E-off|pass|24/24|39/39|51436|309.86|11|473424926258d239|
|Sol-Ansible-A-rules|pass|26/26|81/81|61869|226.61|2|6c3e0732f1f42ca0|
|Sol-Element-C-native|pass|24/24|39/39|52988|334.82|13|cade11ce61f4495c|
|Sol-Element-L-off|pass|24/24|39/39|45796|310.41|12|15ee9ee3d0d3ddd2|
|Sol-Ansible-E-native|pass|26/26|81/81|40389|191.7|2|84c77cbd9a36b95d|
|Sol-SymPy-B-off|fail|3/4|7/9|33159|119.66|2|10b8674d3bd00038|
|Sol-Ansible-E-upstream|pass|26/26|81/81|66199|194.11|2|082e1fc672b04910|
|Sol-SymPy-L-rules|fail|3/4|7/9|34025|142.56|2|a9f697abe3d4cf0f|
|Sol-Ansible-A-upstream|pass|26/26|81/81|65305|183.69|2|20e9c430ddb9999a|
|Sol-SymPy-A-upstream|fail|3/4|7/9|46021|147.83|2|5e4b69578589f57e|
|Sol-SymPy-L-native|pass|4/4|9/9|40394|113.96|2|4f2c17d4369b62e9|
|Sol-Element-E-rules|pass|24/24|39/39|64909|375.37|11|8a5753f4b276a456|
|Sol-Element-A-rules|pass (timeout)|24/24|39/39|—|—|11|515afac8577eb8d3|
|Sol-Element-B-upstream|pass|24/24|39/39|94365|—|12|1f8aa4db865c4814|
|Sol-Ansible-F-upstream|pass|26/26|81/81|64245|203.65|2|858892bf17d29d40|
|Sol-SymPy-E-off|fail|3/4|7/9|44276|146.63|2|30c1bef3359ea2e3|
|Sol-SymPy-C-off|fail|4/4|7/9|40793|138.72|2|b47609617f2ff42e|
|Sol-Element-F-rules|pass|24/24|39/39|52970|340.58|11|0cbdeb02ce813f88|
|Sol-Ansible-A-off|pass|26/26|81/81|105552|221.98|2|bf5ec9338ff36d07|
|Sol-SymPy-E-native|fail|3/4|7/9|37659|169.75|2|3f72c608d1757c5a|
|Sol-SymPy-F-native|fail|3/4|7/9|41036|140.03|2|70b2b0eef61e588c|
|Sol-Element-C-rules|pass|24/24|39/39|52178|321.66|11|0042e59a33f1ce83|
|Sol-Ansible-F-rules|pass|26/26|81/81|54604|183.11|2|7f7e38030f7d0f41|
|Sol-SymPy-B-native|fail|3/4|7/9|20661|94.04|2|9e9334e9c6675546|
|Sol-Ansible-L-native|pass|26/26|81/81|53296|179.9|2|bf6a60339386b913|
|Sol-Ansible-A-native|pass|26/26|81/81|41696|215.03|2|b807f455151ecb5a|
|Sol-SymPy-E-upstream|fail|3/4|7/9|34292|110.89|2|c0fffb5f6ed7fca3|
|Sol-Ansible-C-off|pass|26/26|81/81|67338|195.42|2|634e2250f1f9df2b|
|Sol-SymPy-F-upstream|fail|3/4|7/9|29368|116.38|2|97f343437a616656|
|Sol-SymPy-F-rules|fail|3/4|7/9|42272|201.65|2|74042c6a6bc57815|
|Sol-Element-F-upstream|pass|24/24|39/39|71493|459.91|12|b347587b5f89af69|
|Sol-Ansible-E-rules|pass|26/26|81/81|47811|249.17|2|996444deea70711f|
|Sol-SymPy-A-native|fail|3/4|7/9|40577|92.76|2|52311e11e2889340|
|Sol-SymPy-E-rules|fail|4/4|7/9|45065|187.67|3|eda0e27db5b92acb|
|Sol-SymPy-C-rules|pass|4/4|9/9|42114|95.12|2|6a3b40e908cb1b5f|
|Sol-Element-F-native|pass|24/24|39/39|56840|313.95|11|79b89fb5aa6e5451|
|Sol-Ansible-C-rules|pass|26/26|81/81|46788|238.15|2|04e3773996c13d18|
|Sol-SymPy-C-native|fail|3/4|7/9|39129|213.78|2|359896dae0849fdc|
|Sol-SymPy-B-rules|fail|3/4|7/9|31889|193.51|2|0109d1ee98dfc6db|
|Sol-Element-E-native|pass|24/24|39/39|64121|296.78|11|36ab59a71674d7cc|
|Sol-Ansible-C-native|pass|26/26|81/81|40575|157.26|2|edabe5ac1ab63016|
|Sol-SymPy-L-upstream|fail|3/4|7/9|71847|202.93|2|123ffeb0bc99023f|
|Sol-Element-A-upstream|pass|24/24|39/39|74629|340.84|12|b337d4ab1654645a|
|Sol-SymPy-F-off|fail|4/4|7/9|37470|133.35|2|7b86e1bcfd728153|
|Sol-SymPy-L-off|fail|3/4|7/9|29216|153.86|2|069f7fb8199e07fa|
|Sol-Element-F-off|pass|24/24|39/39|53478|317.53|11|6eb57b49d7599198|
|Sol-Ansible-F-off|pass|26/26|81/81|60159|199.15|2|9b9fbe105a032bf8|
|Sol-Ansible-F-native|pass|26/26|81/81|39539|164.22|2|066c2f73bd787189|
|Sol-Element-L-native|pass|24/24|39/39|130099|317.39|11|4d78417b60a68186|
|Sol-Element-L-upstream|pass|24/24|39/39|62395|394.03|11|fd53f20feee3cea6|
|Luna-Ansible-A-off|pass|26/26|81/81|57988|142.16|2|cb3bdc8a13cbe461|
|Luna-Element-A-off|pass|24/24|39/39|39414|95.89|6|b044ba72cf76ac76|

55 pass, 24 fail, 1 pass (timeout)

Native Ponytail 5.4.0 offline qualification passed 18/18 starting configurations. Codex CLI 0.172.0-alpha.2 registered three untrusted hooks. Trusting only the pinned declarations and content in each disposable offline profile yielded one activation, prompt tracker, map and matching full instruction block per request. No subagents requested. All 20 native setups passed offline checks using the dedicated client, a separate networkless hook worker, exact context matching, skill inventory and three command checks per cell. These preflights count as zero model scores. Native grades require fresh activation and prompt traces on the actual attempt. No historical cells reused. File counts measure scope only.
