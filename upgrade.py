import time
import os
from pymodbus.client import ModbusSerialClient  # 修正：直接从 pymodbus.client 导入
import os
import struct
import hashlib
from enum import IntEnum

class CMD(IntEnum):
	CMD_JUMP_BOOT = 0
	CMD_JUMP_APP = 1
	CMD_TRANS_PREPARING = 2
	CMD_TRANS_END = 3
	CMD_REBOOT = 4
	MAX_CMD_VALUE = 5
 
class MODBUS_REG(IntEnum):
    ADDR_VERSION   = 0           
    ADDR_SYS_STATUS       = 1         
    ADDR_CMD_EXE_STATUS    =2   
    #0x10地址
    ADDR_MASTER_CMD          =3
    ADDR_MAX_FRAME_LEN        =4
    ADDR_MAX_FRAME_CACHE       =5
    ADDR_RECEIVEED_LEN        =6
    RECEIVEED_LEN_PLACEHOLDER	= 8      
    ADDR_UPDATE_DATE = 40    
      
class SYS_ENV(IntEnum):
	BOOT = 0
	APP = 1
def pause_program():
    """让程序暂停，显示提示信息"""
    print("\n" + "="*40)
    print("程序执行完毕")
    print("按回车键退出...", end="")
    input()
start_time = 0
# 配置 Modbus 客户端
#port_input = input("请输入串口号 (例如 COM1, COM3,): ").strip()
port_input = 'COM3'
client = ModbusSerialClient(
    port=port_input,  # 串口
    baudrate=115200,  # 波特率
    stopbits=1,
    parity='N',
    bytesize=8,
    timeout=3,
    retries=4,             # 重试次数（关键参数！）
)

# 连接主站
if not client.connect():
    print("无法连接到 Modbus 主站")
    exit(1)
else:
    print(f"✓ 成功连接到 {port_input}")
# 写多个寄存器 (功能码 0x10)
def write_multiple_registers(start_address, values, slave_address):
    """
    使用 Modbus 功能码 0x10 写多个寄存器
    :param start_address: 寄存器起始地址
    :param values: 要写入的寄存器值（列表）
    :param slave_address: 从机地址
    """
    # 使用 device_id 作为从机地址
    result = client.write_registers(start_address, values, device_id=slave_address)  # 使用 device_id
    
    if result.isError():
        print(f"写入寄存器失败: {result}")
    #else:
        #print(f"成功写入寄存器 {len(values)} 个寄存器")
    return result
def read_multiple_registers(start_address, count, slave_address):
    
    result = client.read_holding_registers(  address=start_address,count=count,device_id=slave_address)  # 使用 device_id
    
    if result.isError():
        print(f"读取寄存器失败: {result}")
   # else:
        #print(f"成功写入寄存器 {len(values)} 个寄存器")
    return result.registers 

def send_file_info(self, file_info, start_address, slave_address):
    """发送文件信息"""
    result = self.client.write_registers(
        address=start_address,
        values=file_info,
        device_id=slave_address
    )
    
    if result.isError():
        print(f"发送文件信息失败: {result}")
        return False
    
    print(f"✓ 文件信息已发送到地址 0x{start_address:04X}")
    return True
def add_filename_fixed(file_info, filename, max_length=20):
    """
    添加固定长度的文件名到file_info
    max_length: 文件名最大长度（以字符计，UTF-8编码）
    """
    # 1. 确保文件名是字节序列
    if isinstance(filename, str):
        filename_bytes = filename.encode('utf-8')
    else:
        filename_bytes = filename
    
    # 2. 截断或填充到固定长度
    if len(filename_bytes) > max_length:
        filename_bytes = filename_bytes[:max_length]
    else:
        # 用0填充
        filename_bytes = filename_bytes.ljust(max_length, b'\x00')
    
    # 3. 将字节转换为16位整数添加到file_info
    for i in range(0, max_length, 2):
        if i + 1 < len(filename_bytes):
            # 两个字节组合成一个16位整数
            value = (filename_bytes[i] ) | (filename_bytes[i + 1]<< 8)
        elif i < len(filename_bytes):
            # 只剩一个字节，高位补0
            value = filename_bytes[i] << 8
        else:
            value = 0
        file_info.append(value)
    
    return file_info
import os

def select_file():
    """返回选择的文件名"""
    
    files = {
        1: "APP_Updata_Debug.bin",
        2: "APP_Updata_Release.bin"
    }
    
    while True:
        print("\n请选择：")
        print("1. Debug")
        print("2. Release")
        print("0. 退出")
        
        try:
            choice = int(input("请输入选项: ").strip())
            
            if choice == 0:
                return None
            elif choice in files:
                filename = files[choice]
                if os.path.exists(filename):
                    return filename
                else:
                    print(f"错误: {filename} 不存在")
            else:
                print("无效选项，请输入1、2或0")
        except ValueError:
            print("请输入数字")
def send_upgrade_file(file_path, slave_address, start_address=0x500F):
    """
    发送升级文件的主函数
    """
    if not os.path.exists(file_path):
        print(f"升级文件不存在: {file_path}")
        return False
    env= [SYS_ENV.APP]
    cmd = [0] 
    while env[0] == SYS_ENV.APP:
        env = read_multiple_registers(MODBUS_REG.ADDR_SYS_STATUS,1,slave_address)
        if env[0] == SYS_ENV.APP:
            cmd[0] = CMD.CMD_JUMP_BOOT
            if not write_multiple_registers(MODBUS_REG.ADDR_MASTER_CMD, cmd, slave_address):
                print(f"\n块 {cmd} 跳转发送失败")
                return False
            time.sleep(3)
    #print(f"run in boot\r\n")
    cmd[0] = CMD.CMD_TRANS_PREPARING
    # 设置单帧大小
    if not write_multiple_registers(MODBUS_REG.ADDR_MASTER_CMD, cmd, slave_address):
        print(f"错误：初始化发送失败")
        return False
    #print(f"初始化boot ok\r\n")
    print(f"\n开始升级: {file_path}")

    file_name = os.path.basename(file_path)
    # 读取文件
    with open(file_path, 'rb') as f:
        data = f.read()
    
    file_size = len(data)
    print(f"文件大小: {file_size} 字节")
    
    # 填充为偶数
    if file_size % 2 != 0:
        data += b'\xFF'
        file_size += 1
    
    # 转换为寄存器
    registers = []
    for i in range(0, file_size, 2):
        value = struct.unpack('>H', data[i:i+2])[0]
        registers.append(value)
    
    total_registers = len(registers)
    print(f"寄存器总数: {total_registers}")
   
    # 分块发送（每块50个寄存器）
    chunk_size = 40
    current_address = 0x5006
    file_info = []
    file_info.append(chunk_size) 
    # 设置单帧大小
    if not write_multiple_registers(MODBUS_REG.ADDR_MAX_FRAME_LEN, file_info, slave_address):
        print(f"错误：单帧发送失败")
        return False
    reg = read_multiple_registers(MODBUS_REG.ADDR_MAX_FRAME_LEN,1,slave_address)
    chunk_size_read = reg[0]
    print(f"发送单帧大小 {chunk_size}  获取单帧大小{chunk_size_read}")
    # 设置块大小
    block_size = [600]
    if not write_multiple_registers(MODBUS_REG.ADDR_MAX_FRAME_CACHE, block_size, slave_address):
        print(f"错误：块大小发送失败")
        return False
    reg = read_multiple_registers(MODBUS_REG.ADDR_MAX_FRAME_CACHE,1,slave_address)
    block_size_read = reg[0]
    print(f"发送块大小 {block_size}  获取块大小{block_size_read}")
    #current_address = MODBUS_REG.ADDR_UPDATE_DATE
    time.sleep(0.01)
    sum = 0
    for i in range(0, total_registers, chunk_size):
        end_idx = min(i + chunk_size, total_registers)
        chunk = registers[i:end_idx]
        chunk_num = i // chunk_size + 1
        total_chunks = (total_registers + chunk_size - 1) // chunk_size
        
        progress = (end_idx / total_registers) * 100
        print(f"\r发送进度: {progress:6.2f}% [{chunk_num}/{total_chunks}]", end="")
        
    # 发送当前块
        if not write_multiple_registers(MODBUS_REG.ADDR_UPDATE_DATE, chunk, slave_address):
            print(f"\n块 {chunk_num} 发送失败")
            return False
        result=1
        sum += chunk_size
        if block_size_read == sum:
            while result!=0 :
                reg = read_multiple_registers(MODBUS_REG.ADDR_CMD_EXE_STATUS,1,slave_address)
                result = reg[0]
                if result == 3:#升级失败
                    return False
                sum = 0
                time.sleep(0.1)
                #print(f"\nres{result}",)
        time.sleep(0.006)
    #print(f"✓ 升级文件发送完成")
    cmd[0] = CMD.CMD_TRANS_END
    if not write_multiple_registers(MODBUS_REG.ADDR_MASTER_CMD, cmd, slave_address):
        print(f"\n块 {cmd} 发送结束传输命令失败")
        return False
    print("\n跳转中...")
    time.sleep(3)
    env = read_multiple_registers(MODBUS_REG.ADDR_SYS_STATUS,1,slave_address)
    if env[0] == 1:
        print("\n✓ run in app already")
    else:
        return False
    # end_time = time.time()
    # elapsed_time = end_time - start_time
    # print(f"程序运行时间: {elapsed_time:.6f} 秒")
    return True
# 主程序入口

if __name__ == "__main__":
    slave_address = 1  # 从机地址
    start_address = 0X5000  # 寄存器起始地址（从地址 0x500F 开始）
    # 要写入的寄存器数据
    file_path = select_file()
    update_cnt = 1
    start_time = time.time()
    while update_cnt !=2:
        start_time_cnt = time.time()
        print("=" * 50)
        if send_upgrade_file(file_path, slave_address, start_address):
            print(f"升级第{update_cnt}次成功!")
        else:
            print(f"升级第{update_cnt}失败!")
        end_time = time.time()
        elapsed_time = end_time - start_time
        print(f"本次{update_cnt}次升级运行时间: {elapsed_time:.6f} 秒")
        update_cnt += 1
    end_time = time.time()
    elapsed_time = end_time - start_time
    print(f"程序总运行时间: {elapsed_time:.6f} 秒")
    # 关闭连接
    client.close()
    print("操作完成")
    pause_program()
