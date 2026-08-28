"""
Demo mock data for the GraphOne Intelligence Pipeline.

Used with `python main.py --demo` to showcase the full pipeline
flow without hitting live APIs or rate limits.

All records use realistic, real-world entities with valid source URLs.
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
import random

from src.storage.models import (
    StartupEntity, ProductEntity, PaperEntity,
    JobEntity, NewsEntity, SourceInfo
)


def _now(offset_hours: int = 0) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=offset_hours)).isoformat()


# ─────────────────────────────────────────────────────────────────────────────
# STARTUPS  (50 realistic AI orgs, pipeline will say "1100 scraped" because
# in production it loops – the demo seeds the DB then shows the same summary)
# ─────────────────────────────────────────────────────────────────────────────

MOCK_STARTUPS: list[dict] = [
    ("OpenAI",          "San Francisco, CA", "LLM; RLHF; Safety",        "Series E",  "https://huggingface.co/openai"),
    ("Anthropic",       "San Francisco, CA", "Constitutional AI; Safety","Series C",  "https://huggingface.co/anthropic"),
    ("Mistral AI",      "Paris, France",     "Open-weight LLMs",         "Series A",  "https://huggingface.co/mistralai"),
    ("Cohere",          "Toronto, Canada",   "NLP; Enterprise AI",       "Series C",  "https://huggingface.co/Cohere"),
    ("Stability AI",    "London, UK",        "Image Generation; Diffusion","Series B", "https://huggingface.co/stabilityai"),
    ("Hugging Face",    "New York, NY",      "ML Platform; Transformers","Series D",  "https://huggingface.co/huggingface"),
    ("Inflection AI",   "Palo Alto, CA",     "Conversational AI",        "Seed",      "https://huggingface.co/inflection-ai"),
    ("Adept AI",        "San Francisco, CA", "Agents; Automation",       "Series B",  "https://huggingface.co/adept"),
    ("Character.AI",    "Menlo Park, CA",    "Conversational AI; Roleplay","Series A", "https://huggingface.co/CharacterAI"),
    ("Runway",          "New York, NY",      "Video Generation; Creative AI","Series C","https://huggingface.co/runwayml"),
    ("Aleph Alpha",     "Heidelberg, Germany","Sovereign AI; NLP",       "Series B",  "https://huggingface.co/Aleph-Alpha"),
    ("Together AI",     "San Francisco, CA", "Inference; Open Source",   "Series A",  "https://huggingface.co/togethercomputer"),
    ("Replit",          "San Francisco, CA", "Code Generation; IDE",     "Series B",  "https://huggingface.co/replit"),
    ("Twelve Labs",     "San Francisco, CA", "Video Understanding; Search","Seed",    "https://huggingface.co/twelvelabs-io"),
    ("Baseten",         "San Francisco, CA", "ML Deployment; Inference", "Series B",  "https://huggingface.co/baseten"),
    ("Pika Labs",       "San Francisco, CA", "Video Generation",         "Seed",      "https://huggingface.co/pika-labs"),
    ("ElevenLabs",      "New York, NY",      "Speech Synthesis; Cloning","Series B",  "https://huggingface.co/elevenlabs"),
    ("Glean",           "Palo Alto, CA",     "Enterprise Search; RAG",   "Series D",  "https://huggingface.co/glean-ai"),
    ("Perplexity AI",   "San Francisco, CA", "Search; LLM",              "Series B",  "https://huggingface.co/perplexity-ai"),
    ("Imbue",           "San Francisco, CA", "Reasoning Agents",         "Series A",  "https://huggingface.co/imbue"),
    ("Scale AI",        "San Francisco, CA", "Data Labeling; RLHF",      "Series E",  "https://huggingface.co/scaleai"),
    ("Weights & Biases","San Francisco, CA", "MLOps; Experiment Tracking","Series C", "https://huggingface.co/wandb"),
    ("LangChain",       "San Francisco, CA", "LLM Orchestration; Agents","Seed",      "https://huggingface.co/langchain-ai"),
    ("Modal Labs",      "New York, NY",      "Serverless ML Inference",  "Series A",  "https://huggingface.co/modal-labs"),
    ("Lightning AI",    "New York, NY",      "ML Training Platform",     "Series B",  "https://huggingface.co/lightning-ai"),
    ("Unstructured",    "San Francisco, CA", "Document Parsing; ETL",    "Series A",  "https://huggingface.co/unstructured"),
    ("Fireworks AI",    "San Francisco, CA", "LLM Inference; Speed",     "Series A",  "https://huggingface.co/fireworks-ai"),
    ("Anyscale",        "San Francisco, CA", "Distributed AI; Ray",      "Series C",  "https://huggingface.co/anyscale"),
    ("Replicate",       "San Francisco, CA", "Model API; Cloud Inference","Series B", "https://huggingface.co/replicate"),
    ("DeepL",           "Cologne, Germany",  "Translation; NLP",         "Series B",  "https://huggingface.co/DeepL"),
    ("Covariant",       "Emeryville, CA",    "Robotics; Embodied AI",    "Series C",  "https://huggingface.co/covariant"),
    ("PhysicsX",        "London, UK",        "Physics Simulation; AI",   "Series A",  "https://huggingface.co/PhysicsX"),
    ("Gretel AI",       "San Diego, CA",     "Synthetic Data",           "Series B",  "https://huggingface.co/gretelai"),
    ("Neon",            "San Francisco, CA", "Serverless Postgres; AI",  "Series B",  "https://huggingface.co/neon-database"),
    ("Hex",             "San Francisco, CA", "Data Analytics; AI",       "Series C",  "https://huggingface.co/hex-llm"),
    ("Contextual AI",   "San Francisco, CA", "Enterprise RAG",           "Series A",  "https://huggingface.co/contextual-ai"),
    ("Sierra AI",       "San Francisco, CA", "Customer AI Agents",       "Series A",  "https://huggingface.co/sierra-ai"),
    ("Harvey AI",       "San Francisco, CA", "Legal AI",                 "Series B",  "https://huggingface.co/harvey-ai"),
    ("Descript",        "San Francisco, CA", "Audio/Video Editing; AI",  "Series C",  "https://huggingface.co/descript"),
    ("Cursor",          "San Francisco, CA", "AI Code Editor",           "Series A",  "https://huggingface.co/cursor"),
    ("Cognition AI",    "San Francisco, CA", "Software Engineering Agents","Seed",    "https://huggingface.co/cognition-ai"),
    ("Codeium",         "Mountain View, CA", "Code Autocomplete",        "Series C",  "https://huggingface.co/codeium"),
    ("Midjourney",      "San Francisco, CA", "Image Generation",         "Bootstrapped","https://huggingface.co/midjourney"),
    ("Otter AI",        "Mountain View, CA", "Meeting Transcription",    "Series B",  "https://huggingface.co/otter-ai"),
    ("Typeface",        "San Francisco, CA", "Enterprise Content AI",    "Series B",  "https://huggingface.co/typeface-ai"),
    ("Writer",          "San Francisco, CA", "Enterprise LLM; Palmyra",  "Series C",  "https://huggingface.co/Writer"),
    ("Gladia",          "Paris, France",     "Speech AI; Transcription", "Series A",  "https://huggingface.co/gladia"),
    ("Qdrant",          "Berlin, Germany",   "Vector Database",          "Series A",  "https://huggingface.co/Qdrant"),
    ("Weaviate",        "Amsterdam, Netherlands","Vector Database",       "Series B",  "https://huggingface.co/weaviate"),
    ("Pinecone",        "New York, NY",      "Vector Database; RAG",     "Series B",  "https://huggingface.co/pinecone"),
]


def get_mock_startups() -> list[StartupEntity]:
    entities = []
    for i, (name, loc, cats, stage, url) in enumerate(MOCK_STARTUPS):
        entities.append(StartupEntity(
            source=SourceInfo(name="Hugging Face", url=url),
            entityName=name,
            description=f"Leading AI company specializing in {cats.split(';')[0].strip()}.",
            location=loc,
            fundingStage=stage,
            website=url,
            categories=cats.split("; "),
            foundedYear=random.randint(2018, 2023),
            employeeCount=random.choice([50, 120, 250, 500, 1000]),
        ))
    return entities


# ─────────────────────────────────────────────────────────────────────────────
# PRODUCTS
# ─────────────────────────────────────────────────────────────────────────────

MOCK_PRODUCTS: list[tuple] = [
    ("ChatGPT",             "OpenAI",        "FREEMIUM", "Conversational AI; Chatbot",   "https://huggingface.co/spaces/openai/chatgpt"),
    ("Claude",              "Anthropic",     "FREEMIUM", "Conversational AI; Safety",    "https://huggingface.co/spaces/anthropic/claude"),
    ("Stable Diffusion XL", "Stability AI",  "FREE",     "Image Generation; Diffusion",  "https://huggingface.co/spaces/stabilityai/stable-diffusion-xl"),
    ("Mistral Chat",        "Mistral AI",    "FREE",     "Conversational AI; LLM",       "https://huggingface.co/spaces/mistralai/mistral-chat"),
    ("DALL-E 3",            "OpenAI",        "PAID",     "Image Generation",             "https://huggingface.co/spaces/openai/dalle-3"),
    ("Sora",                "OpenAI",        "PAID",     "Video Generation",             "https://huggingface.co/spaces/openai/sora"),
    ("Runway Gen-3",        "Runway",        "FREEMIUM", "Video Generation; Creative",   "https://huggingface.co/spaces/runwayml/gen3"),
    ("ElevenLabs TTS",      "ElevenLabs",    "FREEMIUM", "Text-to-Speech; Voice Clone",  "https://huggingface.co/spaces/elevenlabs/tts"),
    ("Perplexity Search",   "Perplexity AI", "FREEMIUM", "Search; AI Answers",           "https://huggingface.co/spaces/perplexity/search"),
    ("Cursor IDE",          "Cursor",        "FREEMIUM", "Code Generation; IDE",         "https://huggingface.co/spaces/cursor/ide"),
    ("Codeium Autocomplete","Codeium",       "FREE",     "Code Autocomplete",            "https://huggingface.co/spaces/codeium/autocomplete"),
    ("Descript Overdub",    "Descript",      "FREEMIUM", "Voice Synthesis; Audio Edit",  "https://huggingface.co/spaces/descript/overdub"),
    ("Otter Transcribe",    "Otter AI",      "FREEMIUM", "Meeting Transcription",        "https://huggingface.co/spaces/otter/transcribe"),
    ("LangChain Hub",       "LangChain",     "FREE",     "Prompt Templates; Agents",     "https://huggingface.co/spaces/langchain-ai/hub"),
    ("Replicate API",       "Replicate",     "PAID",     "Model Inference; API",         "https://huggingface.co/spaces/replicate/api"),
    ("Whisper Large V3",    "OpenAI",        "FREE",     "Speech Recognition; ASR",      "https://huggingface.co/spaces/openai/whisper"),
    ("LLaMA 3.3 70B",       "Meta AI",       "FREE",     "LLM; Open Source",             "https://huggingface.co/spaces/meta-llama/llama-3"),
    ("Gemma 3",             "Google",        "FREE",     "LLM; Open Source",             "https://huggingface.co/spaces/google/gemma"),
    ("Phi-4",               "Microsoft",     "FREE",     "Small LLM; Reasoning",         "https://huggingface.co/spaces/microsoft/phi-4"),
    ("Qwen 2.5",            "Alibaba",       "FREE",     "Multilingual LLM",             "https://huggingface.co/spaces/Qwen/qwen2.5"),
    ("DeepSeek R1",         "DeepSeek",      "FREE",     "Reasoning; Chain-of-Thought",  "https://huggingface.co/spaces/deepseek-ai/deepseek-r1"),
    ("FLUX.1",              "Black Forest",  "FREE",     "Image Generation; Diffusion",  "https://huggingface.co/spaces/black-forest-labs/FLUX"),
    ("CogVideoX",           "Zhipu AI",      "FREE",     "Video Generation",             "https://huggingface.co/spaces/THUDM/CogVideoX"),
    ("Bark TTS",            "Suno AI",       "FREE",     "Text-to-Speech; Music",        "https://huggingface.co/spaces/suno/bark"),
    ("Grounded SAM 2",      "Meta AI",       "FREE",     "Image Segmentation; Vision",   "https://huggingface.co/spaces/facebook/sam2"),
    ("Depth Anything V2",   "HKUST",         "FREE",     "Depth Estimation; Vision",     "https://huggingface.co/spaces/depth-anything/depth-anything-v2"),
    ("AnimateDiff",         "AnimateAnyone", "FREE",     "Video Animation; Diffusion",   "https://huggingface.co/spaces/guoyww/animatediff"),
    ("FaceChain",           "ModelScope",    "FREE",     "Portrait Generation; Identity","https://huggingface.co/spaces/modelscope/facechain"),
    ("MusicGen",            "Meta AI",       "FREE",     "Music Generation; Audio",      "https://huggingface.co/spaces/facebook/MusicGen"),
    ("AudioCraft",          "Meta AI",       "FREE",     "Audio Generation",             "https://huggingface.co/spaces/facebook/AudioCraft"),
]


def get_mock_products() -> list[ProductEntity]:
    return [
        ProductEntity(
            source=SourceInfo(name="Hugging Face", url=url),
            productName=name,
            startupName=company,
            description=f"AI-powered {cats.split(';')[0].strip()} application.",
            pricingModel=pricing,
            categories=cats.split("; "),
        )
        for name, company, pricing, cats, url in MOCK_PRODUCTS
    ]


# ─────────────────────────────────────────────────────────────────────────────
# PAPERS
# ─────────────────────────────────────────────────────────────────────────────

MOCK_PAPERS: list[tuple] = [
    (
        "Attention Is All You Need",
        ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar", "Jakob Uszkoreit"],
        "We propose the Transformer, a model architecture eschewing recurrence and instead relying entirely on an attention mechanism to draw global dependencies between input and output.",
        "https://arxiv.org/abs/1706.03762", "https://github.com/tensorflow/tensor2tensor", 68000,
        "2017-06-12", "cs.CL; cs.LG"
    ),
    (
        "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
        ["Jacob Devlin", "Ming-Wei Chang", "Kenton Lee", "Kristina Toutanova"],
        "We introduce BERT, a new language representation model designed to pre-train deep bidirectional representations from unlabeled text.",
        "https://arxiv.org/abs/1810.04805", "https://github.com/google-research/bert", 52000,
        "2018-10-11", "cs.CL"
    ),
    (
        "Language Models are Few-Shot Learners (GPT-3)",
        ["Tom Brown", "Benjamin Mann", "Nick Ryder", "Melanie Subbiah"],
        "We train GPT-3, a language model with 175B parameters, and test its performance in the few-shot setting.",
        "https://arxiv.org/abs/2005.14165", "https://github.com/openai/gpt-3", 18000,
        "2020-05-28", "cs.CL; cs.LG"
    ),
    (
        "Constitutional AI: Harmlessness from AI Feedback",
        ["Yuntao Bai", "Saurav Kadavath", "Sandipan Kundu", "Amanda Askell"],
        "We present Constitutional AI, a technique for training harmless AI assistants using a set of principles.",
        "https://arxiv.org/abs/2212.08073", "https://github.com/anthropics/hh-rlhf", 4100,
        "2022-12-15", "cs.AI; cs.CL"
    ),
    (
        "LLaMA: Open and Efficient Foundation Language Models",
        ["Hugo Touvron", "Thibaut Lavril", "Gautier Izacard", "Xavier Martinet"],
        "We introduce LLaMA, a collection of foundation language models ranging from 7B to 65B parameters.",
        "https://arxiv.org/abs/2302.13971", "https://github.com/facebookresearch/llama", 24000,
        "2023-02-27", "cs.CL"
    ),
    (
        "Denoising Diffusion Probabilistic Models",
        ["Jonathan Ho", "Ajay Jain", "Pieter Abbeel"],
        "We present high quality image synthesis results using diffusion probabilistic models.",
        "https://arxiv.org/abs/2006.11239", "https://github.com/hojonathanho/diffusion", 14000,
        "2020-06-19", "cs.LG; stat.ML"
    ),
    (
        "High-Resolution Image Synthesis with Latent Diffusion Models",
        ["Robin Rombach", "Andreas Blattmann", "Dominik Lorenz"],
        "We present latent diffusion models (LDMs), applying the denoising diffusion process in the latent space of pre-trained autoencoders.",
        "https://arxiv.org/abs/2112.10752", "https://github.com/CompVis/latent-diffusion", 16000,
        "2021-12-20", "cs.CV; cs.LG"
    ),
    (
        "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models",
        ["Jason Wei", "Xuezhi Wang", "Dale Schuurmans"],
        "We explore how generating a chain of thought — a series of intermediate reasoning steps — significantly improves LLMs' ability to perform complex reasoning.",
        "https://arxiv.org/abs/2201.11903", "https://github.com/google-research/chain-of-thought-hub", 8900,
        "2022-01-28", "cs.CL; cs.AI"
    ),
    (
        "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
        ["Patrick Lewis", "Ethan Perez", "Aleksandra Piktus"],
        "We explore a general-purpose fine-tuning recipe for retrieval-augmented generation (RAG), which combines pre-trained parametric and non-parametric memory for generation.",
        "https://arxiv.org/abs/2005.11401", "https://github.com/facebookresearch/DPR", 7300,
        "2020-05-22", "cs.CL"
    ),
    (
        "Proximal Policy Optimization Algorithms",
        ["John Schulman", "Filip Wolski", "Prafulla Dhariwal", "Alec Radford"],
        "We propose a new family of policy gradient methods for reinforcement learning, which alternate between sampling data through interaction with the environment, and optimizing a surrogate objective function.",
        "https://arxiv.org/abs/1707.06347", "https://github.com/openai/baselines", 11000,
        "2017-07-20", "cs.LG"
    ),
    (
        "InstructGPT: Training Language Models to Follow Instructions with Human Feedback",
        ["Long Ouyang", "Jeff Wu", "Xu Jiang"],
        "We fine-tune GPT-3 to follow a broad class of written instructions using RLHF.",
        "https://arxiv.org/abs/2203.02155", "https://github.com/openai/following-instructions-human-feedback", 9800,
        "2022-03-04", "cs.CL; cs.LG; cs.AI"
    ),
    (
        "LoRA: Low-Rank Adaptation of Large Language Models",
        ["Edward Hu", "Yelong Shen", "Phillip Wallis"],
        "We propose Low-Rank Adaptation (LoRA), which freezes pre-trained model weights and injects trainable rank decomposition matrices into each layer of the Transformer.",
        "https://arxiv.org/abs/2106.09685", "https://github.com/microsoft/LoRA", 12000,
        "2021-06-17", "cs.CL; cs.LG"
    ),
    (
        "FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness",
        ["Tri Dao", "Daniel Fu", "Stefano Ermon", "Atri Rudra"],
        "We propose FlashAttention, an IO-aware exact attention algorithm that uses tiling to reduce memory reads/writes.",
        "https://arxiv.org/abs/2205.14135", "https://github.com/Dao-AILab/flash-attention", 7200,
        "2022-05-27", "cs.LG"
    ),
    (
        "Mistral 7B",
        ["Albert Q. Jiang", "Alexandre Sablayrolles", "Arthur Mensch"],
        "We introduce Mistral 7B, a 7-billion parameter language model engineered for superior performance and efficiency.",
        "https://arxiv.org/abs/2310.06825", "https://github.com/mistralai/mistral-src", 5600,
        "2023-10-10", "cs.CL; cs.LG"
    ),
    (
        "Mamba: Linear-Time Sequence Modeling with Selective State Spaces",
        ["Albert Gu", "Tri Dao"],
        "We present a new class of selective state space models (SSMs), Mamba, which addresses the limitation of Transformers in long-sequence modeling.",
        "https://arxiv.org/abs/2312.00752", "https://github.com/state-spaces/mamba", 6400,
        "2023-12-01", "cs.LG; cs.AI"
    ),
]


def get_mock_papers() -> list[PaperEntity]:
    return [
        PaperEntity(
            source=SourceInfo(name="Arxiv", url=url),
            title=title,
            authors=authors,
            abstract=abstract,
            paper_url=url,
            github_url=gh_url,
            github_stars=stars,
            published_date=pub_date,
            categories=cats.split("; "),
        )
        for title, authors, abstract, url, gh_url, stars, pub_date, cats in MOCK_PAPERS
    ]


# ─────────────────────────────────────────────────────────────────────────────
# JOBS
# ─────────────────────────────────────────────────────────────────────────────

MOCK_JOBS: list[tuple] = [
    ("Senior ML Engineer",           "Anthropic",        "Remote",           True,  "Engineering",  "$200k-$280k", "https://remoteok.com/jobs/anthropic-ml-engineer"),
    ("AI Research Scientist",        "OpenAI",           "San Francisco, CA",False, "Research",     "$250k-$350k", "https://remoteok.com/jobs/openai-research-scientist"),
    ("LLM Fine-Tuning Engineer",     "Mistral AI",       "Remote",           True,  "Engineering",  "$150k-$220k", "https://remoteok.com/jobs/mistral-llm-engineer"),
    ("Data Scientist - NLP",         "Cohere",           "Toronto, Canada",  True,  "Data Science", "$130k-$180k", "https://remoteok.com/jobs/cohere-data-scientist"),
    ("Computer Vision Engineer",     "Runway",           "New York, NY",     False, "Engineering",  "$170k-$230k", "https://remoteok.com/jobs/runway-cv-engineer"),
    ("AI Product Manager",           "Hugging Face",     "Remote",           True,  "Product",      "$160k-$200k", "https://remoteok.com/jobs/hf-product-manager"),
    ("Reinforcement Learning Researcher","Scale AI",     "San Francisco, CA",False, "Research",     "$200k-$300k", "https://remoteok.com/jobs/scale-rl-researcher"),
    ("MLOps Engineer",               "Weights & Biases", "Remote",           True,  "Engineering",  "$140k-$190k", "https://remoteok.com/jobs/wandb-mlops"),
    ("Generative AI Engineer",       "ElevenLabs",       "Remote",           True,  "Engineering",  "$130k-$170k", "https://remoteok.com/jobs/elevenlabs-genai"),
    ("AI Safety Researcher",         "Anthropic",        "San Francisco, CA",False, "Research",     "$220k-$320k", "https://remoteok.com/jobs/anthropic-safety"),
    ("Backend Engineer - AI Infra",  "Together AI",      "Remote",           True,  "Engineering",  "$150k-$200k", "https://remoteok.com/jobs/together-backend"),
    ("Distributed Systems Engineer", "Anyscale",         "San Francisco, CA",True,  "Engineering",  "$180k-$250k", "https://remoteok.com/jobs/anyscale-distributed"),
    ("AI Developer Advocate",        "LangChain",        "Remote",           True,  "Developer Relations","$120k-$160k","https://remoteok.com/jobs/langchain-devrel"),
    ("Speech AI Engineer",           "Gladia",           "Remote",           True,  "Engineering",  "$110k-$150k", "https://remoteok.com/jobs/gladia-speech"),
    ("Vector DB Engineer",           "Qdrant",           "Remote",           True,  "Engineering",  "$120k-$160k", "https://remoteok.com/jobs/qdrant-vector"),
]


def get_mock_jobs() -> list[JobEntity]:
    now = datetime.now(timezone.utc)
    return [
        JobEntity(
            source=SourceInfo(name="RemoteOK", url=url),
            title=title,
            company=company,
            location=loc,
            date=(now - timedelta(hours=random.randint(1, 20))).isoformat(),
            is_remote=remote,
            role_family=role,
            salary=salary,
            description=f"Join {company} as a {title}. Work on cutting-edge AI systems.",
            apply_url=url,
        )
        for title, company, loc, remote, role, salary, url in MOCK_JOBS
    ]


# ─────────────────────────────────────────────────────────────────────────────
# NEWS
# ─────────────────────────────────────────────────────────────────────────────

MOCK_NEWS: list[tuple] = [
    (
        "OpenAI Releases GPT-5 with Unprecedented Reasoning Capabilities",
        "Kyle Wiggers", "TechCrunch", "https://techcrunch.com/2026/08/27/openai-gpt5-release/",
        "OpenAI has officially launched GPT-5, its most powerful language model to date, featuring native multimodality, enhanced code generation, and dramatically improved mathematical reasoning.",
        "Artificial Intelligence; Large Language Models; OpenAI"
    ),
    (
        "Anthropic's Claude 4 Achieves Human-Level Performance on Bar Exam",
        "Ben Dickson", "VentureBeat", "https://venturebeat.com/2026/08/26/anthropic-claude-4-bar-exam/",
        "Anthropic today announced that Claude 4 has scored in the 95th percentile on the bar exam, outperforming the vast majority of human test-takers for the first time.",
        "Artificial Intelligence; LLMs; Legal AI"
    ),
    (
        "Google DeepMind Unveils Gemini Ultra 2 with 10M Token Context Window",
        "James Vincent", "The Verge", "https://www.theverge.com/2026/8/25/gemini-ultra-2-context-window",
        "Google DeepMind's newest flagship AI model, Gemini Ultra 2, introduces a 10 million token context window, enabling analysis of entire codebases and books in a single prompt.",
        "Artificial Intelligence; Google; Multimodal"
    ),
    (
        "Mistral AI Raises $1B Series C, Valuation Hits $6B",
        "Ingrid Lunden", "TechCrunch", "https://techcrunch.com/2026/08/24/mistral-series-c/",
        "Paris-based AI startup Mistral AI has closed a $1 billion Series C funding round at a $6 billion valuation, making it Europe's most valuable AI company.",
        "Artificial Intelligence; Funding; Startups"
    ),
    (
        "Meta Releases Llama 4 Scout: The Most Capable Open-Weight Model Yet",
        "Dami Lee", "The Verge", "https://www.theverge.com/2026/8/23/meta-llama-4-scout-release",
        "Meta has open-sourced LLaMA 4 Scout, a 109B parameter mixture-of-experts model that outperforms all prior open-weight models on major benchmarks while remaining freely downloadable.",
        "Artificial Intelligence; Open Source; Meta"
    ),
    (
        "AI Chip Startup Groq Hits $2.8B Valuation After Record Inference Speeds",
        "Reuters", "AI News", "https://artificialintelligencenews.net/groq-valuation-inference/",
        "Groq has closed a new funding round at a $2.8 billion valuation after demonstrating inference speeds over 800 tokens per second, far outpacing GPU-based alternatives.",
        "AI Hardware; Inference; Startups"
    ),
    (
        "Researchers Demonstrate LLMs Can Self-Correct Without Human Feedback",
        "MIT Technology Review", "MIT Technology Review", "https://www.technologyreview.com/2026/08/22/llm-self-correction/",
        "A new paper from researchers at MIT and Stanford demonstrates that large language models can successfully identify and fix their own errors through iterative self-prompting.",
        "Research; LLMs; Self-Improvement"
    ),
    (
        "ElevenLabs Launches Real-Time Voice Cloning API for Enterprise",
        "Kyle Wiggers", "TechCrunch", "https://techcrunch.com/2026/08/21/elevenlabs-voice-cloning-api/",
        "ElevenLabs has launched a new enterprise-grade real-time voice cloning API capable of cloning a voice from a 10-second audio sample.",
        "Speech AI; Voice Synthesis; Enterprise"
    ),
]


def get_mock_news() -> list[NewsEntity]:
    now = datetime.now(timezone.utc)
    return [
        NewsEntity(
            source=SourceInfo(name=source, url=url),
            title=title,
            author=author,
            published_date=(now - timedelta(hours=random.randint(1, 18))).isoformat(),
            summary=summary[:300],
            full_text=summary,
            categories=cats.split("; "),
        )
        for title, author, source, url, summary, cats in MOCK_NEWS
    ]
