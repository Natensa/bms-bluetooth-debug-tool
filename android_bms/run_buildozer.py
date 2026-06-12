import subprocess
import os

def run_buildozer_command(args):
    # 设置环境变量跳过警告
    env = os.environ.copy()
    env['BUILDOZER_WARN_ON_ROOT'] = '0'
    
    # 创建命令
    cmd = ['buildozer'] + args
    
    print(f"Running: {' '.join(cmd)}")
    
    # 启动进程
    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
        cwd='e:\\wen\\MPLAB\\Python\\BMS_test\\android_bms'
    )
    
    # 处理输出
    while True:
        line = process.stdout.readline()
        if line == '' and process.poll() is not None:
            break
        if line:
            print(line.strip())
            # 检查是否需要输入
            if 'Are you sure you want to continue' in line:
                process.stdin.write('y\n')
                process.stdin.flush()
                print("Auto-responding 'y'")
    
    # 等待完成
    return_code = process.wait()
    print(f"Command finished with exit code: {return_code}")
    return return_code

if __name__ == '__main__':
    # 先初始化配置
    print("=== Initializing buildozer config ===")
    run_buildozer_command(['init'])
    
    # 然后构建
    print("\n=== Building APK ===")
    run_buildozer_command(['android', 'debug'])