# !/usr/bin/python
# -*- coding: UTF-8 -*-

# https://wiki.n.miui.com/pages/viewpage.action?pageId=459597422
import os
import subprocess
import re
from shutil import copyfile
from sys import exit
import sys
import shutil

currentDir = os.path.abspath(os.path.dirname(__file__))
parentDir = os.path.abspath(os.path.join(os.getcwd(), ".."))
parent_parent_Dir = os.path.abspath(os.path.join(os.getcwd(), "../.."))
init_config_file_path = os.path.join(currentDir, "config/init")
package_name = "com.miui.home"
record_duration = 10
perf_data_name = "perf.data"
perf_report_name = "perf_report.txt"
perf_html_name = "perf.html"
# simpleperf data路径
remote_simpleperf_data_path_on_device = ""
remove_perf_report_path_on_device = ""
remove_simpleperf_path_on_device = ""
local_simpleperf_path_on_device = ""
simpleperf_dir_name = "result"
report_html_py_path = os.path.join(currentDir, "simpleperf/report_html.py")
local_simpleperf_data_path = ""
local_perf_report_path_on_device = ""
result_dir = os.path.join(currentDir, simpleperf_dir_name)
old_URLS = """URLS = {
    'jquery': 'https://ajax.googleapis.com/ajax/libs/jquery/3.3.1/jquery.min.js',
    'bootstrap4-css': 'https://stackpath.bootstrapcdn.com/bootstrap/4.1.2/css/bootstrap.min.css',
    'bootstrap4-popper':
        'https://cdnjs.cloudflare.com/ajax/libs/popper.js/1.12.9/umd/popper.min.js',
    'bootstrap4': 'https://stackpath.bootstrapcdn.com/bootstrap/4.1.2/js/bootstrap.min.js',
    'dataTable': 'https://cdn.datatables.net/1.10.19/js/jquery.dataTables.min.js',
    'dataTable-bootstrap4': 'https://cdn.datatables.net/1.10.19/js/dataTables.bootstrap4.min.js',
    'dataTable-css': 'https://cdn.datatables.net/1.10.19/css/dataTables.bootstrap4.min.css',
    'gstatic-charts': 'https://www.gstatic.com/charts/loader.js',
}"""

new_URLS = """URLS = {
    'jquery': 'https://cdnjs.cloudflare.com/ajax/libs/jquery/3.3.1/jquery.min.js',
    'bootstrap4-css': 'https://cdn.bootcdn.net/ajax/libs/twitter-bootstrap/4.1.2/css/bootstrap.min.css',
    'bootstrap4-popper':
        'https://cdnjs.cloudflare.com/ajax/libs/popper.js/1.12.9/umd/popper.min.js',
    'bootstrap4': 'https://cdn.bootcdn.net/ajax/libs/twitter-bootstrap/4.1.2/js/bootstrap.min.js',
    'dataTable': 'https://cdn.datatables.net/1.10.19/js/jquery.dataTables.min.js',
    'dataTable-bootstrap4': 'https://cdn.datatables.net/1.10.19/js/dataTables.bootstrap4.min.js',
    'dataTable-css': 'https://cdn.datatables.net/1.10.19/css/dataTables.bootstrap4.min.css',
    'gstatic-charts': 'https://www.gstatic.com/charts/loader.js',
}"""
flamegraph_pl_path = os.path.join(currentDir, "FlameGraph/flamegraph.pl")
flamegraph_perf_pl_path = os.path.join(currentDir, "FlameGraph/stackcollapse-perf.pl")
report_sample_py_path = os.path.join(currentDir, "simpleperf/report_sample.py")
local_out_perf_path = os.path.join(currentDir, "result/out.perf")
local_out_folded_path = os.path.join(currentDir, "result/out.folded")
local_out_out_svg = os.path.join(currentDir, "result/out.svg")
local_perf_data_path_copy = os.path.join(currentDir, "simpleperf/{}".format(perf_data_name))


# 每次使用前会自动拉取线上最新代码
def check_update_flame_dagram_if_need():
    # 文件存在，执行更新
    try:
        print("正在检查并更新 flame_dagram 库")
        cmd = "git pull"
        exec_cmd(cmd)
    except Exception as e:
        print("flame_dagram更新失败")


# 下载 NDK simpleperf 库，你也可以替换成NDK路径
def check_and_clone_simpleperf_if_need():
    git_file = os.path.join(currentDir, "simpleperf/.git")

    if not os.path.exists(git_file):
        # 文件不存在执行clone
        print("正在下载 simpleperf 库")
        cmd = "git clone http://gitlab.tx2.898311.xyz/zbc/simpleperf.git"
        exec_cmd(cmd)
        print("simpleperf库下载完毕")
    else:
        # 文件存在，执行更新
        print("正在检查并更新 simpleperf 库")
        cmd = "cd simpleperf && git pull"
        exec_cmd(cmd)


# 下载 FlameGraph，你也可以替换成FlameGraph路径
def check_and_clone_FlameGraph_if_need():
    git_file = os.path.join(currentDir, "FlameGraph/.git")

    if not os.path.exists(git_file):
        # 文件不存在执行clone
        print("正在下载FlameGraph库")
        cmd = "git clone https://github.com/brendangregg/FlameGraph.git"
        exec_cmd(cmd)
        print("FlameGraph库下载完毕")
    else:
        # 文件存在，执行更新
        print("正在检查并更新 FlameGraph 库")
        cmd = "cd FlameGraph && git pull"
        exec_cmd(cmd)


# 赋予flamegraph_pl_path && flamegraph_perf_pl_path 运行权限
def grant_authority_with_FlameGraph():
    print("赋予FlameGraph/flamegraph.pl执行权限")
    cmd = "chmod 777 {}".format(flamegraph_pl_path)
    exec_cmd(cmd)
    print("赋予FlameGraph/stackcollapse-perf.pl执行权限")
    cmd = "chmod 777 {}".format(flamegraph_perf_pl_path)
    exec_cmd(cmd)


def root_device():
    print("获取设备root权限")
    exec_cmd("adb root")


# 开始记录火焰图信息
def start_record(pid_, duration=10, output_simpleperf_file_name_=os.path.join("/data/local/tmp", perf_data_name)):
    global remote_simpleperf_data_path_on_device
    remote_simpleperf_data_path_on_device = output_simpleperf_file_name_
    print("开始抓取火焰图，过程持续 {} 秒，{} 秒后自动停止，请开始操作".format(duration, duration))
    # adb shell /data/local/tmp/simpleperf record -p <进程号> --duration <持续的时间（秒为单位）> -o <输出文件名称> --call-graph fp
    # --call-graph dwarf 用在32位系统中，64位则采用--call-graph fp
    cmd = "adb shell /data/local/tmp/simpleperf record -p {}  --duration  {}  -o {} --call-graph fp".format(pid_,
                                                                                                            duration,
                                                                                                            remote_simpleperf_data_path_on_device)
    exec_cmd(cmd)
    print("火焰图成功抓取")


# 报告结果数据
def start_perf_report(output_perf_report_path_on_device_=os.path.join("/data/local/tmp", perf_report_name)):
    global remove_perf_report_path_on_device
    remove_perf_report_path_on_device = output_perf_report_path_on_device_
    print("开始生成火焰图perf_report.txt文件")
    # adb shell /data/local/tmp/simpleperf report -i /data/local/tmp/perf.data -o /data/local/tmp/perf_report.txt
    cmd = "adb shell {} report -i {} -o /data/local/tmp/perf_report.txt".format(
        remove_simpleperf_path_on_device, remote_simpleperf_data_path_on_device, output_perf_report_path_on_device_)
    exec_cmd(cmd)
    print("perf_report.txt文件已生成，位置 {}".format(output_perf_report_path_on_device_))


# push simpleperf文件到手机
def push_simpleperf_to_device(
        local_simpleperf_path_on_device_=os.path.join(currentDir, "simpleperf/bin/android/arm64/simpleperf")):
    global local_simpleperf_path_on_device
    local_simpleperf_path_on_device = local_simpleperf_path_on_device_

    global remove_simpleperf_path_on_device
    remove_simpleperf_path_on_device = "/data/local/tmp/simpleperf"
    cmd = "adb push {} /data/local/tmp".format(local_simpleperf_path_on_device_)
    exec_cmd(cmd)
    cmd = "adb shell chmod 777 /data/local/tmp/simpleperf"
    exec_cmd(cmd)


def obtain_pid_by_package(pkg):
    # output = subprocess.check_output("adb shell ps | grep %s" % pkg, shell=True)
    output = subprocess.check_output("adb shell ps | grep %s | awk '{print $2}'" % pkg, shell=True)
    line = str(output, 'utf-8')
    # m = re.match("\s*(?P<USER>[\S]+)\s*(?P<PID>[\S]+)\s*\S*", line)
    # home_pid = m.groupdict().get("PID")
    home_pid = line.strip()
    return home_pid


def mkdir(path):
    folder = os.path.exists(path)

    if not folder:  # 判断是否存在文件夹如果不存在则创建为文件夹
        os.makedirs(path)  # makedirs 创建文件时如果路径不存在会创建这个路径


def exec_cmd(cmd):
    try:
        os.system(cmd)
        return 0
    except BaseException as err:
        print(err)
        return 1


def pull_perf_report_and_perf_data(perf_dir=result_dir):
    global local_simpleperf_data_path
    global local_perf_report_path_on_device
    print("正在拉取文件{}到本地,见目录{}".format(remote_simpleperf_data_path_on_device, perf_dir))
    cmd = "adb pull {} {}".format(remote_simpleperf_data_path_on_device, perf_dir)
    local_simpleperf_data_path = os.path.join(perf_dir, perf_data_name)
    exec_cmd(cmd)
    print("正在拉取文件{}到本地,见目录{}".format(remove_perf_report_path_on_device, perf_dir))
    cmd = "adb pull {} {}".format(remove_perf_report_path_on_device, perf_dir)
    local_perf_report_path_on_device = os.path.join(perf_dir, perf_report_name)
    exec_cmd(cmd)


def modify_report_html_py(report_html_py_path_=os.path.join(currentDir, "simpleperf/report_html.py")):
    with open(report_html_py_path_, 'r') as f:
        content = f.read()
        # 如果修改过，不在修改
        if not content.__contains__(old_URLS):
            return
        content = content.replace(old_URLS, new_URLS)

    with open(report_html_py_path_, 'w') as f:
        f.write(content)


# data格式转化成html格式
def parse_data_to_html(report_html_py_path_=report_html_py_path, result_dir_=result_dir):
    print("正在生成 perf.html")
    # python /home/hqb/Android/Sdk/ndk/21.3.6528147/simpleperf/report_html.py -i ./perf.data -o ./perf.html
    cmd = "python3 {} -i {} -o {}".format(report_html_py_path_, local_simpleperf_data_path,
                                          os.path.join(result_dir_,
                                                       perf_html_name))
    exec_cmd(cmd)
    print("perf.html生成成功，见 {}".format(os.path.join(result_dir_,
                                                   perf_html_name)))


# 生成out.perf
def generate_out_perf(report_sample_py_path_=report_sample_py_path, local_out_perf_path_=local_out_perf_path,
                      local_perf_data_path_copy_=local_perf_data_path_copy):
    print("正在生成 out.perf")
    print(local_perf_data_path_copy_)
    # adding exception handling
    source = local_simpleperf_data_path
    target = local_perf_data_path_copy_
    try:
        copyfile(source, target)
    except IOError as e:
        print("Unable to copy file. %s" % e)
        exit(1)
    except:
        print("Unexpected error:", sys.exc_info())
        exit(1)
    # python3 ./simpleperf/report_sample.py > out.perf
    cmd = "cd simpleperf && python3 {} > {}".format(report_sample_py_path_, local_out_perf_path_)
    exec_cmd(cmd)


# 生成out.folded
def generate_out_folded(flamegraph_perf_pl_path_=flamegraph_perf_pl_path, local_out_perf_path_=local_out_perf_path,
                        local_out_folded_path_=local_out_folded_path):
    print("正在生成 out.folded")
    # ./FlameGraph/stackcollapse-perf.pl out.perf > out.folded
    cmd = "{} {} > {} ".format(flamegraph_perf_pl_path_, local_out_perf_path_, local_out_folded_path_)
    exec_cmd(cmd)


# 生成out.svg
def generate_out_svg(flamegraph_pl_path_=flamegraph_pl_path, local_out_folded_path_=local_out_folded_path,
                     local_out_out_svg_=local_out_out_svg):
    print("正在生成 out.svg")
    # ./FlameGraph/flamegraph.pl out.folded > out.svg
    cmd = "{} {} > {} ".format(flamegraph_pl_path_, local_out_folded_path_, local_out_out_svg_)
    exec_cmd(cmd)


def clear_all_tmp_data(folder_path=result_dir):
    try:
        folder = os.path.exists(folder_path)
        if folder:
            shutil.rmtree(folder_path)
        print('清空本地临时文件')  # Folder and its content removed
    except BaseException as err:
        print('清空本地临时文件遇到问题', err)


# 脚本需要使用python3.9+
def check_local_python_version():
    try:
        python_version_3_9_p = False
        output = subprocess.check_output("python3 -V", shell=True)
        line = str(output, 'utf-8')
        m = re.match("\s*(?P<TAG>[\S]+)\s*(?P<Version>[\S]+)\s*\S*", line)
        if m:
            python_version = m.groupdict().get("Version")
            m2 = re.match("(?P<version_integer>[\d]+)\.(?P<version_fractional>[\d]+)\S*", python_version)
            if m2:
                dict = m2.groupdict()

                if int(dict.get("version_integer")) >= 4 or \
                        (int(dict.get("version_integer")) >= 3 and int(dict.get("version_fractional")) > 8):
                    python_version_3_9_p = True
    except BaseException as e:
        print("获取python版本异常退出", e)
        exit(0)
    finally:
        if not python_version_3_9_p:
            print("火焰图要求 Python 版本至少为3.9，当前版本为{} ，请升级Python3.9".format(line))
            exit(0)
        else:
            print("当前python版本 {}".format(line))


# 读取初始化配置
def config_form_init(init_config_file_path_=init_config_file_path):
    global package_name
    global record_duration
    try:
        with open(init_config_file_path_, 'r') as f:
            lines = f.readlines()
            for line in lines:
                line = line.strip()
                if len(line) == 0:
                    continue
                line = line.replace(" ", "")
                if line.startswith("package="):
                    package_name = line.replace("package=", "")
                elif line.startswith("duration="):
                    record_duration = line.replace("duration=", "")

    except Exception as e:
        pass
    finally:
        pass


if __name__ == '__main__':
    check_update_flame_dagram_if_need()
    config_form_init()
    print("配置成功，包名 {} ， 记录时长 {}".format(package_name, record_duration))

    check_local_python_version()
    check_and_clone_simpleperf_if_need()
    clear_all_tmp_data()
    root_device()
    push_simpleperf_to_device()
    pid = obtain_pid_by_package(package_name)
    start_record(pid_=pid, duration=record_duration,
                 output_simpleperf_file_name_=os.path.join("/data/local/tmp", perf_data_name))
    start_perf_report(output_perf_report_path_on_device_=os.path.join("/data/local/tmp", perf_report_name))
    mkdir(path=result_dir)
    pull_perf_report_and_perf_data(perf_dir=result_dir)
    modify_report_html_py()
    parse_data_to_html()
    check_and_clone_FlameGraph_if_need()
    grant_authority_with_FlameGraph()
    generate_out_perf()
    generate_out_folded()
    generate_out_svg()
