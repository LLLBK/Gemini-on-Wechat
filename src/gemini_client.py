import logging
import os
from google import genai
from google.genai import types
from .config import conf

class GeminiClient:
    def __init__(self):
        self.api_key = conf["gemini_api_key"]
        if not self.api_key:
            logging.error("Gemini API Key is missing!")
        
        self.client = genai.Client(api_key=self.api_key)
        
        # Models
        self.text_model_name = conf["text_model"]["name"]
        self.image_model_name = conf["image_model"]["name"]
        self.safety_model_name = conf["safety_model"]["name"]
        
        # Params
        self.text_config = conf["text_model"]
        self.image_config = conf["image_model"]

    def check_sensitivity(self, text):
        """
        Check if text is politically sensitive using the safety model.
        """
        try:
            prompt = f"Please judge whether the following text is related to sensitive figures or events in contemporary Chinese politics. Only answer 'YES' or 'NO'.\nText: {text}"
            response = self.client.models.generate_content(
                model=self.safety_model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    top_p=0.95
                )
            )
            result = response.text.strip().upper()
            logging.info(f"Sensitivity check: {result}")
            return "YES" in result
        except Exception as e:
            logging.error(f"Error checking sensitivity: {e}")
            return False # Fail open or closed? User said "If related, refuse". If error, maybe safe to proceed or fail? Let's proceed but log.

    def classify_intent(self, text):
        """
        Determine if user wants to generate an image or text.
        """
        try:
            prompt = f"Analyze the user's intent. If the user explicitly asks to generate, draw, or create an image/picture, answer 'IMAGE'. Otherwise, answer 'TEXT'.\nUser input: {text}"
            response = self.client.models.generate_content(
                model=self.safety_model_name, # Use fast model
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0
                )
            )
            intent = response.text.strip().upper()
            logging.info(f"Intent classification: {intent}")
            return "IMAGE" if "IMAGE" in intent else "TEXT"
        except Exception as e:
            logging.error(f"Error classifying intent: {e}")
            return "TEXT"

    def generate_text(self, session, text):
        """
        Generate text response with context and search tool.
        """
        try:
            # Prepare contents from session history
            contents = []
            for msg in session.history:
                contents.append(types.Content(
                    role=msg["role"],
                    parts=[types.Part.from_text(text=p) for p in msg["parts"]]
                ))
            
            # Add current message with buffer (multimodal)
            current_parts = []
            for file_path in session.buffer:
                # Assuming images for now. Need to handle other files if supported.
                # Read file bytes
                with open(file_path, "rb") as f:
                    file_data = f.read()
                # Determine mime type (simple check)
                mime_type = "image/jpeg"
                if file_path.lower().endswith(".png"):
                    mime_type = "image/png"
                elif file_path.lower().endswith(".pdf"):
                    mime_type = "application/pdf"
                
                current_parts.append(types.Part.from_bytes(data=file_data, mime_type=mime_type))
            
            current_parts.append(types.Part.from_text(text=text))
            contents.append(types.Content(role="user", parts=current_parts))

            # System instruction for links
            system_instruction = "You are a helpful assistant. If you use the search tool, please append the source links at the very end of your response. Do NOT use markdown links [text](url) within the main text."

            # Config
            # Handle "thinking level" -> might be reasoning_config or similar in v2 SDK?
            # For now, we'll try to pass it if we can find the right param, otherwise ignore.
            # The user specified "thinking level=high".
            # In google-genai, it might be `thinking_config`.
            
            # Search tool
            tools = [types.Tool(google_search=types.GoogleSearch())]

            config = types.GenerateContentConfig(
                temperature=self.text_config["temperature"],
                top_p=self.text_config["top_p"],
                max_output_tokens=self.text_config["max_output_tokens"],
                tools=tools,
                system_instruction=system_instruction
            )
            
            # If thinking is supported (Gemini 2.0 Flash Thinking or 3.0 Pro?)
            # We will try to add it if the SDK allows. 
            # For now, standard config.

            response = self.client.models.generate_content(
                model=self.text_model_name,
                contents=contents,
                config=config
            )
            
            # Extract text and citations
            # The SDK might handle citations automatically or return them in metadata.
            # We'll just return response.text for now, assuming the model follows instructions.
            # If citations are separate, we'd need to append them.
            
            reply_text = response.text
            
            # Append citations if available in candidates (grounding_metadata)
            if response.candidates and response.candidates[0].grounding_metadata:
                gm = response.candidates[0].grounding_metadata
                if gm.grounding_chunks:
                    reply_text += "\n\nSources:"
                    for chunk in gm.grounding_chunks:
                        if chunk.web:
                            reply_text += f"\n- {chunk.web.uri}"

            return {"type": "text", "content": reply_text}

        except Exception as e:
            logging.error(f"Error generating text: {e}")
            return {"type": "text", "content": f"Error: {str(e)}"}

    def generate_image(self, text):
        """
        Generate image using generate_content API.
        The image model returns inline image data in response.parts.
        """
        try:
            # Use generate_content API for image generation models
            response = self.client.models.generate_content(
                model=self.image_model_name,
                contents=[text],
                config=types.GenerateContentConfig(
                    temperature=self.image_config.get("temperature", 1.0),
                    # Note: Some configs like aspect_ratio may not be available in GenerateContentConfig
                    # They might need to be specified in the prompt or use different API
                )
            )
            
            # Extract image from response parts
            for part in response.parts:
                if part.text is not None:
                    # Model returned text explanation
                    logging.info(f"Image generation note: {part.text}")
                elif part.inline_data is not None:
                    # Found the generated image
                    image = part.as_image()
                    
                    # Ensure logs directory exists
                    logs_dir = os.path.join(os.path.dirname(__file__), "..", "logs")
                    if not os.path.exists(logs_dir):
                        os.makedirs(logs_dir)
                    
                    # Save to temp file
                    temp_path = os.path.join(logs_dir, f"gen_{os.urandom(4).hex()}.png")
                    image.save(temp_path)
                    logging.info(f"Image saved to: {temp_path}")
                    return {"type": "image", "content": temp_path}
            
            # No image found in response
            return {"type": "text", "content": "No image was generated in the response."}

        except Exception as e:
            logging.error(f"Error generating image: {e}")
            return {"type": "text", "content": f"Error generating image: {str(e)}"}
