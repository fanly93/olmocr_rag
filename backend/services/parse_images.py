"""
使用olmOCR模型实现图片解析

支持使用本地部署的多模态模型（通过 vLLM 提供服务）对图片进行视觉理解，
生成图片描述并添加到 Markdown 文档中，以提升多模态 RAG 的效果。
"""

import os
import re
import io
import base64
import json
from pathlib import Path
from typing import Dict, Any

import requests
from PIL import Image
from dotenv import load_dotenv

load_dotenv(override=True)


DEFAULT_PROMPT = (
    "You are an OCR & document understanding assistant.\n"
    "Analyze this image region and produce:\n"
    "1) ALT: a very short alt text (<=12 words).\n"
    "2) CAPTION: a 1-2 sentence concise caption.\n"
    "3) CONTENT_MD: if the image contains a table, output a clean Markdowntable;"
    " if it contains a formula, output LaTeX ($...$ or $$...$$);"
    " otherwise provide 3-6 bullet points summarizing key content, in Markdown.\n"
    "Return strictly in the following format:\n"
    "ALT: <short alt>\n"
    "CAPTION: <one or two sentences>\n"
    "CONTENT_MD:\n"
    "<markdown content here>\n"
)


IMG_PATTERN = re.compile(r'!\[[^\]]*\]\(([^)]+)\)')

def call_olmocr_image(vllm_url, model, img_path,
    temperature=0.2, max_tokens=2048,
    prompt=DEFAULT_PROMPT):
    """调用 vLLM(olmOCR) 进行图片解析，返回 {alt, caption, content_md}"""
    with Image.open(img_path) as im:
        bio = io.BytesIO()
        im.save(bio, format="PNG")
        img_bytes = bio.getvalue()
    payload = {
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64.b64encode(img_bytes).decode()}", "detail": "auto"}}
                ]
                }],
            "temperature": temperature,
            "max_tokens": max_tokens,
    }
    
    r = requests.post(vllm_url, json=payload, timeout=180)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"].strip()
    
    # 解析返回
    alt, caption, content_md_lines = "", "", []
    mode = None
    
    for line in text.splitlines():
        l = line.strip()
        if l.upper().startswith("ALT:"):
            alt = l.split(":", 1)[1].strip()
            mode = None
        elif l.upper().startswith("CAPTION:"):
            caption = l.split(":", 1)[1].strip()
            mode = None
        elif l.upper().startswith("CONTENT_MD:"):
            mode = "content"
        else:
            if mode == "content":
                content_md_lines.append(line.rstrip())
    return {
        "alt": alt or "Figure",
        "caption": caption or alt or "",
        "content_md": "\n".join(content_md_lines).strip()
    }


def augment_markdown(md_path, out_path,
    vllm_url="http://localhost:8001/v1/chat/completions",
    model="olmocr",
    temperature=0.2, max_tokens=2048,
    image_root=".",
    cache_json=None):
    with open(md_path, "r", encoding="utf-8") as f:
        md_lines = f.read().splitlines()
        
    cache = {}
    if cache_json and os.path.exists(cache_json):
        try:
            cache = json.load(open(cache_json, "r", encoding="utf-8"))
        except Exception:
            cache = {}
            
    out_lines = []
    for line in md_lines:
        out_lines.append(line)
        m = IMG_PATTERN.search(line)
        if not m:
            continue
            
        img_rel = m.group(1).strip().split("?")[0]
        img_path = img_rel if os.path.isabs(img_rel) else os.path.join(image_root, img_rel)
        
        if not os.path.exists(img_path):
            out_lines.append(f"<!-- WARN: image not found: {img_rel} -->")
            continue
            
        if cache_json and img_path in cache:
            result = cache[img_path]
        else:
            result = call_olmocr_image(vllm_url, model, img_path, temperature, max_tokens)
            if cache_json:
                cache[img_path] = result
                
        alt, cap, body = result["alt"], result["caption"], result["content_md"]
        
        if cap:
            out_lines.append(f"*{cap}*")
        if body:
            out_lines.append("<details><summary>解析</summary>\n")
            out_lines.append(body)
            out_lines.append("\n</details>")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines))
        
    if cache_json:
        with open(cache_json, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    print(f"✅ 已写入增强后的 Markdown：{out_path}")


# ============== 配置管理 ==============
# 从环境变量读取配置，提供默认值
VLLM_BASE_URL = os.getenv("VLLM_BASE_URL", "http://localhost:8000/v1/chat/completions")
VLLM_MODEL_NAME = os.getenv("VLLM_MODEL_NAME", "olmocr")
VLLM_TEMPERATURE = float(os.getenv("VLLM_TEMPERATURE", "0.2"))
# 注意：此值必须 < (--max-model-len - 输入token数)，不可设置为与 --max-model-len 相同的值
VLLM_MAX_TOKENS = min(int(os.getenv("VLLM_MAX_TOKENS", "2048")), 4096)


def enhance_images_in_markdown(
    file_id: str,
    md_input_path: Path,
    md_output_path: Path,
    images_root: Path,
    vllm_url: str = None,
    model: str = None,
    cache_file: Path = None
) -> dict:
    """
    增强 Markdown 中的图片：使用多模态模型对图片进行解析并添加描述

    Args:
        file_id: 文件ID
        md_input_path: 输入的 markdown 文件路径
        md_output_path: 输出的增强后 markdown 文件路径
        images_root: 图片所在目录
        vllm_url: vLLM 服务地址
        model: 模型名称
        cache_file: 缓存文件路径

    Returns:
        dict: {"ok": True, "processed_images": int, "cached_images": int}
    """
    vllm_url = vllm_url or VLLM_BASE_URL
    model = model or VLLM_MODEL_NAME

    if cache_file is None:
        cache_file = images_root.parent / "image_cache.json"

    try:
        augment_markdown(
            md_path=str(md_input_path),
            out_path=str(md_output_path),
            vllm_url=vllm_url,
            model=model,
            temperature=VLLM_TEMPERATURE,
            max_tokens=VLLM_MAX_TOKENS,
            image_root=str(images_root.parent),  # 因为 markdown 中路径是相对的 ./images/
            cache_json=str(cache_file)
        )

        # 统计处理的图片数量
        cache = {}
        if cache_file.exists():
            try:
                cache = json.load(open(cache_file, "r", encoding="utf-8"))
            except Exception:
                pass

        return {
            "ok": True,
            "processed_images": len(cache),
            "cache_file": str(cache_file)
        }
    except Exception as e:
        return {
            "ok": False,
            "error": str(e)
        }


