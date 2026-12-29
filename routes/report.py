from flask import Blueprint, jsonify, send_file
from services.report import ReportService
from utils.path_security import safe_path
from utils.request_body import get_json_body

report = Blueprint('report', __name__)


@report.route('/create_report', methods=['POST'])
def create_report():
    """创建报告接口"""
    data = get_json_body()
    result_id = data.get('result_id')
    result = ReportService.create_report(result_id)
    return jsonify(result)


@report.route('/get_report', methods=['POST'])
def get_report():
    """获取报告内容"""
    data = get_json_body()
    report_id = data.get('report_id')
    result = ReportService.get_report(report_id)
    if result.get("code") != "0":
        return jsonify(result)
    path = safe_path(result.get("report"), "report")
    return send_file(path, conditional=True, etag=True)


@report.route('/set_report', methods=['POST'])
def set_report():
    """修改报告"""
    data = get_json_body()
    report_id = data.get('report_id')
    update_data = str(safe_path(data.get('update_data'), 'report'))
    result = ReportService.set_report(report_id, update_data)
    return jsonify(result)


@report.route('/delete_report', methods=['POST'])
def delete_report():
    """删除报告"""
    data = get_json_body()
    report_id = data.get('report_id')
    result = ReportService.delete_report(report_id)
    return jsonify(result)
