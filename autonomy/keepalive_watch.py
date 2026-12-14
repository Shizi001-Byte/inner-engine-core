"""保活观察探针（PIT-119 验证用）
每 3 分钟采样一次：引擎进程是否存活、state 心跳有多久没更新。
结果追加到 data/keepalive_watch_YYYYMMDD.jsonl，用于判断分段睡眠有没有减少沙箱回收。
"""
import json
import subprocess
import time
import datetime

STATE = '/sandboxdata/workspace/file/engine_v7_2/data/engine_state.json'
OUT = '/sandboxdata/workspace/file/engine_v7_2/data/keepalive_watch_%s.jsonl' % datetime.datetime.now().strftime('%Y%m%d')


def engine_alive():
    try:
        r = subprocess.run(['pgrep', '-f', 'autonomy/engine_zhuan1.py'],
                           capture_output=True, text=True, timeout=10)
        return bool(r.stdout.strip())
    except Exception:
        return False


def hb_age():
    try:
        with open(STATE) as f:
            s = json.load(f)
        return round(time.time() - s.get('last_heartbeat', 0), 1)
    except Exception:
        return None


while True:
    rec = {
        'ts': datetime.datetime.now().isoformat(timespec='seconds'),
        'alive': engine_alive(),
        'hb_age_s': hb_age(),
    }
    try:
        with open(OUT, 'a') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except Exception:
        pass
    time.sleep(60)
