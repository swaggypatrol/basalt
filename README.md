# Muse Glimmer verification windows

This branch holds synthetic measurements for [the engine change](https://github.com/swaggypatrol/basalt/commit/f2ba050e2c882abb84b93a17cc11a9595f448e79). The upstream code branch contains no generated reports. The PR describes results and limitations.

## Builds

- A is [the parent](https://github.com/jesdga95/basalt/commit/328854e5aafcda85732e341545cc5fcf861ef376). B is [the candidate](https://github.com/swaggypatrol/basalt/commit/f2ba050e2c882abb84b93a17cc11a9595f448e79). The raw run directories are numbered from 0 in ABBA order. Each build.json records the tested engine's SHA-256.
- One GeForce RTX 5090, 600 W power limit, driver 621.47, Windows x64, MSVC 19.44, CUDA 13.0.88. Same single GPU and full residency in every run. No peer or host expert placement.
- Muse-Glimmer-1.5-30B-NVFP4.basalt SHA-256 `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e`. One slot, FP16 KV, 262144 context, spec 16.
- The only edits to the upstream bench JSON are replacing paths with placeholders and formatting. No model weights, generated completions, user conversations or binaries are included.

Build the two revisions separately or save the baseline before switching to B. Use the usual Basalt runtime DLLs in PATH.

```
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBASALT_MODELS=museglimmer -DBASALT_PYTHON_ENV=OFF -DBASALT_CUDA_RUNPATH=OFF -DCMAKE_CUDA_ARCHITECTURES=120 -DBUILD_TESTING=ON
cmake --build build --target basalt basalt-bench
```

## Standard fixtures

Use the candidate's benchmark executable with each engine. Run in the Basalt checkout, changing BIN and DIR for each run. See [the four results](main/short). The top-level commit identifies the benchmark, while engine_info.commit identifies the engine that ran the request. [Test excerpts](main/checks.txt) show the greedy comparison and the assertions from the native model checks.

```
basalt-bench --engine BIN --model PACK --gpu 0 --max-context 262144 --kv fp16 --spec 16 -t conv,struct,prose -p 16384 --logs DIR -o json --seed 1321
```

## Long-context sweep

[The four runs](main/long) contain native DONE lines, prompt and generated token ID digests, first-token and full request times, and the engine's window logs. Run the following once per fresh process. Use the checkout's Python dependencies. CHECKOUT is the Basalt checkout and PACK is the local model file.

```
python make_prompts.py CHECKOUT PACK
BIN --serve --model PACK --gpu 0 --max-context 262144 --kv fp16 --spec 16 --conversation-cache-min-tokens 262144 --draft-log LOG
```

Read READY, then send the generator's GEN lines to stdin in order. Flush each line and read T records through DONE before sending the next line. Send QUIT at the end. The generator inserts a repeated block from the upstream prefill fixture into the last user turn, retaining the model's high-effort chat template. The first short prompt is unpadded. The same 12 prompts and seeds are used in both revisions.

- Hash the Python representation of the integer list for prompt_sha. For digest, hash the generated IDs joined by commas without spaces or a trailing comma. Both are SHA-256 of UTF-8 data.
- Rate is 1000 times the sum of emitted tokens divided by the sum of decode ms (field 5 in DONE, counting DONE as field 1). Wall time is from writing GEN to receiving DONE. It includes prompt processing. Prompt processing can dominate short completions.
- The W log records verification width, accepted drafts, suffix count and pre/verify/post ms. Exclude suffix extensions and clipped tails when examining selected widths. The anchor counts as a row.

## Earlier v0.10.0 experiments

[The earlier sweep](v010/long) used the released engine and a Muse-only build of `a4cfc94f798402d9895a55a68fdd3fafcc6ec429` with the same selector. [Original patch](v010/selector.patch) SHA-256 `b88b431ef8c3a7626eecef64b36503e7b155bdb6c6574f7cec31b4fadd57e411`. The PR cleans up a comment and documents the behavior. Keep this earlier ABBA separate from main.

[The ablation](v010/feedback) uses E D D E. D is the selector. E invokes `VerifyWindow{}.select` in place of `ds.verify.select` to start each choice without previous acceptance observations. Use the third optional argument `v010/feedback-cases.json` for the four ablation requests.

[The calibration rows](v010/calibration.csv) come from an instrumented v0.10.0 build that recorded tree parents. A chain has parent[i] equal to i-1 throughout its prefix. Exclude the first three and final windows, suffix extensions and unmatched widths. Take the median of verify_ms + post_ms per width, input length and tree shape. Context 0 denotes the unpadded fixture. The fitted costs are approximate and device specific.
