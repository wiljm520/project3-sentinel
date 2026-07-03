from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from scanner.core.scanner import scan_text, MLDetector
from scanner.models.orm import ScanJob, SensitiveFinding, Base, SessionLocal, engine
from fastapi.responses import HTMLResponse
import pymysql
import os
from urllib.parse import urlparse


app = FastAPI()
Base.metadata.create_all(bind=engine)

# 初始化 MLDetector（加载已训练的模型）
ml_detector = MLDetector()
try:
    # 触发模型加载
    ml_detector.predict(["test"])
    print("[MLDetector] Model loaded successfully.")
except FileNotFoundError:
    print("[Warning] ML model not found, will only use regex scanning.")
    ml_detector = None

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------- 真实扫描函数 ----------
def real_git_scan(repo_url: str) -> list:
    from pydriller import Repository
    findings = []
    try:
        for commit in Repository(repo_url).traverse_commits():
            for modified_file in commit.modified_files:
                source_bytes = modified_file.source_code
                if not source_bytes:
                    continue
                if isinstance(source_bytes, bytes):
                    try:
                        text = source_bytes.decode('utf-8')
                    except UnicodeDecodeError:
                        try:
                            text = source_bytes.decode('utf-16-le')
                        except:
                            text = source_bytes.decode('latin-1')
                else:
                    text = source_bytes
                file_findings = scan_text(text, ml_detector)
                for f in file_findings:
                    f["file"] = modified_file.new_path
                    findings.append(f)
    except Exception as e:
        print(f"[Git Scan Error] {e}")
    return findings

def real_db_scan(connection_string: str, table: str) -> list:
    """
    扫描数据库表中的每一列
    connection_string 格式: mysql://user:password@host:port/database
    """
    findings = []
    try:
        # 解析连接字符串
        parsed = urlparse(connection_string)
        user = parsed.username
        password = parsed.password
        host = parsed.hostname
        port = parsed.port or 3306
        database = parsed.path.lstrip('/')

        conn = pymysql.connect(host=host, port=port, user=user, password=password,
                               database=database, charset='utf8mb4')
        cursor = conn.cursor()

        # 获取所有列
        cursor.execute(
            "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
            (database, table)
        )
        columns = [row[0] for row in cursor.fetchall()]

        # 对每一列采样前100行数据进行扫描
        for col in columns:
            cursor.execute(f"SELECT `{col}` FROM `{table}` LIMIT 100")
            rows = cursor.fetchall()
            for row in rows:
                if row[0] is None:
                    continue
                text = str(row[0])
                # 使用正则+ML扫描
                from scanner.core.scanner import scan_text
                detections = scan_text(text, ml_detector)
                for d in detections:
                    d["column"] = f"{table}.{col}"
                    findings.append(d)
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[DB Scan Error] {e}")
    return findings

@app.get("/", response_class=HTMLResponse)
def index():
    with open("scanner/api/templates/index.html", "r", encoding="utf-8") as f:
        return f.read()

# ---------- API 路由 ----------
@app.post("/scan/git")
def scan_git(repo_url: str, db: Session = Depends(get_db)):
    job = ScanJob(scan_type="git", target=repo_url, status="running")
    db.add(job)
    db.commit()
    findings = real_git_scan(repo_url)
    for f in findings:
        finding = SensitiveFinding(
            job_id=job.id,
            source=f.get("file", "unknown"),
            data_sample=f.get("data_sample", ""),
            pattern_type=f.get("pattern_type", "unknown"),
            confidence=f.get("confidence", 0)
        )
        db.add(finding)
    job.status = "completed"
    db.commit()
    return {"job_id": job.id, "findings_count": len(findings)}

@app.post("/scan/database")
def scan_database(connection_string: str, table: str, db: Session = Depends(get_db)):
    job = ScanJob(scan_type="database", target=connection_string, status="running")
    db.add(job)
    db.commit()
    findings = real_db_scan(connection_string, table)
    for f in findings:
        finding = SensitiveFinding(
            job_id=job.id,
            source=f["column"],
            data_sample=f["sample"],
            pattern_type=f["type"],
            confidence=f["confidence"]
        )
        db.add(finding)
    job.status = "completed"
    db.commit()
    return {"job_id": job.id, "findings_count": len(findings)}

@app.get("/findings")
def list_findings(job_id: int = None, db: Session = Depends(get_db)):
    query = db.query(SensitiveFinding)
    if job_id:
        query = query.filter(SensitiveFinding.job_id == job_id)
    return query.all()

@app.post("/findings/{finding_id}/confirm")
def confirm_finding(finding_id: int, db: Session = Depends(get_db)):
    finding = db.query(SensitiveFinding).get(finding_id)
    if not finding:
        raise HTTPException(404)
    # 互斥：确认时清除误报标志
    finding.is_confirmed = True
    finding.is_false_positive = False
    db.commit()
    return {"status": "confirmed"}

@app.post("/findings/{finding_id}/false-positive")
def mark_false_positive(finding_id: int, db: Session = Depends(get_db)):
    finding = db.query(SensitiveFinding).get(finding_id)
    if not finding:
        raise HTTPException(404)
    # 互斥：误报时清除确认标志
    finding.is_false_positive = True
    finding.is_confirmed = False
    db.commit()
    return {"status": "marked as false positive"}