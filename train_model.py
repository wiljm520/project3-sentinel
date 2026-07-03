"""
训练随机森林模型，生成 sensitive_model.pkl
运行方式：python scanner/core/train_model.py
"""
from scanner.core.scanner import MLDetector

# 准备训练数据（示例：少量敏感和非敏感文本）
texts = [
    # 敏感样本（label=1）
    "API_KEY = 'sk-1234567890abcdef'",
    "password = 'MyP@ssw0rd!'",
    "token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0",
    "信用卡号：6222021234567890",
    "手机号：13800138000",
    "邮箱：admin@example.com",
    "身份证：110101199001011234",
    "secret = 'abc123xyz456'",
    # 非敏感样本（label=0）
    "hello world",
    "今天天气不错",
    "SELECT * FROM users",
    "print('Hello')",
    "系统正常运行",
    "CPU使用率: 45%",
    "日志记录完成",
    "配置文件已加载",
]

labels = [1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]

# 训练并保存模型
detector = MLDetector()
detector.train(texts, labels)
print("Training completed.")