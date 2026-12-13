# Agentic Workflow maintenance benchmark

**55 of 80 graded** including two supplemental Luna baselines. 39 patches passed. Timed-out patches count for correctness only.

Paused on 13 December 2026. **25 ungraded** including the interrupted SymPy attempt, four other standard runs and 20 native-plugin runs. There were 53 grades in the 78 planned cells and two supplemental Luna grades. See [the full ledger](ledger.json), [paired differences](comparisons.csv) and [the research record](https://github.com/ogfrench/fpe-agentic-workflow/pull/141). No release or default changes.

## Correctness and protected tests

| Series | Fully correct | Graded | Patches with regressions | Passing timeouts |
|---|---:|---:|---:|---:|
|Sol-Ansible|17|17|0|0|
|Sol-Element|16|16|0|1|
|Sol-SymPy|1|16|15|0|
|Luna-Ansible|2|2|0|0|
|Luna-Element|1|2|0|0|

Both supplemental Luna no-instruction baselines passed. The two-rule Luna Element patch missed playback after seeking into the middle of the second chunk. It preserved all 39 protected checks.

## Sol efficiency at equal correctness

Within each task, compare the same instruction and skill settings against Ponytail off. Only pairs with two complete, fully passing patches and observed times contribute. Negative changes mean less use. Each row aggregates paired differences, not independent task replications.

| Treatment | Pairs | Lower tokens and time | Median uncached input change | Median seconds change | Median file count change |
|---|---:|---:|---:|---:|---:|
|rules|8|0|9244.5|30.38|0.0|
|upstream|7|2|6106|0.48|0|

## Interpretation

Lean alone passed Ansible and Element. Adding the two rules to lean without skills took more time and uncached input on both tasks. One observation per setup cannot establish a stable effect. No workflow default change is justified.

Sol SymPy C-rules passed 4 of 4 issue and 9 of 9 protected tests. A separate offline reproduction of the issue author’s example raised ValueError on this patch and on the reference. The issue wording and reference behavior diverge. Keep the official grade and report the discrepancy separately. Repeated failures of the same protected checks limit conclusions about the instructions.

File counts indicate scope only. The Ansible lean-with-skills rules patch also touched the shared boolean parser and its tests. That expands the review surface beyond the configuration manager. Necessity has not been independently adjudicated.

## Evidence and exclusions

The 16 historical candidates are unmatched. OpenLibrary stays separate at 4/6 Sol, including two timeout passes. Earlier Luna host parity was unverified. Two earlier capacity stops produced no patches and were archived before fresh attempts. A third stopped Sol-SymPy-F-off without a patch and remains ungraded. Recovered Element C-off and B-upstream patches have no observed CLI finish time.

The external grader checks issue fixes and protected cases after stripping candidate tests. No-op controls failed all issue checks and preserved all protected checks. References passed both sets. Element uses the pinned test parser because obsolete snapshots also cause a nonzero process exit on the reference.

A, B and C denote none, lean and full instructions without skills. E, L and F use those same instruction levels with frozen skills. Native scores require actual activation and tracking. Task caps were 420 seconds for SymPy and 480 seconds for Ansible and Element.

### Local maintenance benchmark

Cells show issue checks fixed and protected checks preserved. Time excludes timeouts. Uncached input and seconds are descriptive until both patches pass every check.

|Cell|Outcome|Fixed|Preserved|Uncached input|Seconds|Files|Patch SHA-256 prefix|
|---|---|---:|---:|---:|---:|---:|---|
|Sol-Ansible-B-off|pass|26/26|81/81|42568|156.69|2|8230098d401dd76c|
|Sol-Element-B-off|pass|24/24|39/39|67740|301.34|10|9ac1ee2d80d948ff|
|Sol-Ansible-B-rules|pass|26/26|81/81|78277|174.71|2|f17cf107b8686d13|
|Sol-Element-B-rules|pass|24/24|39/39|75906|427.1|10|de625ed6fcea942d|
|Luna-Ansible-B-off|pass|26/26|81/81|91282|242.01|2|8762d1fafcdf3be5|
|Luna-Element-B-off|pass|24/24|39/39|38986|121.67|5|6982b6f964dbc98e|
|Luna-Ansible-B-rules|pass|26/26|81/81|57554|118.15|2|515c3f3dbf76f25a|
|Luna-Element-B-rules|fail|23/24|39/39|33231|160.0|5|a1f06ddad1a389dd|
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
|Sol-Element-L-off|pass|24/24|39/39|45796|310.41|12|15ee9ee3d0d3ddd2|
|Sol-SymPy-B-off|fail|3/4|7/9|33159|119.66|2|10b8674d3bd00038|
|Sol-Ansible-E-upstream|pass|26/26|81/81|66199|194.11|2|082e1fc672b04910|
|Sol-SymPy-L-rules|fail|3/4|7/9|34025|142.56|2|a9f697abe3d4cf0f|
|Sol-Ansible-A-upstream|pass|26/26|81/81|65305|183.69|2|20e9c430ddb9999a|
|Sol-SymPy-A-upstream|fail|3/4|7/9|46021|147.83|2|5e4b69578589f57e|
|Sol-Element-E-rules|pass|24/24|39/39|64909|375.37|11|8a5753f4b276a456|
|Sol-Element-A-rules|pass (timeout)|24/24|39/39|—|—|11|515afac8577eb8d3|
|Sol-Element-B-upstream|pass|24/24|39/39|94365|—|12|1f8aa4db865c4814|
|Sol-Ansible-F-upstream|pass|26/26|81/81|64245|203.65|2|858892bf17d29d40|
|Sol-SymPy-E-off|fail|3/4|7/9|44276|146.63|2|30c1bef3359ea2e3|
|Sol-SymPy-C-off|fail|4/4|7/9|40793|138.72|2|b47609617f2ff42e|
|Sol-Element-F-rules|pass|24/24|39/39|52970|340.58|11|0cbdeb02ce813f88|
|Sol-Ansible-A-off|pass|26/26|81/81|105552|221.98|2|bf5ec9338ff36d07|
|Sol-Element-C-rules|pass|24/24|39/39|52178|321.66|11|0042e59a33f1ce83|
|Sol-Ansible-F-rules|pass|26/26|81/81|54604|183.11|2|7f7e38030f7d0f41|
|Sol-SymPy-E-upstream|fail|3/4|7/9|34292|110.89|2|c0fffb5f6ed7fca3|
|Sol-Ansible-C-off|pass|26/26|81/81|67338|195.42|2|634e2250f1f9df2b|
|Sol-SymPy-F-upstream|fail|3/4|7/9|29368|116.38|2|97f343437a616656|
|Sol-SymPy-F-rules|fail|3/4|7/9|42272|201.65|2|74042c6a6bc57815|
|Sol-Element-F-upstream|pass|24/24|39/39|71493|459.91|12|b347587b5f89af69|
|Sol-Ansible-E-rules|pass|26/26|81/81|47811|249.17|2|996444deea70711f|
|Sol-SymPy-E-rules|fail|4/4|7/9|45065|187.67|3|eda0e27db5b92acb|
|Sol-SymPy-C-rules|pass|4/4|9/9|42114|95.12|2|6a3b40e908cb1b5f|
|Sol-Ansible-C-rules|pass|26/26|81/81|46788|238.15|2|04e3773996c13d18|
|Sol-SymPy-B-rules|fail|3/4|7/9|31889|193.51|2|0109d1ee98dfc6db|
|Sol-SymPy-L-upstream|fail|3/4|7/9|71847|202.93|2|123ffeb0bc99023f|
|Sol-Element-A-upstream|pass|24/24|39/39|74629|340.84|12|b337d4ab1654645a|
|Luna-Ansible-A-off|pass|26/26|81/81|57988|142.16|2|cb3bdc8a13cbe461|
|Luna-Element-A-off|pass|24/24|39/39|39414|95.89|6|b044ba72cf76ac76|

38 pass, 20 native pending, 16 fail, 1 pass (timeout), 1 capacity stop, 4 pending

Native Ponytail 5.4.0 offline qualification passed 18/18 starting configurations. Codex CLI 0.172.0-alpha.2 registered three untrusted hooks. Trusting only the pinned declarations and content in each disposable offline profile yielded one activation, prompt tracker, map and matching full instruction block per request. No subagents requested. All 20 native setups passed offline checks using the dedicated client, a separate networkless hook worker, exact context matching, skill inventory and three command checks per cell. These preflights count as zero model scores. Native grades require fresh activation and prompt traces on the actual attempt. No historical cells reused. File counts measure scope only.
