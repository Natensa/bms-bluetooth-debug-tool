import subprocess
import os
import sys

def main():
    print("Starting BMS APK build...")
    print("="*50)
    
    # Change to project directory
    os.chdir("e:\\wen\\MPLAB\\Python\\BMS_test\\android_bms")
    print(f"Current directory: {os.getcwd()}")
    
    # Set environment variable to skip root warning
    env = os.environ.copy()
    env['BUILDOZER_WARN_ON_ROOT'] = '0'
    
    # Create the build command
    cmd = ['buildozer', 'android', 'debug']
    
    # Start the process with pipes
    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env
    )
    
    # Keep track of output
    output_lines = []
    
    # Read output line by line
    while True:
        # Read one line at a time
        line = process.stdout.readline()
        
        if line == '' and process.poll() is not None:
            break
        
        if line:
            print(line.strip())
            output_lines.append(line)
            
            # Check for any prompt that needs 'y' response
            if 'Are you sure you want to continue' in line:
                process.stdin.write('y\n')
                process.stdin.flush()
                print("Auto-responding 'y' to prompt")
    
    # Get remaining output
    remaining = process.stdout.read()
    if remaining:
        print(remaining)
        output_lines.append(remaining)
    
    # Wait for process to complete
    return_code = process.wait()
    print("="*50)
    print(f"Build completed with exit code: {return_code}")
    
    # Save output to file
    with open('build_output.txt', 'w', encoding='utf-8') as f:
        f.writelines(output_lines)
    
    print("Output saved to build_output.txt")
    
    return return_code

if __name__ == '__main__':
    sys.exit(main())