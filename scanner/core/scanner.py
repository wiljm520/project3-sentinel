import re
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
import joblib
import os

# ==================== 正则检测 ====================
PATTERNS = {
    "credit_card": r"\b(?:\d[ -]*?){13,16}\b",
    "id_card": r"\b[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx]\b",
    "api_key": r"(?i)(?:api_?key|secret|token)\s*[:=]\s*['\"]?([a-zA-Z0-9_-]{16,64})['\"]?",
    "phone": r"\b1[3-9]\d{9}\b",
    "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
    "password": r"(?i)(?:password|passwd|pwd)\s*[:=]\s*['\"]?([^\s'\"&;]+)['\"]?",
    "jwt_token": r"eyJ[a-zA-Z0-9_-]{5,}\.[a-zA-Z0-9_-]{5,}\.[a-zA-Z0-9_-]{5,}",
}

def regex_scan(text: str) -> list:
    """使用正则表达式扫描文本，返回发现的敏感信息列表"""
    findings = []
    for pattern_name, pattern in PATTERNS.items():
        matches = re.findall(pattern, text)
        for match in matches:
            # 对于分组模式（如 api_key），取第一个分组
            sample = match if isinstance(match, str) else match[0]
            findings.append({
                "pattern_type": pattern_name,
                "data_sample": sample[:50],
                "confidence": 80  # 正则匹配置信度固定80
            })
    return findings


# ==================== 随机森林分类器 ====================
class MLDetector:
    """基于TF-IDF + 随机森林的敏感文本分类器"""
    def __init__(self, model_path: str = None):
        self.model = None
        self.vectorizer = None
        self.model_path = model_path or os.path.join(
            os.path.dirname(__file__), "sensitive_model.pkl"
        )

    def train(self, texts: list, labels: list):
        """
        训练模型
        :param texts: 文本列表
        :param labels: 标签列表，1表示敏感，0表示非敏感
        """
        self.vectorizer = TfidfVectorizer(max_features=1000, ngram_range=(1, 3))
        X = self.vectorizer.fit_transform(texts)
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X, labels)
        # 保存模型
        joblib.dump((self.vectorizer, self.model), self.model_path)
        print(f"[MLDetector] Model saved to {self.model_path}")

    def predict(self, texts: list) -> list:
        """
        预测文本是否为敏感信息
        :return: 列表，每个元素为字典 {"data_sample": str, "confidence": int}
        """
        if self.model is None:
            if not os.path.exists(self.model_path):
                raise FileNotFoundError(
                    f"Model file {self.model_path} not found. Please train first."
                )
            self.vectorizer, self.model = joblib.load(self.model_path)
        X = self.vectorizer.transform(texts)
        probs = self.model.predict_proba(X)[:, 1]  # 敏感类别的概率
        results = []
        for text, prob in zip(texts, probs):
            if prob > 0.7:  # 阈值
                results.append({
                    "data_sample": text[:50],
                    "confidence": int(prob * 100)
                })
        return results


# ==================== 综合扫描函数 ====================
def scan_text(text: str, ml_detector: MLDetector = None) -> list:
    """
    综合扫描文本：先正则，再用机器学习补充
    """
    findings = regex_scan(text)
    # 如果提供了ML模型，对正则未命中的内容做二次检测
    if ml_detector:
        # 将文本按行分割，对每一行进行ML预测
        lines = text.split('\n')
        ml_results = ml_detector.predict(lines)
        # 合并结果（去重）
        existing_samples = {f["data_sample"] for f in findings}
        for res in ml_results:
            if res["data_sample"] not in existing_samples:
                res["pattern_type"] = "ml_detected"
                findings.append(res)
    return findings