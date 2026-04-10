LLM_PROVIDER = "dashscope"  # 默认使用阿里百炼，可改为 openai / zhipu / hunyuan
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "your-openai-api-key-here")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = "gpt-3.5-turbo"
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "your-zhipu-api-key-here")
ZHIPU_MODEL = "glm-4-flash"
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "sk-2a643b19a157474b937c594ed7f0d97c")
DASHSCOPE_MODEL = "qwen-plus"  # 可选：qwen-turbo, qwen-plus, qwen-max
