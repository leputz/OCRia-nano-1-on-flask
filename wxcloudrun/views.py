from datetime import datetime
import base64
import tempfile
import os
from flask import render_template, request, jsonify
from run import app
from wxcloudrun.dao import delete_counterbyid, query_counterbyid, insert_counter, update_counterbyid
from wxcloudrun.model import Counters
from wxcloudrun.response import make_succ_empty_response, make_succ_response, make_err_response

# ================= 引入双引擎依赖 =================
from pypdf import PdfReader  
from io import BytesIO       
from pdf2image import convert_from_bytes  # 将 PDF 转为图片
from PIL import Image
from liteparse import LiteParse, models    # 引入 OCR 引擎

# ================= 全局初始化 OCR 引擎 =================
# 注意：因为在 Dockerfile 中已经执行了 models.pull，这里模型已经存在本地，瞬间就能加载
print("正在初始化 OCRia-nano-1 引擎...", flush=True)
try:
    ocr_engine = LiteParse(
        ocr_backend="ocria-nano",  # 使用轻量级 OCR 模型
        output_format="text",      # 输出纯文本
        ocr_language="eng"         # 默认识别英文，如果有需要可以改成 chi_sim 等
    )
    print("OCR 引擎初始化成功！", flush=True)
except Exception as e:
    print(f"OCR 引擎初始化失败: {e}", flush=True)
    ocr_engine = None

# ================= 原有路由 =================
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/count', methods=['POST'])
def count():
    params = request.get_json()
    if 'action' not in params:
        return make_err_response('缺少action参数')
    action = params['action']
    if action == 'inc':
        counter = query_counterbyid(1)
        if counter is None:
            counter = Counters()
            counter.id = 1
            counter.count = 1
            counter.created_at = datetime.now()
            counter.updated_at = datetime.now()
            insert_counter(counter)
        else:
            counter.id = 1
            counter.count += 1
            counter.updated_at = datetime.now()
            update_counterbyid(counter)
        return make_succ_response(counter.count)
    elif action == 'clear':
        delete_counterbyid(1)
        return make_succ_empty_response()
    else:
        return make_err_response('action参数错误')

@app.route('/api/count', methods=['GET'])
def get_count():
    counter = Counters.query.filter(Counters.id == 1).first()
    return make_succ_response(0) if counter is None else make_succ_response(counter.count)


# ================= 核心：双引擎 OCR 接口 =================
@app.route('/api/ocr', methods=['POST'])
def ocr_pdf():
    print("=== 收到上传请求 ===", flush=True)
    try:
        pdf_bytes = request.data
        if not pdf_bytes:
            return jsonify({"code": 400, "msg": "没有接收到文件数据"}), 400
        
        file_size = len(pdf_bytes)
        print(f"成功接收到文件，大小：{file_size} 字节", flush=True)
        
        # ---------------- 引擎1：尝试原生文本提取 (Fast Path) ----------------
        try:
            pdf_stream = BytesIO(pdf_bytes)
            reader = PdfReader(pdf_stream)
            extracted_text = ""
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    extracted_text += text + "\n"
            
            # 如果提取到的有效字符超过 50 个，说明是电子版 PDF，直接返回
            if len(extracted_text.strip()) > 50:
                print(f"原生 PDF 解析成功，共 {len(reader.pages)} 页，字符数：{len(extracted_text)}", flush=True)
                return jsonify({
                    "code": 200,
                    "msg": "解析成功 (pypdf)",
                    "data": {
                        "text": f"【Parsing Success | Engine: pypdf】\n【解析成功 | 引擎: pypdf】\n\nPages / 页数: {len(reader.pages)} | Size / 大小: {file_size} bytes\n\n--- Content / 提取内容 ---\n{extracted_text[:1000]}..."
                    }
                })
        except Exception as e:
            print(f"pypdf 提取失败，准备切换到 OCR: {e}", flush=True)

        # ---------------- 引擎2：OCR 兜底 (OCR Path) ----------------
        if not ocr_engine:
            return jsonify({"code": 500, "msg": "OCR 引擎未初始化，且 PDF 无文本层"}), 500

        print("判定为扫描件，正在将 PDF 转为图片并启动 OCR...", flush=True)
        
        # 将 PDF 转换为图片 (设置 dpi 为 200 兼顾清晰度和速度)
        images = convert_from_bytes(pdf_bytes, dpi=200)
        ocr_results = []
        
        # liteparse 通常需要读取本地文件路径，所以使用临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp_img:
            for i, img in enumerate(images):
                img.save(tmp_img.name, format='PNG')
                # 调用 OCRia-nano-1 引擎
                result = ocr_engine.parse(tmp_img.name)
                ocr_results.append(result.text)
                print(f"第 {i+1} 页 OCR 完成", flush=True)
        
        os.unlink(tmp_img.name) # 清理临时文件
        final_text = "\n".join(ocr_results)
        
        print(f"OCR 解析成功，总字符数：{len(final_text)}", flush=True)
        return jsonify({
            "code": 200,
            "msg": "解析成功 (OCR)",
            "data": {
                "text": f"【Parsing Success | Engine: OCRia-nano-1】\n【解析成功 | 引擎: OCRia-nano-1】\n\nPages / 页数: {len(images)} | Size / 大小: {file_size} bytes\n\n--- Content / 提取内容 ---\n{final_text[:1000]}..."
            }
        })

    except Exception as e:
        print(f"最终处理报错：{str(e)}", flush=True)
        return jsonify({"code": 500, "msg": f"服务器内部错误: {str(e)}"}), 500