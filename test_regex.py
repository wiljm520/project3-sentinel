import re
import sys
import os

# 直接加载 scanner 模块
sys.path.insert(0, os.path.dirname(__file__))
from scanner.core.scanner import PATTERNS

# 测试文本
test_text = """API_KEY = 'sk-1234567890abcdef'
password = 'MyP@ssw0rd!'
信用卡号：6222021234567890
手机号：13800138000
邮箱：admin@example.com
身份证：110101199001011234
jwt: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.signature
"""

print("=" * 70)
print("正则模式测试报告")
print("=" * 70)

all_pass = True
for name, pattern in PATTERNS.items():
    try:
        compiled = re.compile(pattern)
        matches = compiled.findall(test_text)
        if matches:
            print(f"\n✅ [{name}] 匹配成功: {matches}")
        else:
            print(f"\n❌ [{name}] 无匹配")
            all_pass = False
        # 打印模式字符串（便于检查转义）
        print(f"   模式: {repr(pattern)}")
    except re.error as e:
        print(f"\n💥 [{name}] 正则语法错误: {e}")
        all_pass = False

print("\n" + "=" * 70)
if all_pass:
    print("🎉 所有正则模式均正确！")
else:
    print("⚠️ 存在未匹配或语法错误的模式，请检查上方输出。")