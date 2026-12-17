# -*- coding: utf-8 -*-
"""端到端重跑：数据检查 → 实验 → 模型 → 图表 → 文档 → 自检 → 系统接口测试。

用法：python scripts/run_all.py [--port 8015]
任一步骤失败即中止并返回非零退出码；完整日志写入 outputs/run_all.log。
"""
import os
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
LOG_PATH = os.path.join(BASE, "outputs", "run_all.log")
PORT = 8015
for i, a in enumerate(sys.argv):
    if a == "--port" and i + 1 < len(sys.argv):
        PORT = int(sys.argv[i + 1])

_log_lines = []


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    _log_lines.append(line)


def run_step(name, args, timeout=1200, env_extra=None):
    t = time.time()
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["OMP_NUM_THREADS"] = "8"
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([PY, "-u"] + args, cwd=BASE, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout)
    dt = time.time() - t
    tail = (p.stdout or "").strip().splitlines()[-3:]
    if p.returncode != 0:
        log(f"[FAIL] {name}  ({dt:.1f}s, exit {p.returncode})")
        for ln in tail:
            log("        " + ln)
        err = (p.stderr or "").strip().splitlines()[-8:]
        for ln in err:
            log("        [stderr] " + ln)
        raise SystemExit(1)
    log(f"[OK]   {name}  ({dt:.1f}s)")
    for ln in tail:
        log("        " + ln)


def main():
    log("========== 端到端重跑开始 ==========")

    run_step("1/11 数据集统计", ["scripts/explore_nslkdd.py"], timeout=300)
    run_step("2/11 基线实验（二分类+五分类+不平衡对照）",
             ["scripts/experiment_nslkdd.py"], timeout=1800)
    run_step("3/11 训练部署模型（梯度提升树）", ["scripts/train_final_model.py"], timeout=600)
    run_step("4/11 重绘图表（子集标注+部署模型混淆矩阵）", ["scripts/replot.py"], timeout=600)
    run_step("5/11 特征数量实验（3 个随机种子）",
             ["scripts/feature_count_experiment.py"], timeout=1800)
    run_step("6/11 生成实验结果与分析（md）", ["scripts/summarize_results.py"], timeout=300)
    run_step("7/11 生成实验结果与分析（docx，含图）", ["scripts/build_results_doc.py"], timeout=300)
    run_step("8/11 生成说明书第 1—4 章", ["scripts/build_thesis.py"], timeout=600)
    run_step("9/11 生成执行手册",
             ["scripts/md_to_docx.py",
              os.path.join(BASE, "docs", "毕业设计执行手册_2027届.md"),
              os.path.join(BASE, "docs", "毕业设计执行手册_2027届.docx")], timeout=300)
    run_step("10/11 文档一致性自检", ["scripts/check_docs.py"], timeout=300)
    run_step("准备批量测试 CSV", ["scripts/make_batch_demo.py"], timeout=300)

    log("----- 11/11 启动服务并做接口测试 -----")
    os.makedirs(os.path.join(BASE, "outputs"), exist_ok=True)
    srv_out = open(os.path.join(BASE, "outputs", "run_all_server.out.log"), "w",
                   encoding="utf-8")
    srv_err = open(os.path.join(BASE, "outputs", "run_all_server.err.log"), "w",
                   encoding="utf-8")
    proc = subprocess.Popen(
        [PY, "-m", "uvicorn", "app.backend.main:app", "--host", "127.0.0.1",
         "--port", str(PORT)], cwd=BASE, stdout=srv_out, stderr=srv_err)
    try:
        base_url = f"http://127.0.0.1:{PORT}"
        ready = False
        for _ in range(40):
            try:
                with urllib.request.urlopen(base_url + "/api/meta", timeout=3) as r:
                    if r.status == 200:
                        ready = True
                        break
            except Exception:
                time.sleep(0.5)
        if not ready:
            log("[FAIL] 服务未在 20 秒内启动")
            raise SystemExit(1)
        log(f"       服务已启动：{base_url}")

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["DSH_TEST_BASE"] = base_url
        for name, script in [("后端函数自检", "scripts/selftest_backend.py"),
                             ("HTTP 接口测试", "scripts/httptest_backend.py"),
                             ("新增功能接口测试", "scripts/test_new_features.py")]:
            p = subprocess.run([PY, "-u", script], cwd=BASE, env=env,
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=300)
            if p.returncode != 0:
                log(f"[FAIL] {name}")
                for ln in (p.stdout or "").strip().splitlines()[-6:]:
                    log("        " + ln)
                raise SystemExit(1)
            log(f"[OK]   {name}  {((p.stdout or '').strip().splitlines() or [''])[-1]}")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        srv_out.close()
        srv_err.close()
        log("       服务已停止")

    log("========== 端到端重跑全部通过 ==========")
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(_log_lines))


if __name__ == "__main__":
    try:
        main()
    finally:
        try:
            with open(LOG_PATH, "w", encoding="utf-8") as f:
                f.write("\n".join(_log_lines))
        except Exception:
            pass
