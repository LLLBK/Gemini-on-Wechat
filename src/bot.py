import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from .gemini_client import GeminiClient
from .wechat_client import WeChatClient
from .session_manager import SessionManager
from .config import conf

class GeminiBot:
    def __init__(self):
        self.gemini = GeminiClient()
        self.wechat = WeChatClient()
        self.sessions = SessionManager()
        self.executor = ThreadPoolExecutor(max_workers=10)
        self.temp_dir = os.path.join(os.path.dirname(__file__), "..", "logs", "temp")
        if not os.path.exists(self.temp_dir):
            os.makedirs(self.temp_dir)

    def run(self):
        logging.info("GeminiBot started. Listening for messages...")
        for msg in self.wechat.get_messages():
            # Filter own messages
            if msg.from_group():
                # Handle group messages if needed (check @)
                # For now, let's focus on 1-on-1 or treat group same
                pass
            
            if msg.sender == self.wechat.self_wxid:
                continue

            self.executor.submit(self.process_message, msg)

    def process_message(self, msg):
        try:
            sender = msg.sender
            session = self.sessions.get_session(sender)
            
            msg_type = msg.type
            
            # Text Message
            if msg_type == 1:
                content = msg.content.strip()
                
                # Command: Clear History
                if content == "清空对话":
                    session.clear_history()
                    self.wechat.send_text(sender, "对话已清空。")
                    return

                # Check Sensitivity
                if self.gemini.check_sensitivity(content):
                    self.wechat.send_text(sender, "抱歉，您的请求涉及敏感内容，无法回答。")
                    return

                # Check Intent (Text vs Image)
                # If buffer has images, it's Multimodal (Text model)
                # If buffer empty, check intent
                intent = "TEXT"
                if not session.buffer:
                    intent = self.gemini.classify_intent(content)
                
                if intent == "IMAGE":
                    self.wechat.send_text(sender, "正在为您生成图片，请稍候...")
                    result = self.gemini.generate_image(content)
                    if result["type"] == "image":
                        self.wechat.send_image(sender, result["content"])
                    else:
                        self.wechat.send_text(sender, result["content"])
                else:
                    # Text/Multimodal
                    # Add user message to history
                    # Note: We don't add buffer files to history here, they are added during generation
                    # But we should probably track them? 
                    # For now, GeminiClient handles buffer injection into the prompt.
                    
                    # Send "Thinking" status?
                    # self.wechat.send_text(sender, "正在思考...") 
                    
                    response = self.gemini.generate_text(session, content)
                    
                    if response["type"] == "text":
                        self.wechat.send_text(sender, response["content"])
                        # Update history
                        session.add_message("user", content)
                        session.add_message("model", response["content"])
                        # Clear buffer after successful turn
                        session.clear_buffer()
                    else:
                        self.wechat.send_text(sender, "发生错误。")

            # Image Message
            elif msg_type == 3:
                # Download image
                file_name = f"{msg.id}.jpg"
                save_path = os.path.join(self.temp_dir, file_name)
                ret = self.wechat.wcf.download_image(msg.id, self.temp_dir, file_name)
                # Wait for download? Wcf usually returns path or bool.
                # Assuming it saves to save_path
                
                if os.path.exists(save_path):
                    session.add_file(save_path)
                    self.wechat.send_text(sender, "收到图片，请继续发送文字指令。")
                else:
                    self.wechat.send_text(sender, "图片接收失败。")

            # File Message (49) - Optional, similar to image
            # ...

        except Exception as e:
            logging.error(f"Error processing message from {msg.sender}: {e}")
            self.wechat.send_text(msg.sender, "系统处理出错。")
