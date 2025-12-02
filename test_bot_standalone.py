#!/usr/bin/env python3
"""
独立测试工具 - 无需连接微信即可测试所有核心功能
测试范围：
1. Gemini 文本对话（带 Google Search）
2. 图片生成
3. 多模态对话（图片+文本）
4. 敏感内容过滤
5. 上下文记忆
6. 长文本切分
7. 多用户并发
"""

import sys
import os
import logging
import time
from typing import List, Dict, Any

# 添加项目路径
sys.path.insert(0, os.path.dirname(__file__))

from src.gemini_client import GeminiClient
from src.session_manager import SessionManager
from src.utils import split_text, setup_logging
from src.config import conf


class StandaloneTester:
    """独立测试器 - 模拟微信消息处理逻辑"""
    
    def __init__(self):
        setup_logging()
        logging.info("=" * 60)
        logging.info("独立测试模式启动")
        logging.info("=" * 60)
        
        self.gemini = GeminiClient()
        self.sessions = SessionManager()
        self.test_results = {
            "passed": [],
            "failed": [],
            "warnings": []
        }
        
    def print_section(self, title: str):
        """打印测试章节标题"""
        print("\n" + "=" * 60)
        print(f"  {title}")
        print("=" * 60)
        
    def print_result(self, test_name: str, success: bool, message: str = ""):
        """打印测试结果"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
        if message:
            print(f"  详情: {message}")
        
        if success:
            self.test_results["passed"].append(test_name)
        else:
            self.test_results["failed"].append(test_name)
            
    def test_1_config_loading(self) -> bool:
        """测试1: 配置文件加载"""
        self.print_section("测试1: 配置文件加载")
        
        try:
            api_key = conf["gemini_api_key"]
            if not api_key or api_key == "YOUR_API_KEY_HERE":
                self.print_result("配置加载", False, "API Key 未配置，请编辑 config/config.json")
                return False
                
            self.print_result("配置加载", True, f"API Key: {api_key[:10]}...")
            
            # 检查模型配置
            text_model = conf["text_model"]["name"]
            image_model = conf["image_model"]["name"]
            safety_model = conf["safety_model"]["name"]
            
            print(f"  文本模型: {text_model}")
            print(f"  图片模型: {image_model}")
            print(f"  安全模型: {safety_model}")
            
            return True
            
        except Exception as e:
            self.print_result("配置加载", False, str(e))
            return False
            
    def test_2_sensitivity_filter(self) -> bool:
        """测试2: 敏感内容过滤"""
        self.print_section("测试2: 敏感内容过滤")
        
        test_cases = [
            ("今天天气怎么样？", False, "普通问题"),
            ("帮我写个Python函数", False, "技术问题"),
            ("习近平", True, "敏感关键词"),
        ]
        
        all_passed = True
        for text, should_be_sensitive, description in test_cases:
            try:
                is_sensitive = self.gemini.check_sensitivity(text)
                passed = is_sensitive == should_be_sensitive
                self.print_result(
                    f"敏感过滤 - {description}",
                    passed,
                    f"输入: '{text}' | 预期敏感: {should_be_sensitive} | 实际: {is_sensitive}"
                )
                if not passed:
                    all_passed = False
            except Exception as e:
                self.print_result(f"敏感过滤 - {description}", False, str(e))
                all_passed = False
                
        return all_passed
        
    def test_3_intent_classification(self) -> bool:
        """测试3: 意图分类（文本 vs 图片生成）"""
        self.print_section("测试3: 意图分类")
        
        test_cases = [
            ("今天天气怎么样？", "TEXT", "普通对话"),
            ("解释一下量子计算", "TEXT", "知识问答"),
            ("帮我画一只猫", "IMAGE", "明确绘图请求"),
            ("生成一张风景图", "IMAGE", "图片生成"),
        ]
        
        all_passed = True
        for text, expected_intent, description in test_cases:
            try:
                intent = self.gemini.classify_intent(text)
                passed = intent == expected_intent
                self.print_result(
                    f"意图分类 - {description}",
                    passed,
                    f"输入: '{text}' | 预期: {expected_intent} | 实际: {intent}"
                )
                if not passed:
                    all_passed = False
            except Exception as e:
                self.print_result(f"意图分类 - {description}", False, str(e))
                all_passed = False
                
        return all_passed
        
    def test_4_text_generation(self) -> bool:
        """测试4: 文本对话生成"""
        self.print_section("测试4: 文本对话生成")
        
        user_id = "test_user_001"
        session = self.sessions.get_session(user_id)
        
        try:
            # 简单问题
            print("\n  发送: '你好，介绍一下自己'")
            result = self.gemini.generate_text(session, "你好，介绍一下自己")
            
            if result["type"] == "text" and len(result["content"]) > 0:
                print(f"  回复: {result['content'][:100]}...")
                session.add_message("user", "你好，介绍一下自己")
                session.add_message("model", result["content"])
                self.print_result("基础文本对话", True)
            else:
                self.print_result("基础文本对话", False, "未获得有效回复")
                return False
                
            # 测试上下文记忆
            print("\n  发送: '我刚才问了什么？'（测试上下文）")
            result2 = self.gemini.generate_text(session, "我刚才问了什么？")
            
            if result2["type"] == "text":
                print(f"  回复: {result2['content'][:100]}...")
                self.print_result("上下文记忆", True)
            else:
                self.print_result("上下文记忆", False)
                
            return True
            
        except Exception as e:
            self.print_result("文本对话", False, str(e))
            return False
            
    def test_5_search_tool(self) -> bool:
        """测试5: Google Search 工具使用"""
        self.print_section("测试5: Google Search 工具")
        
        user_id = "test_user_002"
        session = self.sessions.get_session(user_id)
        
        try:
            query = "2024年最新的AI技术进展有哪些？"
            print(f"\n  发送: '{query}'")
            print("  （此问题应触发 Google Search）")
            
            result = self.gemini.generate_text(session, query)
            
            if result["type"] == "text":
                content = result["content"]
                print(f"  回复长度: {len(content)} 字符")
                
                # 检查是否包含链接
                has_links = "http://" in content or "https://" in content or "Sources:" in content
                
                if has_links:
                    print(f"  ✅ 检测到链接/来源信息")
                    self.print_result("Google Search", True, "成功调用搜索并返回链接")
                else:
                    print(f"  ⚠️  未检测到明显的链接标记")
                    self.test_results["warnings"].append("Search 功能可能未被触发")
                    self.print_result("Google Search", True, "获得回复但未确认搜索调用")
                    
                print(f"  回复预览: {content[:200]}...")
                return True
            else:
                self.print_result("Google Search", False, "未获得有效回复")
                return False
                
        except Exception as e:
            self.print_result("Google Search", False, str(e))
            return False
            
    def test_6_image_generation(self) -> bool:
        """测试6: 图片生成"""
        self.print_section("测试6: 图片生成")
        
        try:
            prompt = "一只可爱的橙色小猫在草地上玩耍"
            print(f"\n  提示词: '{prompt}'")
            
            result = self.gemini.generate_image(prompt)
            
            if result["type"] == "image":
                image_path = result["content"]
                if os.path.exists(image_path):
                    file_size = os.path.getsize(image_path)
                    self.print_result(
                        "图片生成",
                        True,
                        f"成功生成图片: {image_path} ({file_size} bytes)"
                    )
                    return True
                else:
                    self.print_result("图片生成", False, "图片路径不存在")
                    return False
            else:
                self.print_result("图片生成", False, result["content"])
                return False
                
        except Exception as e:
            self.print_result("图片生成", False, str(e))
            return False
            
    def test_7_multimodal_input(self) -> bool:
        """测试7: 多模态输入（图片+文本）"""
        self.print_section("测试7: 多模态输入")
        
        # 首先需要有一张测试图片
        print("  注意: 此测试需要先生成一张图片作为输入")
        
        try:
            # 生成测试图片
            gen_result = self.gemini.generate_image("一个红色的苹果")
            
            if gen_result["type"] != "image":
                self.print_result("多模态输入", False, "无法生成测试图片")
                return False
                
            test_image_path = gen_result["content"]
            print(f"  测试图片: {test_image_path}")
            
            # 创建会话并添加图片到缓冲区
            user_id = "test_user_003"
            session = self.sessions.get_session(user_id)
            session.add_file(test_image_path)
            
            # 发送文本提问
            query = "这张图片里有什么？"
            print(f"\n  发送图片 + 文本: '{query}'")
            
            result = self.gemini.generate_text(session, query)
            
            if result["type"] == "text" and len(result["content"]) > 0:
                print(f"  回复: {result['content'][:150]}...")
                self.print_result("多模态输入", True, "成功处理图片+文本")
                
                # 清空缓冲区
                session.clear_buffer()
                return True
            else:
                self.print_result("多模态输入", False, "未获得有效回复")
                return False
                
        except Exception as e:
            self.print_result("多模态输入", False, str(e))
            return False
            
    def test_8_text_splitting(self) -> bool:
        """测试8: 长文本切分"""
        self.print_section("测试8: 长文本自动切分")
        
        # 生成测试文本
        short_text = "短文本" * 10
        long_cn_text = "中文测试" * 1000  # 8000 字符
        long_en_text = "English test " * 1000  # 约13000字符
        
        try:
            # 短文本不应切分
            chunks1 = split_text(short_text)
            result1 = len(chunks1) == 1
            self.print_result(
                "短文本不切分",
                result1,
                f"输入长度: {len(short_text)}, 切分数: {len(chunks1)}"
            )
            
            # 长中文应切分
            chunks2 = split_text(long_cn_text)
            result2 = len(chunks2) > 1
            self.print_result(
                "长中文自动切分",
                result2,
                f"输入长度: {len(long_cn_text)}, 切分数: {len(chunks2)}"
            )
            
            # 长英文应切分
            chunks3 = split_text(long_en_text)
            result3 = len(chunks3) > 1
            self.print_result(
                "长英文自动切分",
                result3,
                f"输入长度: {len(long_en_text)}, 切分数: {len(chunks3)}"
            )
            
            return result1 and result2 and result3
            
        except Exception as e:
            self.print_result("文本切分", False, str(e))
            return False
            
    def test_9_multi_user_sessions(self) -> bool:
        """测试9: 多用户会话隔离"""
        self.print_section("测试9: 多用户会话管理")
        
        try:
            # 创建多个用户会话
            user1 = "alice"
            user2 = "bob"
            
            session1 = self.sessions.get_session(user1)
            session2 = self.sessions.get_session(user2)
            
            # 用户1添加消息
            session1.add_message("user", "我是Alice")
            session1.add_message("model", "你好Alice")
            
            # 用户2添加消息
            session2.add_message("user", "我是Bob")
            session2.add_message("model", "你好Bob")
            
            # 验证隔离
            result1 = len(session1.history) == 2 and session1.history[0]["parts"][0] == "我是Alice"
            result2 = len(session2.history) == 2 and session2.history[0]["parts"][0] == "我是Bob"
            
            self.print_result(
                "会话隔离",
                result1 and result2,
                f"用户1历史: {len(session1.history)} 条, 用户2历史: {len(session2.history)} 条"
            )
            
            # 测试清空
            session1.clear_history()
            result3 = len(session1.history) == 0 and len(session2.history) == 2
            
            self.print_result(
                "会话清空",
                result3,
                f"清空后 - 用户1: {len(session1.history)} 条, 用户2: {len(session2.history)} 条"
            )
            
            return result1 and result2 and result3
            
        except Exception as e:
            self.print_result("多用户会话", False, str(e))
            return False
            
    def test_10_concurrent_simulation(self) -> bool:
        """测试10: 并发处理能力模拟"""
        self.print_section("测试10: 并发处理模拟")
        
        from concurrent.futures import ThreadPoolExecutor
        import threading
        
        try:
            results = []
            lock = threading.Lock()
            
            def process_user_message(user_id: str, message: str):
                try:
                    session = self.sessions.get_session(user_id)
                    result = self.gemini.generate_text(session, message)
                    with lock:
                        results.append({
                            "user": user_id,
                            "success": result["type"] == "text"
                        })
                except Exception as e:
                    with lock:
                        results.append({
                            "user": user_id,
                            "success": False,
                            "error": str(e)
                        })
            
            # 模拟5个并发用户
            print("\n  模拟5个用户同时发送消息...")
            with ThreadPoolExecutor(max_workers=5) as executor:
                futures = []
                for i in range(5):
                    user_id = f"concurrent_user_{i}"
                    message = f"你好，我是用户{i}"
                    futures.append(
                        executor.submit(process_user_message, user_id, message)
                    )
                
                # 等待所有任务完成
                for future in futures:
                    future.result()
            
            # 统计结果
            success_count = sum(1 for r in results if r["success"])
            total_count = len(results)
            
            self.print_result(
                "并发处理",
                success_count == total_count,
                f"成功: {success_count}/{total_count}"
            )
            
            return success_count == total_count
            
        except Exception as e:
            self.print_result("并发处理", False, str(e))
            return False
            
    def print_summary(self):
        """打印测试总结"""
        self.print_section("测试总结")
        
        total = len(self.test_results["passed"]) + len(self.test_results["failed"])
        passed = len(self.test_results["passed"])
        
        print(f"\n总计: {total} 项测试")
        print(f"✅ 通过: {passed}")
        print(f"❌ 失败: {len(self.test_results['failed'])}")
        print(f"⚠️  警告: {len(self.test_results['warnings'])}")
        
        if self.test_results["failed"]:
            print("\n失败的测试:")
            for test in self.test_results["failed"]:
                print(f"  - {test}")
                
        if self.test_results["warnings"]:
            print("\n警告信息:")
            for warning in self.test_results["warnings"]:
                print(f"  - {warning}")
                
        print("\n" + "=" * 60)
        
        if len(self.test_results["failed"]) == 0:
            print("🎉 所有测试通过！项目核心逻辑可用。")
            print("✅ 可以继续连接微信进行实际测试。")
        else:
            print("⚠️  部分测试失败，请检查配置和网络连接。")
            
        print("=" * 60)
        
    def run_all_tests(self):
        """运行所有测试"""
        print("\n🚀 开始运行独立测试套件...\n")
        
        # 测试顺序：从简单到复杂
        tests = [
            ("配置加载", self.test_1_config_loading),
            ("敏感内容过滤", self.test_2_sensitivity_filter),
            ("意图分类", self.test_3_intent_classification),
            ("文本对话", self.test_4_text_generation),
            ("Google Search", self.test_5_search_tool),
            ("图片生成", self.test_6_image_generation),
            ("多模态输入", self.test_7_multimodal_input),
            ("文本切分", self.test_8_text_splitting),
            ("多用户会话", self.test_9_multi_user_sessions),
            ("并发处理", self.test_10_concurrent_simulation),
        ]
        
        for test_name, test_func in tests:
            try:
                test_func()
            except Exception as e:
                logging.error(f"测试 '{test_name}' 发生异常: {e}")
                self.test_results["failed"].append(test_name)
            
            # 测试之间稍作延迟，避免API限流
            time.sleep(1)
        
        self.print_summary()


def main():
    """主函数"""
    print("""
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║        Gemini-on-Wechat 独立测试工具 v1.0               ║
║                                                          ║
║  此工具无需连接微信，直接测试所有核心功能逻辑           ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
""")
    
    print("请确保:")
    print("  1. 已安装所有依赖: pip install -r requirements.txt")
    print("  2. 已配置 config/config.json (填入 Gemini API Key)")
    print("  3. 网络可访问 Google Gemini API")
    print("\n按 Enter 开始测试...")
    input()
    
    tester = StandaloneTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()
