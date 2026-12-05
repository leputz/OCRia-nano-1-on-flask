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
    print("=== 收到上传请求 ===", flush=True)
    try:
        # 直接读取原始二进制数据
        pdf_bytes = request.data
        
        if not pdf_bytes:
            print("错误：数据为空", flush=True)
            return jsonify({"code": 400, "msg": "没有接收到xxxxxx文件数据"}), 400
        
        file_size = len(pdf_bytes)
        print(f"成功接收到文件，大小：{file_size} 字节", flush=True)
        
        # 返回测试数据
        return jsonify({
            "code": 200,
            "msg": "成功",
            "data": {
                "text": f"成功通过 Raw Binary 接收！\n文件大小: {file_size} 字节。"
            }
        })
        
    except Exception as e:
        print(f"报错：{str(e)}", flush=True)
        return jsonify({"code": 500, "msg": str(e)}), 500
