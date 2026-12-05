# from datetime import datetime
# from flask import render_template, request
# from run import app
# from wxcloudrun.dao import delete_counterbyid, query_counterbyid, insert_counter, update_counterbyid
# from wxcloudrun.model import Counters
# from wxcloudrun.response import make_succ_empty_response, make_succ_response, make_err_response
from datetime import datetime
import base64                          # <-- 新增这行
from flask import render_template, request, jsonify  # <-- 在 request 后面加上 jsonify
from run import app
from wxcloudrun.dao import delete_counterbyid, query_counterbyid, insert_counter, update_counterbyid
from wxcloudrun.model import Counters
from wxcloudrun.response import make_succ_empty_response, make_succ_response, make_err_response


@app.route('/')
def index():
    """
    :return: 返回index页面
    """
    return render_template('index.html')


@app.route('/api/count', methods=['POST'])
def count():
    """
    :return:计数结果/清除结果
    """

    # 获取请求体参数
    params = request.get_json()

    # 检查action参数
    if 'action' not in params:
        return make_err_response('缺少action参数')

    # 按照不同的action的值，进行不同的操作
    action = params['action']

    # 执行自增操作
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

    # 执行清0操作
    elif action == 'clear':
        delete_counterbyid(1)
        return make_succ_empty_response()

    # action参数错误
    else:
        return make_err_response('action参数错误')


@app.route('/api/count', methods=['GET'])
def get_count():
    """
    :return: 计数的值
    """
    counter = Counters.query.filter(Counters.id == 1).first()
    return make_succ_response(0) if counter is None else make_succ_response(counter.count)

# ================= 新增的 OCR 接口 =================

@app.route('/api/ocr', methods=['POST'])
def ocr_pdf():
    try:
        # ================= 调试日志 =================
        print("=== 收到上传请求 ===")
        print("Content-Type:", request.headers.get('Content-Type'))
        print("Files 里的键:", list(request.files.keys()))
        print("Form 里的键:", list(request.form.keys()))
        print("原始数据长度:", len(request.data))
        # ============================================

        if 'file' not in request.files:
            # 返回更详细的错误信息给小程序端
            return jsonify({
                "code": 400, 
                "msg": "没有接收到文件",
                "debug_files": list(request.files.keys()),
                "debug_content_type": request.headers.get('Content-Type', '')
            }), 400
        
        file = request.files['file']
        
        # 1. 获取小程序传来的 JSON 数据
        data = request.get_json()
        if not data or 'fileBase64' not in data:
            return jsonify({"code": 400, "msg": "没有接收到文件"}), 400
        
        # 2. 提取 Base64 数据并解码
        base64_str = data['fileBase64']
        # 如果带有类似 data:application/pdf;base64, 的前缀，需要去掉
        if ',' in base64_str:
            base64_str = base64_str.split(',')[1]
            
        pdf_bytes = base64.b64decode(base64_str)
        
        # 3. 计算文件大小并打印到云端日志（测试用）
        file_size = len(pdf_bytes)
        print(f"成功接收到 PDF，大小：{file_size} 字节")
        
        # 4. 返回假数据给小程序
        return jsonify({
            "code": 200,
            "msg": "解析成功（假数据）",
            "data": {
                "text": f"云端接收成功！\n接收到的文件大小: {file_size} 字节。\n接下来就可以在这个接口里接入真正的 OCR 模型了！"
            }
        })

    except Exception as e:
        # 打印错误日志方便排查
        print("解析报错：", str(e))
        return jsonify({"code": 500, "msg": f"服务器内部错误: {str(e)}"}), 500
