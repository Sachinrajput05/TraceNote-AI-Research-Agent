"""A single lazy Transformers model per server process. No hosted inference."""

from functools import lru_cache
from threading import Lock

from app.config import settings

_lock = Lock()
MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"


@lru_cache(maxsize=1)
def _load():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = settings.qwen_device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable. Set QWEN_DEVICE=auto.")
    # BF16 is useful on recent server CPUs. For older CPUs, use float32.
    if device == "cpu":
        torch.set_num_threads(min(4, torch.get_num_threads()))
        dtype = torch.float32
        try:
            with open("/proc/cpuinfo", encoding="ascii", errors="ignore") as f:
                if "avx512_bf16" in f.read(65536):
                    dtype = torch.bfloat16
        except OSError:
            pass
    else:
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16

    options = {"trust_remote_code": False, "token": False}
    if settings.qwen_model == MODEL:
        options["revision"] = REVISION
    tokenizer = AutoTokenizer.from_pretrained(settings.qwen_model, **options)
    model = (
        AutoModelForCausalLM.from_pretrained(
            settings.qwen_model, dtype=dtype, use_safetensors=True, **options
        )
        .to(device)
        .eval()
    )
    return torch, tokenizer, model


def generate(messages: list[dict[str, str]]) -> str:
    with _lock:
        torch, tokenizer, model = _load()
        batch = tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
        ).to(model.device)
        size = batch["input_ids"].shape[1]
        if size > 4096:
            raise ValueError("Input exceeds the local inference budget.")
        with torch.inference_mode():
            tokens = model.generate(
                **batch,
                max_new_tokens=settings.max_new_tokens,
                do_sample=False,
                repetition_penalty=1.08,
                pad_token_id=tokenizer.eos_token_id,
                temperature=None,
                top_p=None,
                top_k=None,
            )
        return tokenizer.decode(tokens[0, size:], skip_special_tokens=True).strip()
