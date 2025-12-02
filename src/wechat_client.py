import logging
import time
from wcferry import Wcf, WxMsg
from .utils import split_text

class WeChatClient:
    def __init__(self):
        self.wcf = Wcf()
        self.wcf.enable_receiving_msg()
        self.self_wxid = self.wcf.get_self_wxid()
        logging.info(f"WeChat Client started. Self WXID: {self.self_wxid}")

    def get_messages(self):
        """
        Yields messages from WeChat.
        """
        while self.wcf.is_receiving_msg():
            try:
                msg = self.wcf.get_msg()
                if msg:
                    yield msg
            except Exception as e:
                logging.error(f"Error receiving message: {e}")
                time.sleep(1)

    def send_text(self, receiver, text):
        """
        Send text message, splitting if necessary.
        """
        chunks = split_text(text)
        for chunk in chunks:
            try:
                self.wcf.send_text(chunk, receiver)
                time.sleep(0.5) # Avoid rate limit
            except Exception as e:
                logging.error(f"Error sending text to {receiver}: {e}")

    def send_image(self, receiver, path):
        """
        Send image.
        """
        try:
            self.wcf.send_image(path, receiver)
        except Exception as e:
            logging.error(f"Error sending image to {receiver}: {e}")

    def get_user_name(self, wxid):
        return self.wcf.get_info_by_wxid(wxid).get("name", "Unknown")
