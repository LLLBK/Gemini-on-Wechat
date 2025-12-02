import json
import os
import logging

# Default config
DEFAULT_CONFIG = {
    "gemini_api_key": "",
    "text_model": {
        "name": "gemini-3-pro-preview",
        "temperature": 1.0,
        "thinking_level": "high",
        "max_output_tokens": 65536,
        "top_p": 0.95
    },
    "image_model": {
        "name": "gemini-3-pro-image-preview",
        "temperature": 1.0,
        "resolution": "1k",
        "max_output_tokens": 32768,
        "top_p": 0.95
    },
    "safety_model": {
        "name": "gemini-2.5-flash"
    }
}

class Config:
    def __init__(self):
        self.config_path = os.path.join(os.path.dirname(__file__), "..", "config", "config.json")
        self.data = DEFAULT_CONFIG.copy()
        self.load()

    def load(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    user_config = json.load(f)
                    self._merge_config(self.data, user_config)
                logging.info(f"Loaded config from {self.config_path}")
            except Exception as e:
                logging.error(f"Error loading config: {e}")
        else:
            logging.warning(f"Config file not found at {self.config_path}, using defaults")

    def _merge_config(self, default, user):
        for k, v in user.items():
            if isinstance(v, dict) and k in default and isinstance(default[k], dict):
                self._merge_config(default[k], v)
            else:
                default[k] = v

    def get(self, key, default=None):
        return self.data.get(key, default)

    def __getitem__(self, item):
        return self.data.get(item)

conf = Config()
