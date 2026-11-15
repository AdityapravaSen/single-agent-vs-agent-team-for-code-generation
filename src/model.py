"""Load a chat model and generate one answer, with token counts and timing."""

import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# The same decoding for every model and every setup. top_k=0 and repetition_penalty=1.0
# switch off the per-model defaults from generation_config.json, so only temperature
# and top-p shape the sampling.
DECODING = {"do_sample": True, "temperature": 0.7, "top_p": 0.95, "top_k": 0, "repetition_penalty": 1.0}


class ChatModel:
    def __init__(self, name):
        self.name = name
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if self.device == "cuda" else torch.float32  # T4/V100 have no bf16
        self.tokenizer = AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForCausalLM.from_pretrained(name, dtype=dtype).to(self.device).eval()

    def generate(self, messages, max_new_tokens, seed):
        """Generate one answer. The same prompt, seed and hardware give the same answer."""
        inputs = self.tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True,
            return_tensors="pt",
            return_dict=True,
            enable_thinking=False,  # read by Qwen3's template only; other templates ignore it
        ).to(self.device)

        torch.manual_seed(seed)  # seeds the CPU and the GPU sampler
        self._sync()
        start = time.perf_counter()
        with torch.no_grad():
            output = self.model.generate(**inputs, max_new_tokens=max_new_tokens, **DECODING)
        self._sync()
        gen_time = time.perf_counter() - start

        n_in = inputs["input_ids"].shape[1]
        new_tokens = output[0, n_in:]
        return {
            "text": self.tokenizer.decode(new_tokens, skip_special_tokens=True),
            "input_tokens": n_in,
            "output_tokens": len(new_tokens),
            "gen_time_s": round(gen_time, 3),
            "truncated": len(new_tokens) >= max_new_tokens,  # stopped by the token limit
        }

    def _sync(self):
        if self.device == "cuda":
            torch.cuda.synchronize()  # wait for the GPU, so the timing covers the whole generation
