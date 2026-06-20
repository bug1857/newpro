import platform
import psutil
import os
import httpx
from typing import Dict, Any, List

class HardwareService:
    OLLAMA_BASE_URL = "http://localhost:11434"

    @classmethod
    def detect_hardware(cls) -> Dict[str, Any]:
        # RAM detection
        try:
            ram_bytes = psutil.virtual_memory().total
            ram_gb = round(ram_bytes / (1024 ** 3))
        except Exception:
            ram_gb = 8  # Fallback standard

        # CPU detection
        cpu_brand = "Intel/AMD Processor"
        try:
            if platform.system() == "Darwin":
                # On macOS, use sysctl to get CPU brand
                import subprocess
                cpu_brand = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"]).decode().strip()
            else:
                cpu_brand = platform.processor() or "Generic Processor"
        except Exception:
            pass

        # Recommendation defaults matching user capability preferences
        if ram_gb <= 8:
            recommended_model = "qwen3:8b"
            max_supported_model = "qwen3:8b"
        elif ram_gb <= 16:
            recommended_model = "qwen3:8b"
            max_supported_model = "qwen3:8b"
        else:
            recommended_model = "gemma3:12b"
            max_supported_model = "gemma3:12b"

        # Safe and heavy model tags discovery based on RAM
        installed_names = cls.get_installed_model_names()
        safe_models = []
        heavy_models = []
        for name in installed_names:
            meta = cls.get_model_metadata(name)
            if meta["size_gb"] > ram_gb:
                heavy_models.append(name)
            else:
                safe_models.append(name)

        return {
            "cpu": cpu_brand,
            "ram_gb": ram_gb,
            "recommended_model": recommended_model,
            "max_supported_model": max_supported_model,
            "safe_models": safe_models,
            "heavy_models": heavy_models
        }

    @classmethod
    def get_installed_model_names(cls) -> List[str]:
        try:
            res = httpx.get(f"{cls.OLLAMA_BASE_URL}/api/tags", timeout=2.0)
            if res.status_code == 200:
                models_data = res.json().get("models", [])
                return [m.get("name") for m in models_data]
        except Exception:
            pass
        # Fallback standard model names if Ollama is offline
        return ["qwen2.5:1.5b", "qwen2.5:7b", "qwen3:8b", "deepseek-r1:8b", "gemma3:12b"]

    @classmethod
    def _get_basic_hardware_limits(cls) -> tuple:
        try:
            ram_bytes = psutil.virtual_memory().total
            ram_gb = round(ram_bytes / (1024 ** 3))
        except Exception:
            ram_gb = 8

        if ram_gb <= 8:
            recommended_model = "qwen3:8b"
        elif ram_gb <= 16:
            recommended_model = "qwen3:8b"
        else:
            recommended_model = "gemma3:12b"
        return ram_gb, recommended_model

    @classmethod
    def get_model_metadata(cls, name: str) -> Dict[str, Any]:
        # Parse size from name or use defaults
        size_gb = 4.0
        family = "unknown"
        capability = "general"

        name_lower = name.lower()

        # Size detection (order matters - check larger first to avoid false-positives)
        if "1.5b" in name_lower or "1b" in name_lower:
            size_gb = 1.2
            capability = "fast"
        elif "3b" in name_lower:
            size_gb = 2.5
            capability = "fast"
        elif "4b" in name_lower or "4.4b" in name_lower:
            size_gb = 3.0
            capability = "balanced"
        elif "7b" in name_lower:
            size_gb = 5.0
            capability = "balanced"
        elif "8b" in name_lower:
            size_gb = 6.0
            capability = "balanced"
        elif "12b" in name_lower or "14b" in name_lower:
            size_gb = 10.0
            capability = "expert"
        elif "27b" in name_lower or "32b" in name_lower:
            size_gb = 22.0
            capability = "expert"
        elif "70b" in name_lower:
            size_gb = 40.0
            capability = "expert"

        # Family detection
        if "deepseek" in name_lower:
            family = "deepseek"
            capability = "reasoning"
        elif "gemma" in name_lower:
            family = "gemma"
        elif "llama" in name_lower:
            family = "llama"
        elif "qwen" in name_lower:
            family = "qwen"
        elif "mistral" in name_lower:
            family = "mistral"
        elif "phi" in name_lower:
            family = "phi"

        ram_gb, recommended_model = cls._get_basic_hardware_limits()

        return {
            "name": name,
            "size_gb": size_gb,
            "family": family,
            "capability": capability,
            "recommended": name == recommended_model,
            "safe": size_gb <= ram_gb,
            "heavy": size_gb > ram_gb
        }

    @classmethod
    def get_installed_models(cls) -> List[Dict[str, Any]]:
        names = cls.get_installed_model_names()
        return [cls.get_model_metadata(name) for name in names]

    @classmethod
    def get_provider_health(cls) -> Dict[str, Any]:
        # 1. Ollama status
        ollama_status = "offline"
        try:
            # Query /api/tags first to check if server is online
            tags_res = httpx.get(f"{cls.OLLAMA_BASE_URL}/api/tags", timeout=2.0)
            if tags_res.status_code == 200:
                # Use a dummy model name to get an instant response without triggering model load lag
                gen_res = httpx.post(
                    f"{cls.OLLAMA_BASE_URL}/api/generate",
                    json={"model": "health-check-ping-dummy", "prompt": "ping", "stream": False},
                    timeout=2.0
                )
                if gen_res.status_code in (200, 400, 404):
                    ollama_status = "connected"
        except Exception:
            pass



        # 2. OpenAI status
        openai_key = os.environ.get("OPENAI_API_KEY")
        openai_status = "connected" if openai_key and len(openai_key) > 5 else "missing_key"

        # 3. Anthropic status
        anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
        anthropic_status = "connected" if anthropic_key and len(anthropic_key) > 5 else "missing_key"

        return {
            "ollama": ollama_status,
            "openai": openai_status,
            "anthropic": anthropic_status
        }
