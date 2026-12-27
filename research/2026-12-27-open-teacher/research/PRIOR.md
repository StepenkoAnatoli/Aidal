Expected before collecting (2026-12-27):
- Qwen3 (0.6B-8B) is Apache-2.0 with no clause on models trained on outputs; the Qwen3 card is silent on whether it learned from GPT/Claude/Gemini text, though the report says Qwen2.5 models synthesised some pretraining data.
- DeepSeek-V4-Flash is MIT, but it is a very large MoE (hundreds of billions of parameters total) that cannot run on a T4 or an L4: ruled out on hardware, not on licence.
- OLMo 3 Instruct is Apache-2.0 but its card says it was fine-tuned on outputs of third-party models under extra terms (Gemma terms and/or Qwen licence), which would be a condition passed on.
- Ministral 3 is Apache-2.0 with a card silent on training data.
- Phi-4 and Phi-4-mini are MIT; the Phi-4 report likely says GPT-4o generated or judged synthetic data, a GPT-output provenance risk.
- Gemma 3 and earlier: Gemma Terms define Model Derivatives to include models trained on Gemma's synthetic outputs, so Aidal would be a derivative bound by the Prohibited Use Policy: excluded. Gemma 4 may be Apache-2.0, which would change that; its card probably says it was distilled from larger Google models (possibly Gemini).
- Llama 3.1 licence 1.b.i requires "Llama" at the start of the name of any distributed model trained on Llama outputs: excluded.
- vLLM supports T4 (SM 7.5) and L4 (SM 8.9); T4 has no bf16 and no FP8; an 8B model needs 4-bit or 8-bit on a T4, fits in bf16 on an L4.
- Generating 5M tokens with a 4-8B model on one L4 with batched vLLM takes a few hours and a few dollars, within the $30 Starter credit.
- TinyStories shows models under 10M parameters learn fluent English from GPT-written stories; phi-1 shows synthetic textbooks help a 1.3B model; Shumailov shows collapse when recursively replacing data, mitigated by keeping a share of original human data.
Known unknowns: actual tokens/second on a T4 for each candidate; whether any card admits training on GPT/Claude/Gemini outputs; whether a licence NOTICE requirement counts as a naming condition (a lawyer's question).
